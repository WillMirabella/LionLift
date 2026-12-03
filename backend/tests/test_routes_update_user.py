import pytest

import db
import services.location as location
from tests.conftest import USER_COLUMNS, signup_header

# Tests for POST /api/users/update, which the last sign-up step and the
# profile screen's Save button both use,
# and for services/location.py, which turns the address into coordinates.
# The geocoder is never called for real (see _no_real_geocoding in conftest.py).

URL = "/api/users/update"


# A geocoder that finds every address at the same spot
class FoundGeocoder:
    def __init__(self, user_agent=None):
        self.user_agent = user_agent

    def geocode(self, address):
        FoundGeocoder.last_address = address
        return type("Location", (), {"latitude": 40.1175, "longitude": -75.1091})()


def profile(email="abc123@psu.edu", **changes):
    body = {"email": email, "first_name": "Hannah", "last_name": "Okafor", "major": "Biology",
            "grad_year": "2027", "description": "hi", "street": "1600 Woodland Rd",
            "city": "Abington", "state": "PA", "zip": "19001", "schedule": None, "driver": "false"}
    body.update(changes)
    return body


# Creates the account and returns the sign-in header set-password gives back
def new_account(client, email="abc123@psu.edu"):
    response = client.post("/api/auth/set-password", json={"email": email, "password": "Abc12345!"},
                           headers=signup_header(email))
    return {"Authorization": f"Bearer {response.get_json()['token']}"}


def row_for(email):
    return dict(zip(USER_COLUMNS, db.get_user_by_email(email)))


# ---- services/location.py ----

def test_address_is_joined_for_the_geocoder(monkeypatch):
    monkeypatch.setattr(location, "Nominatim", FoundGeocoder)
    assert location.address_to_lat_long("1 Main St", "Abington", "PA", "19001") == (40.1175, -75.1091)
    assert FoundGeocoder.last_address == "1 Main St, Abington, PA, 19001"


def test_address_not_found_is_none():
    assert location.address_to_lat_long("nowhere", "", "", "") == (None, None)


# ---- the route, against the real database ----

@pytest.mark.db
def test_fills_in_the_new_account(client, monkeypatch):
    monkeypatch.setattr(location, "Nominatim", FoundGeocoder)
    headers = new_account(client)
    response = client.post(URL, json=profile(), headers=headers)
    assert response.status_code == 200
    row = row_for("abc123@psu.edu")
    assert (row["first_name"], row["last_name"], row["major"], row["grad_year"]) == ("Hannah", "Okafor", "Biology", 2027)
    assert (row["street"], row["city"], row["state"], row["zip"]) == ("1600 Woodland Rd", "Abington", "PA", "19001")
    assert (float(row["latitude"]), float(row["longitude"])) == (40.1175, -75.1091)
    assert len(db.get_all_users()) == 1


# The password set at sign-up survives the profile update
@pytest.mark.db
def test_password_is_kept(client):
    headers = new_account(client)
    client.post(URL, json=profile(), headers=headers)
    assert client.post("/api/auth/login", json={"email": "abc123@psu.edu", "password": "Abc12345!"}).status_code == 200


# A driver gets a car saved and linked to their account
@pytest.mark.db
def test_driver_gets_a_car(client):
    headers = new_account(client)
    body = profile(driver="true", car_make="Honda", car_model="Civic", car_year="2021", car_color="White")
    assert client.post(URL, json=body, headers=headers).status_code == 200
    car_id = row_for("abc123@psu.edu")["car_id"]
    assert car_id is not None
    assert db.get_car_by_id(car_id)[1:] == ("Honda", "Civic", "White", 2021, 4)


# An address the geocoder can't find is saved without coordinates
@pytest.mark.db
def test_unknown_address_has_no_location(client):
    headers = new_account(client)
    client.post(URL, json=profile(street="nowhere"), headers=headers)
    row = row_for("abc123@psu.edu")
    assert row["latitude"] is None and row["longitude"] is None


# ---- who can change a profile ----

# Without a sign-in token, nothing is changed
@pytest.mark.db
@pytest.mark.parametrize("header", ["", "Bearer not-a-token"])
def test_update_needs_a_login(client, header):
    new_account(client)
    response = client.post(URL, json=profile(first_name="Kevin"), headers={"Authorization": header})
    assert response.status_code == 401
    assert row_for("abc123@psu.edu")["first_name"] is None


# Signed in as one person, you can't change someone else's profile: an email
# in the body is ignored and only your own account is changed
@pytest.mark.db
def test_cannot_update_someone_else(client):
    new_account(client, "abc123@psu.edu")
    mine = new_account(client, "kmr5530@psu.edu")
    response = client.post(URL, json=profile(email="abc123@psu.edu", first_name="Kevin"), headers=mine)
    assert response.status_code == 200
    assert row_for("abc123@psu.edu")["first_name"] is None
    assert row_for("kmr5530@psu.edu")["first_name"] == "Kevin"


# The email comes from the token, so the body doesn't need one
@pytest.mark.db
def test_email_comes_from_the_token(client):
    headers = new_account(client)
    body = profile()
    del body["email"]
    assert client.post(URL, json=body, headers=headers).status_code == 200
    assert row_for("abc123@psu.edu")["first_name"] == "Hannah"


# A valid token for an email with no account is refused, and nothing is saved
@pytest.mark.db
def test_token_without_an_account_is_refused(client):
    from tests.conftest import auth_header
    body = profile(email="nobody@psu.edu")
    assert client.post(URL, json=body, headers=auth_header("nobody@psu.edu")).status_code == 401
    assert db.get_user_by_email("nobody@psu.edu") is None
