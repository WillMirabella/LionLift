import psycopg2
import pytest

import db
from user_search import USER_COLUMNS, UsersTableOutOfDate, row_to_user

# A local database made before the users table changed keeps its old table,
# because CREATE TABLE IF NOT EXISTS never updates a table that already
# exists. These tests make sure that case gives a clear error saying how to
# fix it, instead of values showing up under the wrong names, and that the
# column order a table was created in no longer matters.

URL = "/api/users/"


# Browsing needs a login, so every test here is signed in
@pytest.fixture(autouse=True)
def _signed_in(logged_in_client):
    return logged_in_client


def run_sql(sql, params=()):
    conn = db.get_connection()
    curr = conn.cursor()
    curr.execute(sql, params)
    conn.commit()
    conn.close()


# The users table as it was before sign-up was reworked (13 columns)
OLD_TABLE = """
    DROP TABLE IF EXISTS contacts, profile_pictures;
    DROP TABLE users;
    CREATE TABLE users (
        id SERIAL PRIMARY KEY, first_name VARCHAR(100), last_name VARCHAR(100), phone VARCHAR(100),
        email VARCHAR(100), gender VARCHAR(100), description VARCHAR(100), grad_year INTEGER,
        major VARCHAR(100), schedule VARCHAR(100), address VARCHAR(100), preferred_payment VARCHAR(100),
        car_id INTEGER
    );
    INSERT INTO users (first_name, last_name, phone, email, gender, description)
    VALUES ('Megan', 'Doyle', '2155550177', 'mrd5512@psu.edu', 'Female', 'Commutes from Ambler');
"""


# ---- an old table gives a clear error ----

@pytest.mark.db
def test_old_table_raises_out_of_date():
    run_sql(OLD_TABLE)
    with pytest.raises(UsersTableOutOfDate) as error:
        db.get_all_users()
    message = str(error.value)
    assert "out of date" in message and "db.clear_relations(); db.create_relations()" in message


# Browse answers with a 500 whose message says how to fix it, instead of
# phone numbers under first_name
@pytest.mark.db
def test_old_table_browse_explains_the_fix(client, monkeypatch):
    run_sql(OLD_TABLE)
    monkeypatch.setitem(client.application.config, "PROPAGATE_EXCEPTIONS", False)
    response = client.get(URL)
    assert response.status_code == 500
    assert "out of date" in response.get_json()["error"]
    assert "2155550177" not in response.get_data(as_text=True)


# The rebuild command in the message really fixes it
@pytest.mark.db
def test_rebuild_fixes_an_old_table(save_user):
    run_sql(OLD_TABLE)
    db.clear_relations()
    db.create_relations()
    save_user("mrd5512@psu.edu", first_name="Megan", last_name="Doyle")
    user = row_to_user(db.get_all_users()[0])
    assert (user["first_name"], user["last_name"], user["email"]) == ("Megan", "Doyle", "mrd5512@psu.edu")


# ---- column order no longer matters ----

# A table with every column, but created in a different order, still reads
# each value under its own name
@pytest.mark.db
def test_reordered_table_reads_by_name(client):
    columns = {
        "id": "SERIAL PRIMARY KEY", "grad_year": "INTEGER", "car_id": "INTEGER",
    }
    shuffled = list(reversed(USER_COLUMNS))
    definitions = ", ".join(f"{name} {columns.get(name, 'VARCHAR(100)')}" for name in shuffled)
    run_sql(f"DROP TABLE IF EXISTS contacts, profile_pictures; DROP TABLE users; CREATE TABLE users ({definitions});")
    run_sql("INSERT INTO users (email, first_name, last_name, phone, gender, grad_year) "
            "VALUES ('mrd5512@psu.edu', 'Megan', 'Doyle', '2155550177', 'Female', 2027);")
    data = client.get(URL).get_json()
    assert (data[0]["first_name"], data[0]["last_name"], data[0]["gender"], data[0]["grad_year"]) == \
        ("Megan", "Doyle", "Female", 2027)
    assert "phone" not in data[0] and "email" not in data[0]


# A column added later (at the end of the table) doesn't shift anything
@pytest.mark.db
def test_extra_column_is_ignored(client, save_user):
    save_user("mrd5512@psu.edu", first_name="Megan", last_name="Doyle")
    run_sql("ALTER TABLE users ADD COLUMN nickname VARCHAR(100) DEFAULT 'Meg';")
    data = client.get(URL).get_json()
    assert (data[0]["first_name"], data[0]["last_name"]) == ("Megan", "Doyle")
    assert "nickname" not in data[0]


# ---- the row check ----

def test_short_row_says_how_to_fix_it():
    with pytest.raises(UsersTableOutOfDate) as error:
        row_to_user((1,) * 13)
    assert "expected 19 columns, got 13" in str(error.value)
    assert "db.create_relations()" in str(error.value)


# Code that catches ValueError still catches it
def test_out_of_date_is_a_value_error():
    assert issubclass(UsersTableOutOfDate, ValueError)


# Other database errors aren't mistaken for an old table
@pytest.mark.db
def test_other_errors_pass_through(monkeypatch):
    def broken():
        raise psycopg2.OperationalError("connection lost")

    monkeypatch.setattr(db, "get_connection", broken)
    with pytest.raises(psycopg2.OperationalError):
        db.get_all_users()
