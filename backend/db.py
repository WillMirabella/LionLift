import psycopg2
import random

# This method establishes a connection with a postgres server
# It is currently configured to connect to a server on your local machine
# You MUST have a database running for it to work
#
# I included a guide below
# https://www.w3schools.com/postgresql/postgresql_install.php
#
# Eventually, we can reconfigure this for a remote server
def get_connection():
    try:
        return psycopg2.connect(
            database="postgres",
            user="postgres",
            password="password",
            host="127.0.0.1",
            port=5432,
        )
        print("Connection to PostgreSQL established successfully.")
    except:
        print("Connection to PostgreSQL failed.")
        return False

# Creates relations, if they don't already exist
def create_relations():
    query = """
        CREATE TABLE IF NOT EXISTS cars (
            id SERIAL PRIMARY KEY,
            make VARCHAR(100),
            model VARCHAR(100),
            color VARCHAR(100),
            year INTEGER,
            capacity INTEGER
        );
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            email VARCHAR(100),
            password VARCHAR(100),
            first_name VARCHAR(100),
            last_name VARCHAR(100),
            phone VARCHAR(100),
            gender VARCHAR(100),
            description VARCHAR(100),
            grad_year INTEGER,
            major VARCHAR(100),
            schedule VARCHAR(100),
            street VARCHAR(100),
            city VARCHAR(100),
            state VARCHAR(100),
            zip VARCHAR(100),
            latitude VARCHAR(100),
            longitude VARCHAR(100),
            preferred_payment VARCHAR(100),
            car_id INTEGER REFERENCES cars(id)
        );
        CREATE TABLE IF NOT EXISTS contacts (
            id SERIAL PRIMARY KEY,
            sender INTEGER REFERENCES users(id),
            receiver INTEGER REFERENCES users(id),
            method VARCHAR(100),
            datetime VARCHAR(100)
        );
        CREATE TABLE IF NOT EXISTS email_verifications (
            email VARCHAR(254) PRIMARY KEY,
            code_hash CHAR(64),
            expires_at TIMESTAMPTZ,
            attempts INTEGER NOT NULL DEFAULT 0,
            last_sent_at TIMESTAMPTZ,
            verified BOOLEAN NOT NULL DEFAULT FALSE
        );
    """
    conn = get_connection()
    curr = conn.cursor()
    curr.execute(query)
    conn.commit()
    conn.close()

# Deletes all relations, use with caution
def clear_relations():
    query = """
        DROP SCHEMA public CASCADE;
        CREATE SCHEMA public;
    """
    conn = get_connection()
    curr = conn.cursor()
    curr.execute(query)
    conn.commit()
    conn.close()

# Inserts a new user into the users relation and returns the new user_id
def insert_user(u):
    query = """
        INSERT INTO users (
            email, password, first_name, last_name, phone, gender,
            description, grad_year, major, street, city, state, zip,
            longitude, latitude, schedule, preferred_payment, car_id
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id;
    """
    new_user_data = (
        u.email, u.password, u.first_name, u.last_name, u.phone, u.gender,
        u.description, u.grad_year, u.major, u.street, u.city, u.state, u.zip,
        u.longitude, u.latitude, u.schedule, u.preferred_payment, u.car_id
    )
    conn = get_connection()
    curr = conn.cursor()
    curr.execute(query,new_user_data)
    conn.commit()
    new_id=curr.fetchone()[0]
    conn.close()

    return new_id

# Updates a row of the user relation
def update_user(u):
    query = """
        UPDATE users
        SET first_name = %s, last_name = %s, description = %s, phone = %s,
            gender = %s, grad_year = %s, major = %s, street = %s, city = %s,
            state = %s, zip = %s, longitude = %s, latitude = %s, schedule = %s,
            preferred_payment = %s, car_id = %s
        WHERE email = %s;
    """
    new_user_data = (
        u.get("first_name"),
        u.get("last_name"),
        u.get("description"),
        u.get("phone"),
        u.get("gender"),
        u.get("grad_year"),
        u.get("major"),
        u.get("street"),
        u.get("city"),
        u.get("state"),
        u.get("zip"),
        u.get("longitude"),
        u.get("latitude"),
        u.get("schedule"),
        u.get("preferred_payment"),
        u.get("car_id"),
        u.get("email"),
    )
    conn = get_connection()
    curr = conn.cursor()
    curr.execute(query, new_user_data)
    conn.commit()
    conn.close()

# Returns the data of the row in users with the specified id
def get_user_by_id(id):
    query = """
            SELECT * 
            FROM users 
            WHERE id =  %s;
        """
    conn = get_connection()
    curr = conn.cursor()
    curr.execute(query,(id,))
    row = curr.fetchone()
    conn.close()

    return row

# Returns the data of the row in users with the specified email
def get_user_by_email(email):
    query = """
            SELECT * 
            FROM users 
            WHERE email =  %s;
        """
    conn = get_connection()
    curr = conn.cursor()
    curr.execute(query,(email,))
    row = curr.fetchone()
    conn.close()

    return row


# Returns every user's locations
def get_users_locations():
    query = """
            SELECT first_name, last_name, latitude, longitude
            FROM users 
        """
    conn = get_connection()
    curr = conn.cursor()
    curr.execute(query)
    rows = curr.fetchall()
    conn.close()

    # Randomize location by about a mile
    offset = 0.015

    return [
        (
            first_name,
            last_name,
            round(float(lat) + random.uniform(-offset, offset), 5),
            round(float(lng) + random.uniform(-offset, offset), 5),
        )
        for first_name, last_name, lat, lng in rows
        if first_name is not None and last_name is not None and lat is not None and lng is not None
    ]

# Returns every row in the users relation, ordered by id, with the columns in
# the order of user_search.USER_COLUMNS. The columns are named instead of
# using SELECT *, so the result doesn't depend on the order the table was
# created in. A table missing a column (made before a column was added)
# raises UsersTableOutOfDate saying how to rebuild it.
def get_all_users():
    from user_search import RESET_HINT, USER_COLUMNS, UsersTableOutOfDate

    query = f"""
            SELECT {", ".join(USER_COLUMNS)}
            FROM users 
            ORDER BY id;
        """
    conn = get_connection()
    curr = conn.cursor()
    try:
        curr.execute(query)
        rows = curr.fetchall()
    except psycopg2.errors.UndefinedColumn as error:
        missing = str(error).split("\n")[0]
        raise UsersTableOutOfDate(f"the users table is out of date ({missing}), {RESET_HINT}") from error
    finally:
        conn.close()

    return rows

# Inserts a new car into the cars relation and returns the new id
def insert_car(c):
    query = """
        INSERT INTO cars (make, model, color, year, capacity) 
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id, make, model, color, year, capacity;
    """
    new_car_data= (c.make, c.model, c.color, c.year, c.capacity)

    conn = get_connection()
    curr = conn.cursor()
    curr.execute(query,new_car_data)
    conn.commit()
    new_id=curr.fetchone()[0]
    conn.close()
    return new_id

# Updates a row of the user relation
def update_car(c):
    query = """
        UPDATE cars
        SET make = %s, model = %s, color = %s, year = %s, capacity = %s
        WHERE id = %s;
    """
    new_car_data= (c.make, c.model, c.color, c.year, c.capacity, c.id)

    conn = get_connection()
    curr = conn.cursor()
    curr.execute(query,new_car_data)
    conn.commit()
    conn.close()

# Returns the data of the row in cars with the specified id
def get_car_by_id(id):
    query = """
            SELECT * 
            FROM cars 
            WHERE id = %s;
        """
    conn = get_connection()
    curr = conn.cursor()
    curr.execute(query,(id,))
    row = curr.fetchone()
    conn.close()

    return row

# Inserts a new contact into the contacts relation and returns the new id
def insert_contact(sender, receiver, method, datetime):
    query = """
        INSERT INTO contacts (sender, receiver, method, datetime) 
        VALUES (%s, %s, %s, %s)
        RETURNING id, sender, receiver, method
    """
    new_contact_data = (sender, receiver, method, datetime)

    conn = get_connection()
    curr = conn.cursor()
    curr.execute(query,new_contact_data)
    conn.commit()
    new_id=curr.fetchone()[0]
    conn.close()
    return new_id

# Returns the data of the row in contacts with the specified id
def get_contact_by_id(id):
    query = """
            SELECT * 
            FROM contacts 
            WHERE id = %s;
        """
    conn = get_connection()
    curr = conn.cursor()
    curr.execute(query,(id,))
    row = curr.fetchone()
    conn.close()

    return row
# Saves a new verification code for an email, replacing any older code
# The actual code is never stored, only its hash
def save_verification_code(email, code_hash, expires_at):
    query = """
        INSERT INTO email_verifications (email, code_hash, expires_at, attempts, last_sent_at)
        VALUES (%s, %s, %s, 0, NOW())
        ON CONFLICT (email) DO UPDATE
        SET code_hash = EXCLUDED.code_hash, expires_at = EXCLUDED.expires_at, attempts = 0, last_sent_at = NOW();
    """
    conn = get_connection()
    curr = conn.cursor()
    curr.execute(query,(email, code_hash, expires_at))
    conn.commit()
    conn.close()

# Returns (code_hash, expires_at, attempts, last_sent_at, verified) for an email, or None
def get_verification(email):
    query = """
            SELECT code_hash, expires_at, attempts, last_sent_at, verified
            FROM email_verifications
            WHERE email = %s;
        """
    conn = get_connection()
    curr = conn.cursor()
    curr.execute(query,(email,))
    row = curr.fetchone()
    conn.close()

    return row

# Counts a wrong guess against an email's current code
def increment_verification_attempts(email):
    query = """
        UPDATE email_verifications
        SET attempts = attempts + 1
        WHERE email = %s;
    """
    conn = get_connection()
    curr = conn.cursor()
    curr.execute(query,(email,))
    conn.commit()
    conn.close()

# Marks an email as verified and clears its code so it can't be reused
def mark_email_verified(email):
    query = """
        UPDATE email_verifications
        SET verified = TRUE, code_hash = NULL, expires_at = NULL
        WHERE email = %s;
    """
    conn = get_connection()
    curr = conn.cursor()
    curr.execute(query,(email,))
    conn.commit()
    conn.close()

# Returns True if the email has been verified
# Use this to block unverified users from other endpoints
def is_email_verified(email):
    row = get_verification(email)
    return row is not None and row[4]
