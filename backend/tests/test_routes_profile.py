import pytest
from flask_jwt_extended import create_access_token

import db
from tests.conftest import signup_header

# Tests for GET /api/users/me (the signed-in user's own profile) and for what
# GET /api/users/ adds when the request is signed in: the viewer is left out,
# distances default to the viewer's location, and each user gets a match score.

ME = "/api/users/me"
BROWSE = "/api/users/"

# Monday to Friday, 9 to 5
NINE_TO_FIVE = [[9, 17]] * 5


# Rows for the viewer (id 1) and two others, served instead of the database
@pytest.fixture
def rows(monkeypatch, make_row):
    data = [
        make_row(1, "Ryan", "Castillo", schedule=NINE_TO_FIVE, latitude="40.1175", longitude="-75.1091"),
        make_row(2, "Maya", "Patel", schedule=NINE_TO_FIVE, latitude="40.2000", longitude="-75.1091"),
        make_row(3, "Owen", "Brooks", schedule=[[18, 22]] * 5),
    ]
    by_email = {row[1]: row for row in data}
    monkeypatch.setattr(db, "get_all_users", lambda: data)
    monkeypatch.setattr(db, "get_user_by_email", lambda email: by_email.get(email))
    return data


# Browse and profiles need a login. Every request here carries a valid token
# for an email with no account, unless the test passes its own header, so
# "no viewer" cases still have no match or distance.
@pytest.fixture(autouse=True)
def _visitor(client):
    client.environ_base["HTTP_AUTHORIZATION"] = signed_in(client, "visitor@psu.edu")["Authorization"]


# Authorization header for a token made by the app itself
def signed_in(client, email="user1@psu.edu"):
    with client.application.app_context():
        token = create_access_token(identity=email)
    return {"Authorization": f"Bearer {token}"}


# ---- /api/users/me ----

def test_me_returns_own_profile(client, rows):
    response = client.get(ME, headers=signed_in(client))
    assert response.status_code == 200
    data = response.get_json()
    assert data["id"] == 1 and data["first_name"] == "Ryan" and data["last_name"] == "Castillo"
    assert data["email"] == "user1@psu.edu"


def test_me_never_sends_the_password(client, rows):
    assert "password" not in client.get(ME, headers=signed_in(client)).get_json()


# Stored text coordinates come back as numbers
def test_me_coordinates_are_numbers(client, rows):
    data = client.get(ME, headers=signed_in(client)).get_json()
    assert data["latitude"] == pytest.approx(40.1175) and data["longitude"] == pytest.approx(-75.1091)


@pytest.mark.parametrize("headers", [
    {"Authorization": ""},
    {"Authorization": "Bearer not-a-token"},
    {"Authorization": "Basic abc"},
])
def test_me_needs_a_valid_token(client, rows, headers):
    response = client.get(ME, headers=headers)
    assert response.status_code == 401
    assert isinstance(response.get_json()["error"], str)


# A token signed with a different key is refused
def test_me_refuses_a_forged_token(client, rows):
    from flask import Flask
    from flask_jwt_extended import JWTManager
    other = Flask("other")
    other.config["JWT_SECRET_KEY"] = "a-completely-different-secret-key-123"
    JWTManager(other)
    with other.app_context():
        forged = create_access_token(identity="user1@psu.edu")
    assert client.get(ME, headers={"Authorization": f"Bearer {forged}"}).status_code == 401


# A valid token for an account that no longer exists
def test_me_for_a_deleted_account_is_401(client, rows):
    assert client.get(ME, headers=signed_in(client, "gone@psu.edu")).status_code == 401


# The schedule comes back ready to draw: one [arrival, departure] per weekday
def test_me_schedule_hours(client, rows):
    data = client.get(ME, headers=signed_in(client)).get_json()
    assert data["schedule_hours"] == [[9, 17]] * 5


# Days off are null, and a schedule saved as database text is read too
def test_browse_schedule_hours_from_text(client, monkeypatch, make_row):
    rows = [make_row(1, schedule='{"(09:30,17:00)",NULL,"(08:00,12:15)"}')]
    monkeypatch.setattr(db, "get_all_users", lambda: rows)
    data = client.get(BROWSE).get_json()
    assert data[0]["schedule_hours"] == [[9.5, 17], None, [8, 12.25], None, None]


# An unreadable schedule is sent as null rather than failing the request
def test_unreadable_schedule_hours_is_null(client, monkeypatch, make_row):
    rows = [make_row(1, schedule="not a schedule")]
    monkeypatch.setattr(db, "get_all_users", lambda: rows)
    assert client.get(BROWSE).get_json()[0]["schedule_hours"] is None


# ---- /api/users/ when signed in ----

def test_signed_in_browse_leaves_out_the_viewer(client, rows):
    ids = [user["id"] for user in client.get(BROWSE, headers=signed_in(client)).get_json()]
    assert sorted(ids) == [2, 3]


# Same hours score 100, hours far apart score 0
def test_signed_in_browse_adds_match(client, rows):
    data = {user["id"]: user for user in client.get(BROWSE, headers=signed_in(client)).get_json()}
    assert data[2]["match"] == 100
    assert data[3]["match"] == 0


# Without lat and lon, distance is measured from the viewer's own location.
# 0.0825 degrees of latitude is about 5.7 miles.
def test_signed_in_browse_measures_from_viewer(client, rows):
    data = client.get(BROWSE + "?sort=distance", headers=signed_in(client)).get_json()
    assert [user["id"] for user in data] == [2, 3]
    assert 5 < data[0]["distance"] < 6.5
    assert data[1]["distance"] is None


# lat and lon given in the query win over the viewer's location
def test_query_location_wins(client, rows):
    data = client.get(BROWSE + "?lat=40.2&lon=-75.1091&sort=distance", headers=signed_in(client)).get_json()
    assert data[0]["id"] == 2 and data[0]["distance"] < 1


# Signed out, or with a bad token, browse and profiles are refused
@pytest.mark.parametrize("url", [BROWSE, "/api/users/2"])
@pytest.mark.parametrize("headers", [{"Authorization": ""}, {"Authorization": "Bearer not-a-token"}])
def test_signed_out_is_401(client, rows, url, headers):
    response = client.get(url, headers=headers)
    assert response.status_code == 401 and response.get_json()["error"]


# A valid token whose account no longer exists still browses, but there's
# no viewer to measure from, so no match or distance
def test_browse_without_an_account_has_no_match(client, rows):
    data = client.get(BROWSE).get_json()
    assert sorted(user["id"] for user in data) == [1, 2, 3]
    assert all("match" not in user for user in data)


# Someone who hasn't entered a schedule has no match rather than 0%
def test_no_schedule_has_no_match(client, monkeypatch, make_row):
    data = [make_row(1, schedule=NINE_TO_FIVE), make_row(2, schedule=None)]
    monkeypatch.setattr(db, "get_all_users", lambda: data)
    monkeypatch.setattr(db, "get_user_by_email", lambda email: data[0] if email == "user1@psu.edu" else None)
    assert client.get(BROWSE, headers=signed_in(client)).get_json()[0]["match"] is None


# The same when the viewer is the one without a schedule
def test_viewer_without_schedule_sees_no_match(client, monkeypatch, make_row):
    data = [make_row(1, schedule=None), make_row(2, schedule=NINE_TO_FIVE)]
    monkeypatch.setattr(db, "get_all_users", lambda: data)
    monkeypatch.setattr(db, "get_user_by_email", lambda email: data[0] if email == "user1@psu.edu" else None)
    assert client.get(BROWSE, headers=signed_in(client)).get_json()[0]["match"] is None


# A schedule that can't be read gives no match instead of a crash
def test_unreadable_schedule_has_no_match(client, monkeypatch, make_row):
    data = [make_row(1, schedule=NINE_TO_FIVE), make_row(2, schedule="not a schedule")]
    monkeypatch.setattr(db, "get_all_users", lambda: data)
    monkeypatch.setattr(db, "get_user_by_email", lambda email: data[0] if email == "user1@psu.edu" else None)
    users = client.get(BROWSE, headers=signed_in(client)).get_json()
    assert [user["id"] for user in users] == [2]
    assert users[0]["match"] is None


# Private fields stay hidden when signed in too
def test_signed_in_browse_hides_private_fields(client, rows):
    for user in client.get(BROWSE, headers=signed_in(client)).get_json():
        assert not {"password", "phone", "email", "street", "zip"} & set(user)


# ---- /api/users/<id> ----

# Rows by id as well as by email, for the single-profile route
@pytest.fixture
def rows_by_id(monkeypatch, rows):
    monkeypatch.setattr(db, "get_user_by_id", lambda user_id: next((r for r in rows if r[0] == user_id), None))
    monkeypatch.setattr(db, "get_car_by_id", lambda car_id: (car_id, "Honda", "Civic", "White", 2021, 4))
    return rows


def test_profile_of_another_user(client, rows_by_id):
    data = client.get("/api/users/2").get_json()
    assert (data["id"], data["first_name"], data["last_name"]) == (2, "Maya", "Patel")
    assert data["schedule_hours"] == [[9, 17]] * 5


def test_profile_hides_private_fields(client, rows_by_id):
    data = client.get("/api/users/2", headers=signed_in(client)).get_json()
    assert not {"password", "phone", "email", "street", "zip"} & set(data)


# Location is rounded to about a mile, like the browse list
def test_profile_location_is_approximate(client, rows_by_id):
    data = client.get("/api/users/2").get_json()
    assert (data["latitude"], data["longitude"]) != (40.2, -75.1091)
    assert abs(data["latitude"] - 40.2) < 0.02


# Signed in, the profile has the match and the distance from the viewer
def test_profile_match_and_distance_when_signed_in(client, rows_by_id):
    data = client.get("/api/users/2", headers=signed_in(client)).get_json()
    assert data["match"] == 100
    assert 5 < data["distance"] < 6.5


def test_profile_without_an_account_has_no_match(client, rows_by_id):
    data = client.get("/api/users/2").get_json()
    assert "match" not in data and "distance" not in data


# The viewer has no location saved, so there's no distance, but still a match
def test_profile_viewer_without_location(client, rows_by_id):
    data = client.get("/api/users/2", headers=signed_in(client, "user3@psu.edu")).get_json()
    assert "distance" not in data and data["match"] == 0


def test_profile_car(client, monkeypatch, make_row):
    data = [make_row(5, car_id=7), make_row(6)]
    monkeypatch.setattr(db, "get_user_by_id", lambda user_id: next((r for r in data if r[0] == user_id), None))
    monkeypatch.setattr(db, "get_car_by_id", lambda car_id: (car_id, "Honda", "Civic", "White", 2021, 4) if car_id == 7 else None)
    assert client.get("/api/users/5").get_json()["car"] == {"make": "Honda", "model": "Civic", "color": "White", "year": 2021, "capacity": 4}
    assert client.get("/api/users/6").get_json()["car"] is None


# A car_id that points at a missing car is treated as no car
def test_profile_missing_car(client, monkeypatch, make_row):
    monkeypatch.setattr(db, "get_user_by_id", lambda user_id: make_row(5, car_id=8))
    monkeypatch.setattr(db, "get_car_by_id", lambda car_id: None)
    assert client.get("/api/users/5").get_json()["car"] is None


def test_profile_unknown_user_is_404(client, rows_by_id):
    response = client.get("/api/users/99")
    assert response.status_code == 404 and response.get_json()["error"]


# ---- against the real database ----

@pytest.mark.db
def test_me_with_database(client):
    body = {"email": "abc123@psu.edu", "password": "Abc12345!"}
    assert client.post("/api/auth/set-password", json=body, headers=signup_header("abc123@psu.edu")).status_code == 201
    token = client.post("/api/auth/login", json=body).get_json()["token"]
    data = client.get(ME, headers={"Authorization": f"Bearer {token}"}).get_json()
    assert data["email"] == "abc123@psu.edu" and "password" not in data


# Setting a password signs the new account in: its token works right away
@pytest.mark.db
def test_new_account_is_signed_in(client):
    response = client.post("/api/auth/set-password", json={"email": "abc123@psu.edu", "password": "Abc12345!"},
                           headers=signup_header("abc123@psu.edu"))
    token = response.get_json()["token"]
    data = client.get(ME, headers={"Authorization": f"Bearer {token}"}).get_json()
    assert data["email"] == "abc123@psu.edu"


# Tokens last a week, not flask_jwt_extended's default 15 minutes
def test_tokens_last_a_week(client):
    from datetime import timedelta
    assert client.application.config["JWT_ACCESS_TOKEN_EXPIRES"] == timedelta(days=7)
