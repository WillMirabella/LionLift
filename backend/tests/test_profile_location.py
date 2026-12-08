import pytest

import db
import services.location as location
from tests.conftest import USER_COLUMNS, auth_header

# Tests for the saved location when editing a profile (POST /api/users/update).
# The app sends the whole profile on every save, address included, and the
# address used to be looked up again each time. When that lookup failed, the
# saved location was replaced with nothing, even if only the description changed.

URL = "/api/users/update"
EMAIL = "jmb5521@psu.edu"
SAVED = (40.1175, -75.1091)  # the location _build_user saves

# The whole profile the way the app's save sends it, with the saved address
FULL_SAVE = {
    "first_name": "Joseph", "last_name": "Bennett", "description": "new description",
    "street": "1 School Ln", "city": "Abington", "state": "PA", "zip": "19001",
    "schedule": [None] * 5, "driver": False, "car_id": None,
}


def saved_location():
    row = dict(zip(USER_COLUMNS, db.get_user_by_email(EMAIL)))
    if row["latitude"] is None:
        return None
    return float(row["latitude"]), float(row["longitude"])


def update(client, body):
    return client.post(URL, json=body, headers=auth_header(EMAIL))


# A geocoder that finds every address at the given spot and counts lookups
def fake_geocoder(monkeypatch, latitude, longitude):
    lookups = []

    class Found:
        def __init__(self):
            self.latitude, self.longitude = latitude, longitude

    class Geocoder:
        def __init__(self, user_agent=None):
            pass

        def geocode(self, address):
            lookups.append(address)
            return Found()

    monkeypatch.setattr(location, "Nominatim", Geocoder)
    return lookups


# ---- the address didn't change: no lookup, location kept ----

# The test geocoder finds nothing, so a lookup here would erase the location
@pytest.mark.db
@pytest.mark.parametrize("body", [
    {"description": "only the description"},
    FULL_SAVE,
    {**FULL_SAVE, "zip": " 19001 "},
])
def test_saving_without_an_address_change_keeps_the_location(client, save_user, body):
    save_user(EMAIL)
    assert update(client, body).status_code == 200
    assert saved_location() == SAVED


@pytest.mark.db
def test_unchanged_address_is_not_looked_up(client, save_user, monkeypatch):
    save_user(EMAIL)
    lookups = fake_geocoder(monkeypatch, 1.0, 2.0)
    assert update(client, FULL_SAVE).status_code == 200
    assert lookups == []
    assert saved_location() == SAVED


# ---- the address changed ----

@pytest.mark.db
def test_new_address_is_looked_up(client, save_user, monkeypatch):
    save_user(EMAIL)
    lookups = fake_geocoder(monkeypatch, 40.2, -75.2)
    response = update(client, {**FULL_SAVE, "street": "20 Old York Rd"})
    assert response.status_code == 200
    assert lookups == ["20 Old York Rd, Abington, PA, 19001"]
    assert saved_location() == (40.2, -75.2)
    assert response.get_json()["latitude"] == 40.2


# An address that can't be found has no location, not the old one
@pytest.mark.db
def test_new_address_that_cant_be_found_clears_the_location(client, save_user):
    save_user(EMAIL)
    assert update(client, {**FULL_SAVE, "street": "nowhere"}).status_code == 200
    assert saved_location() is None


# Clearing the address clears the location without looking anything up
@pytest.mark.db
def test_clearing_the_address(client, save_user, monkeypatch):
    save_user(EMAIL)
    lookups = fake_geocoder(monkeypatch, 1.0, 2.0)
    body = {**FULL_SAVE, "street": None, "city": None, "state": None, "zip": None}
    assert update(client, body).status_code == 200
    assert lookups == []
    assert saved_location() is None


# The app's "-" placeholder for an empty field counts as empty, so a user
# with no address saved isn't looked up as "-, -, -, -"
@pytest.mark.db
def test_placeholder_address_counts_as_empty(client, save_user, monkeypatch):
    save_user(EMAIL, street=None, city=None, state=None, zip=None, latitude=None, longitude=None)
    lookups = fake_geocoder(monkeypatch, 1.0, 2.0)
    body = {**FULL_SAVE, "street": "-", "city": "-", "state": "-", "zip": "-"}
    assert update(client, body).status_code == 200
    assert lookups == []


# ---- text longer than the database column ----

# Used to fail with a server error, so the app's Save did nothing

@pytest.mark.db
def test_long_description(client, save_user):
    save_user(EMAIL)
    response = update(client, {"description": "x" * 501})
    assert response.status_code == 400
    assert response.get_json()["error"] == "Description can be at most 500 characters"
    assert update(client, {"description": "x" * 500}).status_code == 200
    # Other text fields hold 100
    response = update(client, {"major": "x" * 101})
    assert (response.status_code, response.get_json()["error"]) == (400, "Major can be at most 100 characters")
