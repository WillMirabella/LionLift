import json

import pytest

import services.location as location
from tests.test_system import call, code_for, outbox, server  # noqa: F401 (fixtures)

# Integration tests: the app's main journeys from start to finish, against the
# real server over HTTP and the PostgreSQL test database. Each request body is
# the one the app's screens send, so a change on either side that breaks the
# app shows up here:
#   sign up        verify-email -> verify-code -> set-password -> create-car
#   browse         browse screen with the filter menu (services/browse-users.ts)
#   view a profile user-profile screen and the "Tap to Reveal" contact button
#   edit a profile components/profile.tsx's Save button

pytestmark = [pytest.mark.db, pytest.mark.system]

PASSWORD = "Carpool2026!"

# Weekday schedules the way create-schedule sends them: JSON text, null for a day off
MWF = "[[9,17],null,[9,17],null,[9,17]]"
WEEKDAYS = "[[9,17],[9,17],[9,17],[9,17],[9,17]]"

# Two sign-ups used by most tests
RIDER = {"email": "ava2231@psu.edu", "firstName": "Ava", "lastName": "Delgado", "major": "Biology",
         "graduationYear": "2027", "street": "1 Elm St", "city": "Jenkintown", "state": "PA",
         "zipCode": "19046", "schedule": MWF, "driver": False}
DRIVER = {"email": "bkr4410@psu.edu", "firstName": "Ben", "lastName": "Kowal", "major": "Business",
          "graduationYear": "2026", "street": "9 Oak Ave", "city": "Glenside", "state": "PA",
          "zipCode": "19038", "schedule": MWF, "driver": True,
          "car": {"make": "Honda", "model": "Civic", "year": "2018", "color": "Blue"}}

# Where the fake geocoder puts each street, so distances are known
SPOTS = {"1 Elm St": (40.0985, -75.1280), "9 Oak Ave": (40.1021, -75.1527)}


# A geocoder that finds the streets in SPOTS and counts every lookup, in place
# of the real one (the server runs in this process, so the swap reaches it)
@pytest.fixture
def geocoder(monkeypatch):
    lookups = []

    class Found:
        def __init__(self, latitude, longitude):
            self.latitude, self.longitude = latitude, longitude

    class Geocoder:
        def __init__(self, user_agent=None):
            pass

        def geocode(self, address):
            lookups.append(address)
            street = address.split(",")[0]
            return Found(*SPOTS[street]) if street in SPOTS else None

    monkeypatch.setattr(location, "Nominatim", Geocoder)
    return lookups


# The whole sign-up, screen by screen. Returns the account's login token.
def sign_up(server, outbox, person):
    email = person["email"]

    # verify-email.tsx, then verify-code.tsx
    assert call(server, "POST", "/api/auth/request-code", {"email": email})[0] == 200
    status, verified = call(server, "POST", "/api/auth/verify", {"email": email, "code": code_for(outbox, email)})
    assert status == 200

    # set-password.tsx: the new account is signed in from here on. Newer
    # versions of /verify return a short-lived sign-up token that set-password
    # needs; older ones don't, and set-password reads the email instead, so
    # both are sent
    status, body = call(server, "POST", "/api/auth/set-password", {"email": email, "password": PASSWORD},
                        token=verified.get("token"))
    assert status == 201
    token = body["token"]

    # create-car.tsx saves everything from the earlier screens in one request
    car = person.get("car", {"make": "", "model": "", "year": "", "color": ""})
    status, body = call(server, "POST", "/api/users/update", {
        "email": email, "first_name": person["firstName"], "last_name": person["lastName"],
        "major": person["major"], "graduation_year": person["graduationYear"],
        "street": person["street"], "city": person["city"], "state": person["state"],
        "zip": person["zipCode"], "schedule": person["schedule"], "driver": person["driver"],
        "car_make": car["make"], "car_model": car["model"], "car_year": car["year"],
        "car_color": car["color"],
    }, token=token)
    assert status == 200, body
    return token


# sign-in.tsx
def log_in(server, email):
    status, body = call(server, "POST", "/api/auth/login", {"email": email, "password": PASSWORD})
    assert status == 200, body
    return body["token"]


# The browse URL the filter menu builds (buildBrowseUrl in services/browse-users.ts)
def browse(server, token, **options):
    query = "&".join(f"{key}={value}" for key, value in options.items() if value)
    return call(server, "GET", "/api/users/" + (f"?{query}" if query else ""), token=token)


def names(users):
    return [user["first_name"] for user in users]


# ---- signing up ----

def test_rider_and_driver_sign_up_and_log_in(server, outbox, geocoder):
    sign_up(server, outbox, RIDER)
    sign_up(server, outbox, DRIVER)

    # sign-in.tsx on a later day
    rider, driver = log_in(server, RIDER["email"]), log_in(server, DRIVER["email"])

    # personal-profile.tsx loads /me
    status, me = call(server, "GET", "/api/users/me", token=rider)
    assert status == 200
    assert (me["first_name"], me["last_name"], me["major"]) == ("Ava", "Delgado", "Biology")
    assert me["schedule_hours"] == [[9, 17], None, [9, 17], None, [9, 17]]
    assert json.loads(me["schedule"]) == me["schedule_hours"]
    assert (me["latitude"], me["longitude"]) == SPOTS["1 Elm St"]
    assert "password" not in me

    # A rider has no car; the driver's car is saved from create-car
    assert call(server, "GET", "/api/users/car", token=rider)[1] is None
    status, car = call(server, "GET", "/api/users/car", token=driver)
    assert status == 200
    assert (car["make"], car["model"], car["color"], car["year"]) == ("Honda", "Civic", "Blue", 2018)


# create-car sends graduation_year, but /api/users/update only reads grad_year,
# so the year picked during sign-up is dropped
@pytest.mark.xfail(strict=True, reason="sign-up sends graduation_year; the update route reads grad_year")
def test_graduation_year_from_sign_up_is_saved(server, outbox, geocoder):
    token = sign_up(server, outbox, RIDER)
    assert call(server, "GET", "/api/users/me", token=token)[1]["grad_year"] == 2027


# ---- browsing ----

def test_browse_with_the_filter_menu(server, outbox, geocoder):
    rider = sign_up(server, outbox, RIDER)
    sign_up(server, outbox, DRIVER)
    sign_up(server, outbox, {**RIDER, "email": "cmw1185@psu.edu", "firstName": "Cara",
                             "lastName": "Wells", "street": "nowhere", "schedule": WEEKDAYS})

    # No filters: everyone but yourself, with no private fields
    status, users = browse(server, rider)
    assert status == 200
    assert sorted(names(users)) == ["Ben", "Cara"]
    for user in users:
        assert not {"password", "email", "phone", "street", "zip"} & set(user)

    # Role, from the menu's Driver / Rider choice
    assert names(browse(server, rider, role="driver")[1]) == ["Ben"]
    assert names(browse(server, rider, role="rider")[1]) == ["Cara"]

    # Sorting by name both ways
    assert names(browse(server, rider, sort="first_name")[1]) == ["Ben", "Cara"]
    assert names(browse(server, rider, sort="-first_name")[1]) == ["Cara", "Ben"]

    # The schedule match each card shows: the same MWF schedule is a full match
    by_name = {user["first_name"]: user for user in browse(server, rider)[1]}
    assert by_name["Ben"]["match"] == 100
    assert 0 <= by_name["Cara"]["match"] < 100

    # Distance is known for addresses that were found, and missing otherwise
    assert by_name["Ben"]["distance"] > 0
    assert by_name["Cara"].get("distance") is None

    # A sort the server doesn't know is a clear 400, not a crash
    status, body = browse(server, rider, sort="favorite_color")
    assert status == 400 and "can't sort by" in body["error"]


# ---- viewing a profile and contacting ----

def test_open_a_profile_and_reveal_contact_info(server, outbox, geocoder):
    rider = sign_up(server, outbox, RIDER)
    sign_up(server, outbox, DRIVER)
    ben = browse(server, rider, role="driver")[1][0]

    # user-profile.tsx: public details and the car, never the contact info
    status, profile = call(server, "GET", f"/api/users/{ben['id']}", token=rider)
    assert status == 200
    assert profile["first_name"] == "Ben" and profile["car"]["make"] == "Honda"
    assert profile["match"] == 100
    assert not {"email", "phone", "password", "street"} & set(profile)

    # "Tap to Reveal": the first time is recorded (201), later taps just show it (200)
    status, card = call(server, "POST", f"/api/contacts/{ben['id']}", token=rider)
    assert status == 201 and card["first_time"] is True
    assert card["email"] == DRIVER["email"]
    status, card = call(server, "POST", f"/api/contacts/{ben['id']}", token=rider)
    assert status == 200 and card["first_time"] is False

    # You can't contact yourself, and a missing user is a 404
    me = call(server, "GET", "/api/users/me", token=rider)[1]
    assert call(server, "POST", f"/api/contacts/{me['id']}", token=rider)[0] == 400
    assert call(server, "POST", "/api/contacts/999999", token=rider)[0] == 404


# ---- editing your profile ----

# The body components/profile.tsx's Save button sends: the whole profile, with
# empty fields as null and the address unchanged unless it was edited
def profile_save(me, **changes):
    body = {
        "first_name": me["first_name"], "last_name": me["last_name"],
        "description": me.get("description"), "gender": me.get("gender"), "major": me.get("major"),
        "grad_year": me.get("grad_year"), "preferred_payment": me.get("preferred_payment"),
        "phone": me.get("phone"), "schedule": me["schedule_hours"], "schedule_hours": me["schedule_hours"],
        "street": me.get("street"), "city": me.get("city"), "state": me.get("state"), "zip": me.get("zip"),
        "driver": me.get("car_id") is not None, "car_id": me.get("car_id"),
        "car_make": "-", "car_model": "-", "car_year": "2020", "car_color": "-",
    }
    body.update(changes)
    return body


def test_edit_and_save_your_profile(server, outbox, geocoder):
    token = sign_up(server, outbox, RIDER)
    me = call(server, "GET", "/api/users/me", token=token)[1]
    geocoder.clear()

    # Edit the description, payment and schedule (Tuesday added, Friday off)
    schedule = [[9, 17], [10, 14], [9, 17], None, None]
    status, saved = call(server, "POST", "/api/users/update", profile_save(
        me, description="Leaving campus at 5 most days", preferred_payment="Venmo",
        grad_year=2027, schedule=schedule, schedule_hours=schedule), token=token)
    assert status == 200, saved

    # The address didn't change, so it isn't looked up again and the location stays
    assert geocoder == []
    after = call(server, "GET", "/api/users/me", token=token)[1]
    assert after["description"] == "Leaving campus at 5 most days"
    assert after["preferred_payment"] == "Venmo" and after["grad_year"] == 2027
    assert after["schedule_hours"] == schedule
    assert (after["latitude"], after["longitude"]) == SPOTS["1 Elm St"]

    # Moving to a new address looks it up once and moves the location
    status, _ = call(server, "POST", "/api/users/update", profile_save(after, street="9 Oak Ave"), token=token)
    assert status == 200
    assert len(geocoder) == 1
    moved = call(server, "GET", "/api/users/me", token=token)[1]
    assert (moved["latitude"], moved["longitude"]) == SPOTS["9 Oak Ave"]

    # Text longer than the database holds gets a message the app can show
    status, body = call(server, "POST", "/api/users/update",
                        profile_save(moved, description="x" * 101), token=token)
    assert status == 400 and body["error"] == "Description can be at most 100 characters"
    assert call(server, "GET", "/api/users/me", token=token)[1]["description"] == "Leaving campus at 5 most days"


# ---- signed out ----

# Without a valid token every screen's request is refused, which is what sends
# the app back to sign in (installAuthFetch in api/session.ts)
@pytest.mark.parametrize("token", [None, "not-a-token"])
def test_signed_out_requests_are_refused(server, outbox, geocoder, token):
    sign_up(server, outbox, RIDER)
    for method, path in [("GET", "/api/users/"), ("GET", "/api/users/me"), ("GET", "/api/users/1"),
                         ("POST", "/api/users/update"), ("POST", "/api/contacts/1")]:
        status, _ = call(server, method, path, body={} if method == "POST" else None, token=token)
        assert status == 401, (method, path, status)
