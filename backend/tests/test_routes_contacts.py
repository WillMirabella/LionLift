import pytest
from flask_jwt_extended import create_access_token

import bans
import db

# Tests for POST /api/contacts/<id> (reveal someone's email and phone, and
# record it) and GET /api/contacts/ (who you've contacted and who contacted
# you), against the real test database.

pytestmark = pytest.mark.db

URL = "/api/contacts/"


# Saves two users and returns their ids
@pytest.fixture
def pair(save_user):
    _, rider = save_user("lmh5102@psu.edu", first_name="Lauren", last_name="Hughes", phone="2155550142")
    _, driver = save_user("dpk2231@psu.edu", first_name="Daniel", last_name="Kim", phone="2675550118")
    return rider, driver


# Authorization header for a token made by the app itself
def as_user(client, email):
    with client.application.app_context():
        token = create_access_token(identity=email)
    return {"Authorization": f"Bearer {token}"}


def contact(client, user_id, email="lmh5102@psu.edu", **kwargs):
    return client.post(f"{URL}{user_id}", headers=as_user(client, email), **kwargs)


def contact_rows():
    conn = db.get_connection()
    curr = conn.cursor()
    curr.execute("SELECT sender, receiver, method FROM contacts ORDER BY id;")
    rows = curr.fetchall()
    conn.close()
    return rows


# ---- revealing contact info ----

def test_contact_reveals_email_and_phone(client, pair):
    rider, driver = pair
    response = contact(client, driver)
    assert response.status_code == 201
    data = response.get_json()
    assert (data["id"], data["first_name"], data["last_name"]) == (driver, "Daniel", "Kim")
    assert (data["email"], data["phone"]) == ("dpk2231@psu.edu", "2675550118")
    assert data["first_time"] is True and data["contacted_at"]


def test_contact_is_recorded(client, pair):
    rider, driver = pair
    contact(client, driver)
    assert contact_rows() == [(rider, driver, "reveal")]


# Pressing Contact again gives the same info but doesn't add a second record
def test_second_contact_is_not_recorded_again(client, pair):
    rider, driver = pair
    first = contact(client, driver).get_json()
    again = contact(client, driver)
    assert again.status_code == 200
    assert again.get_json()["first_time"] is False
    assert again.get_json()["contacted_at"] == first["contacted_at"]
    assert len(contact_rows()) == 1


# A method can be saved, e.g. how they plan to reach out
def test_method_is_saved(client, pair):
    rider, driver = pair
    contact(client, driver, json={"method": "text"})
    assert contact_rows() == [(rider, driver, "text")]


@pytest.mark.parametrize("body", [{"method": ""}, {"method": "   "}, {"method": 5}, {"method": "x" * 101}])
def test_bad_method_is_400(client, pair, body):
    assert contact(client, pair[1], json=body).status_code == 400
    assert contact_rows() == []


# Any body that isn't a JSON object is ignored and the default method is used
@pytest.mark.parametrize("raw", ["[1, 2]", "not json", "null"])
def test_odd_body_uses_default(client, pair, raw):
    response = contact(client, pair[1], data=raw, content_type="application/json")
    assert response.status_code == 201
    assert contact_rows()[0][2] == "reveal"


# ---- who may contact whom ----

@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer not-a-token"}])
def test_contact_needs_a_login(client, pair, headers):
    assert client.post(f"{URL}{pair[1]}", headers=headers).status_code == 401
    assert contact_rows() == []


# A valid token for an account that no longer exists
def test_contact_from_deleted_account_is_401(client, pair):
    assert contact(client, pair[1], email="gone123@psu.edu").status_code == 401


def test_cannot_contact_yourself(client, pair):
    assert contact(client, pair[0]).status_code == 400
    assert contact_rows() == []


def test_unknown_user_is_404(client, pair):
    assert contact(client, 999_999).status_code == 404


# A banned user can't contact anyone
def test_banned_user_cannot_contact(client, pair):
    bans.ban_email("lmh5102@psu.edu", "spam")
    assert contact(client, pair[1]).status_code == 403
    assert contact_rows() == []


# A banned user can't be contacted, and looks the same as a missing one
def test_banned_user_cannot_be_contacted(client, pair):
    bans.ban_email("dpk2231@psu.edu", "spam")
    response = contact(client, pair[1])
    assert response.status_code == 404
    assert response.get_json() == {"error": "User not found"}


# ---- listing contacts ----

def test_list_needs_a_login(client, pair):
    assert client.get(URL).status_code == 401


def test_list_is_empty_at_first(client, pair):
    assert client.get(URL, headers=as_user(client, "lmh5102@psu.edu")).get_json() == {"sent": [], "received": []}


# The rider sees the driver under sent; the driver sees the rider under received
def test_list_shows_both_sides(client, pair):
    rider, driver = pair
    contact(client, driver)
    mine = client.get(URL, headers=as_user(client, "lmh5102@psu.edu")).get_json()
    theirs = client.get(URL, headers=as_user(client, "dpk2231@psu.edu")).get_json()
    assert [c["id"] for c in mine["sent"]] == [driver] and mine["received"] == []
    assert mine["sent"][0]["phone"] == "2675550118"
    assert [c["id"] for c in theirs["received"]] == [rider] and theirs["sent"] == []
    assert theirs["received"][0]["email"] == "lmh5102@psu.edu"


# Newest first
def test_list_is_newest_first(client, pair, save_user, monkeypatch):
    import contacts
    rider, driver = pair
    _, third = save_user("ajt4410@psu.edu", first_name="Aaliyah", last_name="Turner")
    times = iter(["2026-11-20T10:00:00+00:00", "2026-11-21T10:00:00+00:00"])

    class Clock:
        @staticmethod
        def now(tz=None):
            from datetime import datetime
            return datetime.fromisoformat(next(times))

    monkeypatch.setattr(contacts, "datetime", Clock)
    contact(client, driver)
    contact(client, third)
    sent = client.get(URL, headers=as_user(client, "lmh5102@psu.edu")).get_json()["sent"]
    assert [c["id"] for c in sent] == [third, driver]


# Someone banned after the contact drops out of the list
def test_banned_contact_leaves_the_list(client, pair):
    contact(client, pair[1])
    bans.ban_email("dpk2231@psu.edu", "spam")
    assert client.get(URL, headers=as_user(client, "lmh5102@psu.edu")).get_json()["sent"] == []


# ---- contact info stays out of everything else ----

def test_browse_and_profile_never_show_contact_info(client, pair):
    rider, driver = pair
    headers = as_user(client, "lmh5102@psu.edu")
    contact(client, driver)
    for user in client.get("/api/users/", headers=headers).get_json():
        assert "email" not in user and "phone" not in user
    profile = client.get(f"/api/users/{driver}", headers=headers).get_json()
    assert "email" not in profile and "phone" not in profile
