import pytest

import db
import services.location as location
from tests.conftest import USER_COLUMNS

# Tests for POST /api/users/update-user, the last step of creating a profile,
# and for services/location.py, which turns the address into coordinates.
# The geocoder is never called for real (see _no_real_geocoding in conftest.py).

URL = "/api/users/update-user"


# A geocoder that finds every address at the same spot
class FoundGeocoder:
    def __init__(self, user_agent=None):
        self.user_agent = user_agent

    def geocode(self, address):
        FoundGeocoder.last_address = address
        return type("Location", (), {"latitude": 40.1175, "longitude": -75.1091})()


def profile(email="abc123@psu.edu", **changes):
    body = {"email": email, "first_name": "Hannah", "last_name": "Okafor", "major": "Biology",
            "graduation_year": "2027", "description": "hi", "street": "1600 Woodland Rd",
            "city": "Abington", "state": "PA", "zip_code": "19001", "schedule": None, "driver": "false"}
    body.update(changes)
    return body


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
    client.post("/api/auth/set-password", json={"email": "abc123@psu.edu", "password": "abc12345!"})
    response = client.post(URL, json=profile())
    assert response.status_code == 201
    row = row_for("abc123@psu.edu")
    assert (row["first_name"], row["last_name"], row["major"], row["grad_year"]) == ("Hannah", "Okafor", "Biology", 2027)
    assert (row["street"], row["city"], row["state"], row["zip"]) == ("1600 Woodland Rd", "Abington", "PA", "19001")
    assert (float(row["latitude"]), float(row["longitude"])) == (40.1175, -75.1091)
    assert len(db.get_all_users()) == 1


# The password set at sign-up survives the profile update
@pytest.mark.db
def test_password_is_kept(client):
    client.post("/api/auth/set-password", json={"email": "abc123@psu.edu", "password": "abc12345!"})
    client.post(URL, json=profile())
    assert client.post("/api/auth/login", json={"email": "abc123@psu.edu", "password": "abc12345!"}).status_code == 200


# A driver gets a car saved and linked to their account
@pytest.mark.db
def test_driver_gets_a_car(client):
    client.post("/api/auth/set-password", json={"email": "abc123@psu.edu", "password": "abc12345!"})
    body = profile(driver="true", car_make="Honda", car_model="Civic", car_year="2021", car_color="White")
    assert client.post(URL, json=body).status_code == 201
    car_id = row_for("abc123@psu.edu")["car_id"]
    assert car_id is not None
    assert db.get_car_by_id(car_id)[1:] == ("Honda", "Civic", "White", 2021, 4)


# An address the geocoder can't find is saved without coordinates
@pytest.mark.db
def test_unknown_address_has_no_location(client):
    client.post("/api/auth/set-password", json={"email": "abc123@psu.edu", "password": "abc12345!"})
    client.post(URL, json=profile(street="nowhere"))
    row = row_for("abc123@psu.edu")
    assert row["latitude"] is None and row["longitude"] is None


# ---- known bugs (recorded, not fixed here) ----

# Anyone who knows an email can rewrite that person's profile: the route
# doesn't ask for the token from /api/auth/login
@pytest.mark.db
@pytest.mark.xfail(reason="update-user doesn't require a login token")
def test_update_needs_a_login(client):
    client.post("/api/auth/set-password", json={"email": "abc123@psu.edu", "password": "abc12345!"})
    assert client.post(URL, json=profile(first_name="Kevin")).status_code == 401


@pytest.mark.db
@pytest.mark.xfail(reason="update-user reports success for an email with no account")
def test_unknown_email_is_404(client):
    assert client.post(URL, json=profile(email="nobody@psu.edu")).status_code == 404
