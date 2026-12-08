import base64
import urllib.error
import urllib.request
from datetime import timedelta

import pytest

from tests.test_integration import (DRIVER, PASSWORD, RIDER, SPOTS, browse, geocoder,  # noqa: F401 (fixture)
                                    log_in, profile_save, sign_up)
from tests.test_system import call, code_for, outbox, server  # noqa: F401 (fixtures)

# End-to-end journeys: what a student does from start to finish, against the
# real server over HTTP and the PostgreSQL test database. Where
# test_integration.py checks each screen's requests, these follow one person
# (or two) through several screens in a row and check that what one step saves
# is what the next step shows:
#   forgot password   sign-in -> Forgot password -> code -> new password -> sign in
#   profile picture   upload on your profile -> others see it
#   finding a ride    sign up -> browse -> profile -> reveal -> contacts list
#   schedule changes  edit your schedule -> other people's match scores change
#   bans              admin bans an account -> it can't contact or be contacted
#   tokens            which tokens the server accepts as a login
#
# Behavior that is wrong today is recorded as an expected failure (xfail) with
# the reason, so it stays documented and the run fails once it's fixed (the
# marker then has to come off; see xfail_strict in pytest.ini).

pytestmark = [pytest.mark.db, pytest.mark.system]

NEW_PASSWORD = "Rideshare2027!"

# Smallest byte string the server accepts as a JPEG (it checks the JPEG start marker)
JPEG = b"\xff\xd8\xff\xe0" + b"LionLift test picture" + b"\xff\xd9"


# GET that returns the raw body, for pictures (call() reads bodies as text)
def get_bytes(server, path, token):
    request = urllib.request.Request(server + path, headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, response.headers.get("Content-Type"), response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.headers.get("Content-Type"), error.read()


def my_profile(server, token):
    status, me = call(server, "GET", "/api/users/me", token=token)
    assert status == 200, me
    return me


def user_id(server, token):
    return my_profile(server, token)["id"]


# Bans an email through the admin API. The admin routes only answer requests
# from the server's own machine, which the test server is.
def ban(server, email, reason="Repeated no-shows"):
    status, body = call(server, "POST", "/api/admin/bans", {"email": email, "reason": reason})
    assert status == 201, body


def unban(server, email):
    status, body = call(server, "DELETE", f"/api/admin/bans/{email}")
    assert status in (200, 204), body


# ---- forgot password ----

def test_forgot_password_journey(server, outbox, geocoder):
    email = RIDER["email"]
    sign_up(server, outbox, RIDER)

    # sign-in.tsx "Forgot password?" -> a reset code is emailed
    status, body = call(server, "POST", "/api/auth/request-reset", {"email": email})
    assert (status, body) == (200, {"status": "code_sent"})
    code = code_for(outbox, email)

    # The code is checked and swapped for a one-time reset token
    status, verified = call(server, "POST", "/api/auth/verify-reset", {"email": email, "code": code})
    assert status == 200 and verified["status"] == "verified"
    token = verified["token"]

    # The new password is set with that token
    status, body = call(server, "POST", "/api/auth/reset-password", {"password": NEW_PASSWORD}, token=token)
    assert (status, body) == (200, {"status": "password_reset"})

    # The old password stops working and the new one works
    status, _ = call(server, "POST", "/api/auth/login", {"email": email, "password": PASSWORD})
    assert status == 400
    status, body = call(server, "POST", "/api/auth/login", {"email": email, "password": NEW_PASSWORD})
    assert status == 200 and body["token"]

    # The token and the code each work only once
    status, _ = call(server, "POST", "/api/auth/reset-password", {"password": "Another2027!"}, token=token)
    assert status == 400
    status, _ = call(server, "POST", "/api/auth/verify-reset", {"email": email, "code": code})
    assert status == 400


# Asking for a reset for an address with no account looks the same as for a
# real one, so the form can't be used to find out who has an account
def test_reset_for_unknown_email_looks_the_same(server, outbox):
    status, body = call(server, "POST", "/api/auth/request-reset", {"email": "nobody9@psu.edu"})
    assert (status, body) == (200, {"status": "code_sent"})
    assert outbox == []


# Five wrong codes lock the reset until a new code is requested
def test_reset_code_locks_after_five_wrong_tries(server, outbox, geocoder):
    email = RIDER["email"]
    sign_up(server, outbox, RIDER)
    call(server, "POST", "/api/auth/request-reset", {"email": email})
    code = code_for(outbox, email)
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        status, body = call(server, "POST", "/api/auth/verify-reset", {"email": email, "code": wrong})
        assert status == 400 and body["error"] == "Incorrect code"
    status, body = call(server, "POST", "/api/auth/verify-reset", {"email": email, "code": code})
    assert status == 400 and "Too many attempts" in body["error"]


# The new password follows the same rules as at sign-up
def test_reset_password_follows_the_password_rules(server, outbox, geocoder):
    email = RIDER["email"]
    sign_up(server, outbox, RIDER)
    call(server, "POST", "/api/auth/request-reset", {"email": email})
    token = call(server, "POST", "/api/auth/verify-reset",
                 {"email": email, "code": code_for(outbox, email)})[1]["token"]
    for weak in ("short1!", "alllowercase1!", "NoNumbers!", "NoSpecial123"):
        status, body = call(server, "POST", "/api/auth/reset-password", {"password": weak}, token=token)
        assert status == 400 and body["error"], weak
    # A rejected password doesn't use up the token
    status, _ = call(server, "POST", "/api/auth/reset-password", {"password": NEW_PASSWORD}, token=token)
    assert status == 200


# ---- profile picture ----

def test_profile_picture_journey(server, outbox, geocoder):
    rider = sign_up(server, outbox, RIDER)
    driver = sign_up(server, outbox, DRIVER)
    driver_id = user_id(server, driver)

    # No picture yet
    assert get_bytes(server, f"/api/users/{driver_id}/picture", rider)[0] == 404

    # The driver uploads one on their profile (sent as base64, like the app)
    image = base64.b64encode(JPEG).decode()
    status, body = call(server, "POST", "/api/users/me/picture", {"image": image}, token=driver)
    assert (status, body) == (200, {"status": "picture_saved"})

    # The rider sees exactly that picture, as a JPEG
    status, content_type, data = get_bytes(server, f"/api/users/{driver_id}/picture", rider)
    assert status == 200 and content_type == "image/jpeg" and data == JPEG

    # Uploading again replaces it
    second = JPEG.replace(b"test", b"new!")
    call(server, "POST", "/api/users/me/picture", {"image": base64.b64encode(second).decode()}, token=driver)
    assert get_bytes(server, f"/api/users/{driver_id}/picture", rider)[2] == second


@pytest.mark.parametrize("image, error", [
    (base64.b64encode(b"\x89PNG\r\n\x1a\n not a jpeg").decode(), "Picture must be a JPEG"),
    ("this is not base64!", "Picture could not be read"),
    (None, "Picture could not be read"),
    (base64.b64encode(JPEG + b"0" * (1024 * 1024)).decode(), "Picture is too large"),
])
def test_bad_pictures_are_refused(server, outbox, geocoder, image, error):
    token = sign_up(server, outbox, RIDER)
    status, body = call(server, "POST", "/api/users/me/picture", {"image": image}, token=token)
    assert (status, body) == (400, {"error": error})
    assert get_bytes(server, f"/api/users/{user_id(server, token)}/picture", token)[0] == 404


def test_pictures_need_a_login(server):
    assert call(server, "POST", "/api/users/me/picture",
                {"image": base64.b64encode(JPEG).decode()})[0] == 401
    assert get_bytes(server, "/api/users/1/picture", "not-a-token")[0] == 401


# ---- finding a ride, start to finish ----

def test_rider_finds_a_driver_and_they_connect(server, outbox, geocoder):
    rider = sign_up(server, outbox, RIDER)
    driver = sign_up(server, outbox, DRIVER)
    sign_up(server, outbox, {**RIDER, "email": "cmw1185@psu.edu", "firstName": "Cara", "lastName": "Wells",
                             "street": "nowhere", "schedule": "[[7,12],null,null,null,null]"})

    # Browse: drivers only, nearest first, from the rider's own location
    lat, lon = SPOTS["1 Elm St"]
    status, users = browse(server, rider, role="driver", sort="distance", lat=lat, lon=lon)
    assert status == 200 and [user["first_name"] for user in users] == ["Ben"]
    ben = users[0]
    assert ben["match"] == 100 and ben["distance"] > 0

    # A distance limit smaller than the gap between them hides him
    status, users = browse(server, rider, role="driver", lat=lat, lon=lon, max_distance=0.1)
    assert status == 200 and users == []

    # His profile shows his car but no contact info
    status, profile = call(server, "GET", f"/api/users/{ben['id']}", token=rider)
    assert status == 200 and profile["car"]["make"] == "Honda"
    assert "email" not in profile and "phone" not in profile

    # Tap to Reveal
    status, card = call(server, "POST", f"/api/contacts/{ben['id']}", {"method": "text"}, token=rider)
    assert status == 201 and card["email"] == DRIVER["email"]

    # It shows in the rider's sent contacts and the driver's received ones,
    # once each even after a second tap
    call(server, "POST", f"/api/contacts/{ben['id']}", token=rider)
    status, mine = call(server, "GET", "/api/contacts/", token=rider)
    assert status == 200 and [c["first_name"] for c in mine["sent"]] == ["Ben"]
    status, his = call(server, "GET", "/api/contacts/", token=driver)
    assert status == 200 and [c["first_name"] for c in his["received"]] == ["Ava"]
    # Someone who contacted you shares their info back
    assert his["received"][0]["email"] == RIDER["email"]


# ---- schedule changes ----

# Editing a schedule changes the match other people see right away
def test_editing_a_schedule_changes_the_match(server, outbox, geocoder):
    rider = sign_up(server, outbox, RIDER)
    driver = sign_up(server, outbox, DRIVER)
    ben_id = user_id(server, driver)
    assert call(server, "GET", f"/api/users/{ben_id}", token=rider)[1]["match"] == 100

    # Ben now arrives three hours later on the same days
    later = [[12, 20], None, [12, 20], None, [12, 20]]
    me = my_profile(server, driver)
    status, _ = call(server, "POST", "/api/users/update",
                     profile_save(me, schedule=later, schedule_hours=later), token=driver)
    assert status == 200
    match = call(server, "GET", f"/api/users/{ben_id}", token=rider)[1]["match"]
    assert match == 0

    # And back again
    me = my_profile(server, driver)
    same = [[9, 17], None, [9, 17], None, [9, 17]]
    call(server, "POST", "/api/users/update", profile_save(me, schedule=same, schedule_hours=same), token=driver)
    assert call(server, "GET", f"/api/users/{ben_id}", token=rider)[1]["match"] == 100


# ---- bans ----

def test_banned_account_cant_contact_or_be_contacted(server, outbox, geocoder):
    rider = sign_up(server, outbox, RIDER)
    driver = sign_up(server, outbox, DRIVER)
    ben_id, ava_id = user_id(server, driver), user_id(server, rider)
    call(server, "POST", f"/api/contacts/{ben_id}", token=rider)

    ban(server, DRIVER["email"])

    # Ben can't reach anyone, and to others he looks like a missing user
    assert call(server, "POST", f"/api/contacts/{ava_id}", token=driver)[0] == 403
    assert call(server, "POST", f"/api/contacts/{ben_id}", token=rider)[0] == 404
    # He drops out of the rider's contacts list
    assert call(server, "GET", "/api/contacts/", token=rider)[1]["sent"] == []

    # Lifting the ban brings everything back
    unban(server, DRIVER["email"])
    assert call(server, "POST", f"/api/contacts/{ben_id}", token=rider)[0] == 200
    assert [c["first_name"] for c in call(server, "GET", "/api/contacts/", token=rider)[1]["sent"]] == ["Ben"]


# bans.ensure_not_banned exists for sign-in and sign-up, but nothing calls it
@pytest.mark.xfail(strict=True, reason="login doesn't check the ban list")
def test_banned_account_cant_log_in(server, outbox, geocoder):
    sign_up(server, outbox, DRIVER)
    ban(server, DRIVER["email"])
    status, _ = call(server, "POST", "/api/auth/login", {"email": DRIVER["email"], "password": PASSWORD})
    assert status in (400, 403)


@pytest.mark.xfail(strict=True, reason="request-code doesn't check the ban list")
def test_banned_email_cant_sign_up(server, outbox):
    ban(server, "bad1234@psu.edu")
    status, _ = call(server, "POST", "/api/auth/request-code", {"email": "bad1234@psu.edu"})
    assert status in (400, 403)
    assert outbox == []


@pytest.mark.xfail(strict=True, reason="the browse list doesn't hide banned accounts")
def test_banned_account_is_hidden_from_browse(server, outbox, geocoder):
    rider = sign_up(server, outbox, RIDER)
    sign_up(server, outbox, DRIVER)
    ban(server, DRIVER["email"])
    assert browse(server, rider)[1] == []


# ---- tokens ----

# A login token past its expiry is refused everywhere
def test_expired_login_token_is_refused(server, outbox, geocoder):
    sign_up(server, outbox, RIDER)
    from app import app
    from flask_jwt_extended import create_access_token
    with app.app_context():
        expired = create_access_token(identity=RIDER["email"], expires_delta=timedelta(seconds=-1))
    assert call(server, "GET", "/api/users/me", token=expired)[0] == 401
    assert call(server, "GET", "/api/users/", token=expired)[0] == 401


# The sign-up and reset tokens are only meant for set-password and
# reset-password, but the user routes don't check a token's purpose, so for
# their 10 to 15 minutes they also work as a login
@pytest.mark.xfail(strict=True, reason="the user routes accept sign-up and reset tokens as a login")
@pytest.mark.parametrize("purpose", ["signup", "reset"])
def test_sign_up_and_reset_tokens_are_not_logins(server, outbox, geocoder, purpose):
    sign_up(server, outbox, RIDER)
    from app import app
    from flask_jwt_extended import create_access_token
    with app.app_context():
        token = create_access_token(identity=RIDER["email"], additional_claims={"purpose": purpose})
    assert call(server, "GET", "/api/users/me", token=token)[0] == 401


# ---- many requests at once ----

# A phone can send several taps at once (a double tap, a retry on a slow
# connection). Each request is handled on its own thread, and the contact must
# still be recorded once, with exactly one answer saying it was the first time.
def test_simultaneous_reveals_record_one_contact(server, outbox, geocoder):
    import threading

    rider = sign_up(server, outbox, RIDER)
    driver = sign_up(server, outbox, DRIVER)
    ben_id = user_id(server, driver)

    results = []
    start = threading.Barrier(8)

    def tap():
        start.wait()
        results.append(call(server, "POST", f"/api/contacts/{ben_id}", token=rider))

    threads = [threading.Thread(target=tap) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)

    assert len(results) == 8 and all(status in (200, 201) for status, _ in results)
    assert sum(body["first_time"] for _, body in results) == 1
    assert len(call(server, "GET", "/api/contacts/", token=rider)[1]["sent"]) == 1
