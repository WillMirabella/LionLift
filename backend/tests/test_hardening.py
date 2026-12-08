import base64
import threading

import pytest

import db
from routes.auth import LOCKOUT_MINUTES, MAX_LOGIN_ATTEMPTS
from tests.test_integration import (DRIVER, PASSWORD, RIDER, geocoder,  # noqa: F401 (fixture)
                                    log_in, profile_save, sign_up)
from tests.test_system import call, outbox, server  # noqa: F401 (fixtures)

# Checks that requests the app would never send can't be used against other
# users or the server: editing someone else's car, guessing passwords, and
# oversized requests. They run against the real server over HTTP and the
# PostgreSQL test database.

pytestmark = [pytest.mark.db, pytest.mark.system]

WRONG = "NotMyPassword1!"


def me(server, token):
    status, body = call(server, "GET", "/api/users/me", token=token)
    assert status == 200, body
    return body


def car_row(car_id):
    return db.get_car_by_id(car_id)


def login(server, email, password):
    return call(server, "POST", "/api/auth/login", {"email": email, "password": password})


# ---- car_id from the request is ignored ----

def test_profile_save_cant_take_over_another_users_car(server, outbox, geocoder):
    driver = sign_up(server, outbox, DRIVER)
    rider = sign_up(server, outbox, RIDER)
    driver_car = me(server, driver)["car_id"]
    assert driver_car
    before = car_row(driver_car)

    # The rider sends the driver's car_id with car details, as a modified app could
    body = {**profile_save(me(server, rider)), "car_id": driver_car, "driver": True,
            "car_make": "Stolen", "car_model": "Car", "car_year": "1999", "car_color": "Black"}
    status, saved = call(server, "POST", "/api/users/update", body, token=rider)
    assert status == 200, saved

    # The driver's car is untouched, and the rider got a car of their own
    assert car_row(driver_car) == before
    assert saved["car_id"] and saved["car_id"] != driver_car
    assert me(server, rider)["car_id"] == saved["car_id"]


def test_profile_save_cant_clear_or_change_your_own_car_id(server, outbox, geocoder):
    driver = sign_up(server, outbox, DRIVER)
    mine = me(server, driver)["car_id"]
    for value in (None, 0, mine + 1000):
        status, saved = call(server, "POST", "/api/users/update",
                             {**profile_save(me(server, driver)), "car_id": value}, token=driver)
        assert status == 200, saved
        assert me(server, driver)["car_id"] == mine


def test_driver_can_still_edit_their_own_car(server, outbox, geocoder):
    driver = sign_up(server, outbox, DRIVER)
    mine = me(server, driver)["car_id"]
    body = {**profile_save(me(server, driver)), "driver": True,
            "car_make": "Toyota", "car_model": "Corolla", "car_year": "2020", "car_color": "Red"}
    status, saved = call(server, "POST", "/api/users/update", body, token=driver)
    assert status == 200, saved
    assert saved["car_id"] == mine
    status, car = call(server, "GET", "/api/users/car", token=driver)
    assert status == 200, car
    assert (car["make"], car["model"]) == ("Toyota", "Corolla")


# ---- sign-in attempt limit ----

def test_sign_in_locks_after_too_many_wrong_passwords(server, outbox, geocoder):
    email = RIDER["email"]
    sign_up(server, outbox, RIDER)
    for _ in range(MAX_LOGIN_ATTEMPTS):
        assert login(server, email, WRONG) == (400, {"error": "Invalid credentials"})

    # Even the right password is refused until the window ends, so the limit
    # can't be used to learn which guess was right
    status, body = login(server, email, PASSWORD)
    assert status == 429 and str(LOCKOUT_MINUTES) in body["error"]


def test_lock_ends_when_the_window_ends(server, outbox, geocoder):
    email = RIDER["email"]
    sign_up(server, outbox, RIDER)
    for _ in range(MAX_LOGIN_ATTEMPTS + 3):
        login(server, email, WRONG)
    assert login(server, email, PASSWORD)[0] == 429

    # Move the window's start back past its length
    conn = db.get_connection()
    conn.cursor().execute(
        "UPDATE login_attempts SET window_start = NOW() - make_interval(mins => %s) WHERE email = %s;",
        (LOCKOUT_MINUTES, email))
    conn.commit()
    conn.close()
    assert login(server, email, PASSWORD)[0] == 200


def test_correct_password_resets_the_count(server, outbox, geocoder):
    email = RIDER["email"]
    sign_up(server, outbox, RIDER)
    for _ in range(MAX_LOGIN_ATTEMPTS - 1):
        login(server, email, WRONG)
    log_in(server, email)
    # A full set of attempts is allowed again
    for _ in range(MAX_LOGIN_ATTEMPTS - 1):
        assert login(server, email, WRONG)[0] == 400
    log_in(server, email)


def test_limit_is_per_email_and_ignores_case(server, outbox, geocoder):
    sign_up(server, outbox, RIDER)
    sign_up(server, outbox, DRIVER)
    for i in range(MAX_LOGIN_ATTEMPTS):
        # Changing the case or adding spaces is the same account
        login(server, RIDER["email"].upper() if i % 2 else f" {RIDER['email']} ", WRONG)
    assert login(server, RIDER["email"], PASSWORD)[0] == 429
    log_in(server, DRIVER["email"])


def test_unknown_emails_are_limited_the_same_way(server):
    for _ in range(MAX_LOGIN_ATTEMPTS):
        assert login(server, "nobody9@psu.edu", WRONG)[0] == 400
    assert login(server, "nobody9@psu.edu", WRONG)[0] == 429


def test_simultaneous_guesses_cant_pass_the_limit(server, outbox, geocoder):
    email = RIDER["email"]
    sign_up(server, outbox, RIDER)
    statuses = []
    lock = threading.Lock()

    def guess():
        status = login(server, email, WRONG)[0]
        with lock:
            statuses.append(status)

    threads = [threading.Thread(target=guess) for _ in range(3 * MAX_LOGIN_ATTEMPTS)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    # Exactly MAX_LOGIN_ATTEMPTS passwords were checked; the rest were refused
    assert statuses.count(400) == MAX_LOGIN_ATTEMPTS
    assert statuses.count(429) == 2 * MAX_LOGIN_ATTEMPTS


def test_overlong_email_is_refused_without_counting(server):
    assert login(server, "a" * 300 + "@psu.edu", WRONG) == (400, {"error": "Invalid credentials"})


# ---- request size ----

def test_oversized_request_is_refused_as_json(server):
    status, body = call(server, "POST", "/api/auth/login", raw=b"{" + b" " * (3 * 1024 * 1024) + b"}")
    assert status == 413
    assert body == {"error": "That request is too large"}


def test_largest_allowed_picture_still_uploads(server, outbox, geocoder):
    token = sign_up(server, outbox, RIDER)
    image = b"\xff\xd8\xff\xe0" + b"\0" * (1024 * 1024 - 6) + b"\xff\xd9"
    assert len(image) == 1024 * 1024
    status, body = call(server, "POST", "/api/users/me/picture",
                        {"image": base64.b64encode(image).decode()}, token=token)
    assert (status, body) == (200, {"status": "picture_saved"})
