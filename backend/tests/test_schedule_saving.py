import json

import pytest

import db
from schedule_similarity import parse_day
from tests.conftest import USER_COLUMNS, auth_header

# Tests for saving a schedule when editing a profile (POST /api/users/update).
# A schedule with days left blank was saved in Postgres' array format,
# "{{9,17},{NULL,NULL}}", which the app's JSON.parse can't read, so the edit
# screen crashed. A plain null day made the save itself fail.

URL = "/api/users/update"
ME = "/api/users/me"
EMAIL = "jmb5521@psu.edu"


def raw_row():
    return dict(zip(USER_COLUMNS, db.get_user_by_email(EMAIL)))


def update(client, body):
    return client.post(URL, json=body, headers=auth_header(EMAIL))


# ---- reading a blank day ----

# A day saved as {NULL,NULL} is a day off, like NULL
@pytest.mark.parametrize("day", ["{NULL,NULL}", '"{NULL,NULL}"', "(,)", [None, None], None, "NULL"])
def test_blank_day_is_a_day_off(day):
    assert parse_day(day) is None


# ---- saving a schedule ----

@pytest.mark.db
@pytest.mark.parametrize("schedule", [
    [[9, 17], None, [10, 15], None, None],
    [[9, 17], [None, None], [10, 15], [None, None], [None, None]],
    "[[9,17],null,[10,15],null,null]",
    [[9, 17], [], [10, 15]],
])
def test_partly_filled_schedule_saves_as_json(client, save_user, schedule):
    save_user(EMAIL)
    response = update(client, {"schedule": schedule})
    assert response.status_code == 200

    # Stored as JSON with lowercase null, so the app's JSON.parse works on it
    stored = raw_row()["schedule"]
    assert json.loads(stored) == [[9, 17], None, [10, 15], None, None]
    assert "NULL" not in stored

    # And it reads back the same way through the profile route
    me = client.get(ME, headers=auth_header(EMAIL)).get_json()
    assert me["schedule_hours"] == [[9, 17], None, [10, 15], None, None]
    assert json.loads(me["schedule"]) == me["schedule_hours"]


# A day where the arrival and departure are the same slot shows nothing
# selected in the editor, so it's saved as a day off
@pytest.mark.db
def test_zero_length_day_is_a_day_off(client, save_user):
    save_user(EMAIL)
    assert update(client, {"schedule": [[12, 12], [9, 17]]}).status_code == 200
    assert json.loads(raw_row()["schedule"]) == [None, [9, 17], None, None, None]


# Clearing the whole schedule
@pytest.mark.db
@pytest.mark.parametrize("schedule", [None, "", [None] * 5])
def test_empty_schedule(client, save_user, schedule):
    save_user(EMAIL, schedule=[(9, 17)] * 5)
    assert update(client, {"schedule": schedule}).status_code == 200
    assert json.loads(raw_row()["schedule"]) == [None] * 5


# Something that isn't a schedule is refused and nothing is changed
@pytest.mark.db
@pytest.mark.parametrize("schedule", ["not a schedule", [[9, 17, 3]], [["x", "y"]], {"monday": [9, 17]}, [[9, 17]] * 8])
def test_bad_schedule_is_400(client, save_user, schedule):
    save_user(EMAIL, schedule=[(9, 17)] * 5)
    before = raw_row()["schedule"]
    response = update(client, {"schedule": schedule, "first_name": "Changed"})
    assert response.status_code == 400
    assert raw_row()["schedule"] == before and raw_row()["first_name"] == "Joseph"


# A schedule already saved in the old array format still reads, and is sent
# to the app as JSON, so existing accounts don't crash the edit screen
@pytest.mark.db
def test_old_saved_schedule_is_sent_as_json(client, save_user):
    save_user(EMAIL)
    conn = db.get_connection()
    curr = conn.cursor()
    curr.execute("UPDATE users SET schedule = %s WHERE email = %s;",
                 ("{{9,17},{NULL,NULL},{10,15},{NULL,NULL},{NULL,NULL}}", EMAIL))
    conn.commit()
    conn.close()

    me = client.get(ME, headers=auth_header(EMAIL)).get_json()
    assert me["schedule_hours"] == [[9, 17], None, [10, 15], None, None]
    assert json.loads(me["schedule"]) == me["schedule_hours"]


# Saving an edit and then editing again round-trips cleanly
@pytest.mark.db
def test_edit_twice(client, save_user):
    save_user(EMAIL)
    update(client, {"schedule": [[9, 17], None, None, None, None]})
    me = client.get(ME, headers=auth_header(EMAIL)).get_json()
    hours = json.loads(me["schedule"])
    hours[2] = [10, 15]
    assert update(client, {"schedule": hours}).status_code == 200
    assert json.loads(raw_row()["schedule"]) == [[9, 17], None, [10, 15], None, None]


# Signed out, nothing can be edited
@pytest.mark.db
def test_update_needs_a_login(client, save_user):
    save_user(EMAIL)
    response = client.post(URL, json={"first_name": "Kevin"}, headers={"Authorization": ""})
    assert response.status_code == 401
    assert raw_row()["first_name"] == "Joseph"
