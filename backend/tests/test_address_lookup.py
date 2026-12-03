import pytest
from geopy.exc import GeocoderServiceError, GeocoderTimedOut, GeocoderUnavailable

import db
import services.location as location
from tests.conftest import USER_COLUMNS, signup_header

# The last sign-up step (POST /api/users/update) looks up the address
# with an outside service. When that service fails, the profile must still be
# saved, just without coordinates, instead of the whole step failing.

pytestmark = pytest.mark.db

URL = "/api/users/update"
EMAIL = "kmr5530@psu.edu"


# A geocoder that fails the way the real one does when the service has problems
def failing_geocoder(error):
    class Geocoder:
        def __init__(self, user_agent=None):
            pass

        def geocode(self, address):
            raise error

    return Geocoder


def sign_up_and_fill_profile(client):
    token = client.post("/api/auth/set-password", json={"email": EMAIL, "password": "Lion2026!go"},
                        headers=signup_header(EMAIL)).get_json()["token"]
    return client.post(URL, headers={"Authorization": f"Bearer {token}"}, json={
        "email": EMAIL, "first_name": "Kayla", "last_name": "Romano", "major": "Psychology",
        "grad_year": "2027", "street": "1600 Woodland Rd", "city": "Abington", "state": "PA",
        "zip": "19001", "schedule": None, "driver": "false",
    })


def saved_row():
    return dict(zip(USER_COLUMNS, db.get_user_by_email(EMAIL)))


@pytest.mark.parametrize("error", [
    GeocoderUnavailable("service down"),
    GeocoderTimedOut("too slow"),
    GeocoderServiceError("403 Forbidden"),
])
def test_profile_is_saved_when_lookup_fails(client, monkeypatch, error):
    monkeypatch.setattr(location, "Nominatim", failing_geocoder(error))
    response = sign_up_and_fill_profile(client)
    assert response.status_code == 200
    row = saved_row()
    assert (row["first_name"], row["last_name"], row["major"]) == ("Kayla", "Romano", "Psychology")
    assert (row["street"], row["city"], row["state"], row["zip"]) == ("1600 Woodland Rd", "Abington", "PA", "19001")
    assert row["latitude"] is None and row["longitude"] is None


# When the lookup works, the coordinates are still saved
def test_coordinates_saved_when_lookup_works(client, monkeypatch):
    class Found:
        def __init__(self, user_agent=None):
            pass

        def geocode(self, address):
            return type("Location", (), {"latitude": 40.1153, "longitude": -75.1108})()

    monkeypatch.setattr(location, "Nominatim", Found)
    assert sign_up_and_fill_profile(client).status_code == 200
    row = saved_row()
    assert (float(row["latitude"]), float(row["longitude"])) == (40.1153, -75.1108)


# Only lookup-service errors are caught; a real bug still shows up as an error
def test_other_errors_are_not_hidden(client, monkeypatch):
    monkeypatch.setattr(location, "Nominatim", failing_geocoder(ZeroDivisionError("bug")))
    monkeypatch.setitem(client.application.config, "PROPAGATE_EXCEPTIONS", False)
    assert sign_up_and_fill_profile(client).status_code == 500
