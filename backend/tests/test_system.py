import json
import re
import threading
import urllib.error
import urllib.request

import pytest
from werkzeug.serving import make_server

import db
import routes.auth as auth

# System tests: the whole backend runs as a real HTTP server on a free port,
# backed by the PostgreSQL test database, and is used the way the app would use
# it, over the network. These catch problems the in-process tests can't, like
# JSON encoding, status codes and running several requests at once.

pytestmark = [pytest.mark.db, pytest.mark.system]


# Starts the real app on 127.0.0.1 with a free port, and stops it after the test
@pytest.fixture
def server():
    from app import app
    httpd = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()
    thread.join(timeout=5)


# Collects sent emails instead of printing them
@pytest.fixture
def outbox(monkeypatch):
    sent = []
    lock = threading.Lock()

    def capture(to, subject, body):
        with lock:
            sent.append((to, body))

    monkeypatch.setattr(auth, "send_email", capture)
    return sent


# Sends one HTTP request and returns (status code, parsed JSON or text)
def call(base, method, path, body=None, raw=None, content_type="application/json", token=None):
    data = raw if raw is not None else (None if body is None else json.dumps(body).encode())
    request = urllib.request.Request(base + path, data=data, method=method)
    if token is not None:
        request.add_header("Authorization", f"Bearer {token}")
    if data is not None:
        request.add_header("Content-Type", content_type)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            status, text = response.status, response.read().decode()
    # 4xx and 5xx responses come back as errors, but still have a body
    except urllib.error.HTTPError as error:
        status, text = error.code, error.read().decode()
    try:
        return status, json.loads(text)
    except ValueError:
        return status, text


# A sign-in token, the same kind /api/auth/login gives the app
def signed_in_token(email="jmb5521@psu.edu"):
    from tests.conftest import auth_header
    return auth_header(email)["Authorization"].split(" ", 1)[1]


def code_for(outbox, email):
    body = [body for to, body in outbox if to == email][-1]
    return re.search(r"\b(\d{6})\b", body).group(1)


def wrong_code(code):
    return "000000" if code != "000000" else "111111"


# ---- basics ----

def test_home_page(server):
    status, body = call(server, "GET", "/")
    assert status == 200 and "Hello" in body


def test_unknown_route_is_404(server):
    assert call(server, "GET", "/api/nothing-here")[0] == 404


# ---- signing in ----

def test_sign_in_journey(server, outbox):
    email = "abc123@psu.edu"
    assert call(server, "POST", "/api/auth/request-code", {"email": "ABC123@PSU.EDU"}) == (200, {"status": "code_sent"})

    # Asking again right away is refused
    status, body = call(server, "POST", "/api/auth/request-code", {"email": email})
    assert status == 429 and body["error"]

    # A wrong code doesn't sign in, the right one does
    code = code_for(outbox, email)
    assert call(server, "POST", "/api/auth/verify", {"email": email, "code": wrong_code(code)})[1] == {"error": "Incorrect code"}
    status, verified = call(server, "POST", "/api/auth/verify", {"email": email, "code": f" {code} "})
    assert status == 200 and verified["status"] == "verified"
    assert db.is_email_verified(email)

    # Once the account is created, no new code is sent
    status, _ = call(server, "POST", "/api/auth/set-password", {"email": email, "password": "Abc12345!"},
                     token=verified.get("token"))
    assert status == 201
    assert call(server, "POST", "/api/auth/request-code", {"email": email}) == (200, {"status": "already_verified"})
    assert len(outbox) == 1


def test_lockout_after_five_wrong_codes(server, outbox):
    email = "abc123@psu.edu"
    call(server, "POST", "/api/auth/request-code", {"email": email})
    code = code_for(outbox, email)
    for _ in range(5):
        call(server, "POST", "/api/auth/verify", {"email": email, "code": wrong_code(code)})
    status, body = call(server, "POST", "/api/auth/verify", {"email": email, "code": code})
    assert status == 400 and "Too many attempts" in body["error"]
    assert not db.is_email_verified(email)


@pytest.mark.parametrize("raw, content_type", [
    (b"", "application/json"),
    (b"not json", "application/json"),
    (b"email=abc123@psu.edu", "application/x-www-form-urlencoded"),
    (b'{"email": 5}', "application/json"),
    (b'{"email": "abc@gmail.com"}', "application/json"),
])
def test_bad_sign_in_requests_are_400(server, outbox, raw, content_type):
    status, body = call(server, "POST", "/api/auth/request-code", raw=raw, content_type=content_type)
    assert status == 400 and body["error"]
    assert outbox == []


def test_many_sign_ins_at_once(server, outbox):
    emails = [f"user{i}@psu.edu" for i in range(12)]
    results = {}

    def sign_in(email):
        results[email] = call(server, "POST", "/api/auth/request-code", {"email": email})[0]

    threads = [threading.Thread(target=sign_in, args=(email,)) for email in emails]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert all(results[email] == 200 for email in emails)
    assert sorted(to for to, body in outbox) == sorted(emails)
    assert all(db.get_verification(email) is not None for email in emails)


# ---- creating an account and signing in ----

# The whole sign-up the app does: verify the email, set a password, then log in
def test_sign_up_and_log_in(server, outbox):
    email, password = "new1@psu.edu", "Abc12345!"
    assert call(server, "POST", "/api/auth/request-code", {"email": email})[0] == 200
    status, verified = call(server, "POST", "/api/auth/verify", {"email": email, "code": code_for(outbox, email)})
    assert status == 200
    # Newer versions of /verify return the sign-up token set-password needs
    status, body = call(server, "POST", "/api/auth/set-password", {"email": email, "password": password},
                        token=verified.get("token"))
    assert status == 201 and body["token"].count(".") == 2

    # The new account is signed in already: its token opens its own profile
    status, me = call(server, "GET", "/api/users/me", token=body["token"])
    assert status == 200 and me["email"] == email

    status, body = call(server, "POST", "/api/auth/login", {"email": email, "password": password})
    assert status == 200 and body["token"].count(".") == 2

    # Without a token, the app's data is off limits
    assert call(server, "GET", "/api/users/")[0] == 401

    status, body = call(server, "POST", "/api/auth/login", {"email": email, "password": "wrong123!"})
    assert status == 400 and body["error"]


# Students saved with a location show up on the map near where they live. The
# map reads the browse list, which only gives an approximate location.
def test_saved_locations_show_on_the_map(server, save_user):
    save_user("a@psu.edu", latitude=40.1175, longitude=-75.1091)
    save_user("b@psu.edu", latitude=None, longitude=None)
    save_user("jmb5521@psu.edu")
    status, users = call(server, "GET", "/api/users/", token=signed_in_token())
    assert status == 200
    points = [(user["latitude"], user["longitude"]) for user in users if user.get("latitude") is not None]
    assert len(points) == 1
    assert abs(points[0][0] - 40.1175) <= 0.015 + 1e-9


# ---- browsing (needs the #22/#23 users route) ----

def test_new_users_show_up_in_browse_without_private_fields(server, outbox, save_user):
    pytest.importorskip("user_search")

    # Sign in, then save a profile the way the sign-up screen will
    for email, last in (("aa1@psu.edu", "Zimmer"), ("bb2@psu.edu", "Adams")):
        call(server, "POST", "/api/auth/request-code", {"email": email})
        call(server, "POST", "/api/auth/verify", {"email": email, "code": code_for(outbox, email)})
        save_user(email, last_name=last, gender="female", major="Biology", schedule=[(9, 17)] * 5)

    status, users = call(server, "GET", "/api/users/?sort=last_name", token=signed_in_token())
    assert status == 200
    assert [user["last_name"] for user in users] == ["Adams", "Zimmer"]
    for user in users:
        assert not {"password", "phone", "email", "street", "zip"} & set(user)
