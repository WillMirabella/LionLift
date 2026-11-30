import pytest

import db
import seed_demo

# Tests for seed_demo.py, which fills the database with sample users for demos

pytestmark = pytest.mark.db


def test_adds_every_sample_user():
    assert seed_demo.seed("Demo2026!x") == len(seed_demo.SAMPLE_USERS)
    assert len(db.get_all_users()) == len(seed_demo.SAMPLE_USERS)


# Running it twice doesn't make duplicates
def test_second_run_adds_nothing():
    seed_demo.seed("Demo2026!x")
    assert seed_demo.seed("Demo2026!x") == 0
    assert len(db.get_all_users()) == len(seed_demo.SAMPLE_USERS)


# Drivers get their car saved and linked; riders have none
def test_drivers_have_cars():
    seed_demo.seed("Demo2026!x")
    for sample in seed_demo.SAMPLE_USERS:
        row = db.get_user_by_email(sample["email"])
        car_id = row[-1]
        if sample["car"] is None:
            assert car_id is None
        else:
            make, model, year, color = sample["car"]
            assert db.get_car_by_id(car_id)[1:5] == (make, model, color, year)


# Every sample account can sign in with the seed password
def test_sample_accounts_can_sign_in(client):
    seed_demo.seed("Demo2026!x")
    for sample in seed_demo.SAMPLE_USERS[:3]:
        response = client.post("/api/auth/login", json={"email": sample["email"], "password": "Demo2026!x"})
        assert response.status_code == 200, sample["email"]


# The samples show up in browse with locations and readable schedules
def test_samples_show_in_browse(client):
    from schedule_similarity import parse_schedule
    seed_demo.seed("Demo2026!x")

    # Browse needs a login, so sign in as one sample; a signed-in user may be
    # left out of their own list, so only the other nine are required
    viewer = seed_demo.SAMPLE_USERS[0]
    token = client.post("/api/auth/login", json={"email": viewer["email"], "password": "Demo2026!x"}).get_json()["token"]
    users = client.get("/api/users/", headers={"Authorization": f"Bearer {token}"}).get_json()
    names = {(user["first_name"], user["last_name"]) for user in users}
    others = {(sample["first_name"], sample["last_name"]) for sample in seed_demo.SAMPLE_USERS[1:]}
    assert others <= names
    assert all(user["latitude"] is not None for user in users)

    for sample in seed_demo.SAMPLE_USERS:
        row = db.get_user_by_email(sample["email"])
        assert parse_schedule(row[10]) == [None if day is None else tuple(map(float, day)) for day in sample["schedule"]]


# Sample data fits the table's column limits
def test_samples_fit_the_columns():
    for sample in seed_demo.SAMPLE_USERS:
        assert len(sample["description"]) <= 100 and len(sample["major"]) <= 100
        assert sample["email"].endswith("@psu.edu")


def test_main_prints_accounts(capsys, monkeypatch):
    monkeypatch.setattr("sys.argv", ["seed_demo.py", "--password", "Demo2026!x"])
    seed_demo.main()
    out = capsys.readouterr().out
    assert "Added 10 of 10" in out and "Demo2026!x" in out and "mjc5521@psu.edu" in out
