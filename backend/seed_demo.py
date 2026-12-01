"""Fills the database with sample users for demos and testing the app by hand.

Run from the backend folder with the database running:
    python seed_demo.py
    python seed_demo.py --password "SomethingElse1!"

Every sample account uses the same password, printed at the end, so anyone
running the demo can sign in as any of them. Running it again skips accounts
that already exist, so it never makes duplicates. Addresses are near Penn
State Abington and come with coordinates, so nothing is looked up online.
"""
import argparse

from flask_bcrypt import generate_password_hash

import db
from models.car import Car
from models.user import User

DEFAULT_PASSWORD = "LionLift2026!"

# Weekday schedules, Monday to Friday, as (arrival, departure) hours or None for a day off
MWF_MORNING = [(9, 14), None, (9, 14), None, (9, 14)]
TTH_MORNING = [None, (8.5, 13.5), None, (8.5, 13.5), None]
FULL_WEEK = [(9, 16)] * 5
FULL_WEEK_EARLY = [(8, 15)] * 5
MIXED = [(10, 15), (9, 13), (10, 15), (9, 13), None]

# Drivers' schedules are set close to some riders' so the demo shows a range
# of match scores, from near 100% down to 0%
MWF_MORNING_DRIVER = [(9, 14.5), None, (9, 14.5), None, (9, 14.5)]
TTH_MORNING_DRIVER = [None, (8.75, 14), None, (8.75, 14), None]
MON_TO_WED = [(10, 15), (9, 13), (10, 16.5), None, None]

# Sample users. "car" is (make, model, year, color) for drivers, None for riders.
SAMPLE_USERS = [
    dict(email="mjc5521@psu.edu", first_name="Marcus", last_name="Coleman", gender="Male", grad_year=2026,
         major="Information Sciences and Technology", description="Driving in from Willow Grove most days.",
         street="35 N York Rd", city="Willow Grove", state="PA", zip="19090", latitude=40.1440, longitude=-75.1157,
         schedule=FULL_WEEK, payment="Venmo", phone="2155550101", car=("Honda", "Civic", 2018, "Silver")),
    dict(email="sap6603@psu.edu", first_name="Sofia", last_name="Pereira", gender="Female", grad_year=2027,
         major="Psychology", description="Morning classes MWF, happy to split gas.",
         street="210 Greenwood Ave", city="Jenkintown", state="PA", zip="19046", latitude=40.0957, longitude=-75.1252,
         schedule=MWF_MORNING, payment="Zelle", phone="2155550102", car=None),
    dict(email="dtn4410@psu.edu", first_name="David", last_name="Nguyen", gender="Male", grad_year=2027,
         major="Computer Science", description="Can take two riders, leaving Horsham around 8:30.",
         street="500 Horsham Rd", city="Horsham", state="PA", zip="19044", latitude=40.1784, longitude=-75.1285,
         schedule=FULL_WEEK_EARLY, payment="Cash", phone="2155550103", car=("Toyota", "Corolla", 2020, "Blue")),
    dict(email="rlb3127@psu.edu", first_name="Rachel", last_name="Bennett", gender="Female", grad_year=2028,
         major="Biology", description="Tuesday and Thursday labs, need a ride from Glenside.",
         street="12 Easton Rd", city="Glenside", state="PA", zip="19038", latitude=40.1023, longitude=-75.1527,
         schedule=TTH_MORNING, payment="Venmo", phone="2155550104", car=None),
    dict(email="jao2289@psu.edu", first_name="James", last_name="Okafor", gender="Male", grad_year=2026,
         major="Business", description="Commuting from Warminster, open to regular carpools.",
         street="100 W Street Rd", city="Warminster", state="PA", zip="18974", latitude=40.1993, longitude=-75.0924,
         schedule=MWF_MORNING_DRIVER, payment="Venmo", phone="2155550105", car=("Ford", "Escape", 2019, "Black")),
    dict(email="eks7714@psu.edu", first_name="Emily", last_name="Schneider", gender="Female", grad_year=2028,
         major="Nursing", description="Early clinicals, flexible on pickup spot.",
         street="45 S York Rd", city="Hatboro", state="PA", zip="19040", latitude=40.1748, longitude=-75.1063,
         schedule=FULL_WEEK, payment="Cash", phone="2155550106", car=None),
    dict(email="avr5048@psu.edu", first_name="Andre", last_name="Rivera", gender="Male", grad_year=2027,
         major="Criminal Justice", description="Tuesdays and Thursdays, leaving Elkins Park around 8:15.",
         street="800 Township Line Rd", city="Elkins Park", state="PA", zip="19027", latitude=40.0773, longitude=-75.1271,
         schedule=TTH_MORNING_DRIVER, payment="Zelle", phone="2155550107", car=("Hyundai", "Elantra", 2021, "White")),
    dict(email="pks3392@psu.edu", first_name="Priya", last_name="Shah", gender="Female", grad_year=2026,
         major="Accounting", description="Need rides most mornings from Huntingdon Valley.",
         street="2600 Philmont Ave", city="Huntingdon Valley", state="PA", zip="19006", latitude=40.1393, longitude=-75.0613,
         schedule=MIXED, payment="Venmo", phone="2155550108", car=None),
    dict(email="tmk6650@psu.edu", first_name="Tyler", last_name="Kowalski", gender="Male", grad_year=2028,
         major="Engineering", description="Driving from Fort Washington Monday to Wednesday.",
         street="400 Pennsylvania Ave", city="Fort Washington", state="PA", zip="19034", latitude=40.1415, longitude=-75.2093,
         schedule=MON_TO_WED, payment="Cash", phone="2155550109", car=("Subaru", "Impreza", 2017, "Green")),
    dict(email="nlw2075@psu.edu", first_name="Nia", last_name="Washington", gender="Female", grad_year=2027,
         major="Communications", description="Living near campus, can ride most days.",
         street="1200 Old York Rd", city="Abington", state="PA", zip="19001", latitude=40.1206, longitude=-75.1180,
         schedule=FULL_WEEK_EARLY, payment="Zelle", phone="2155550110", car=None),
]


# Saves one sample user (and their car, for drivers). Returns True if it was
# added, False if an account with that email already existed.
def add_user(sample, password_hash):
    if db.get_user_by_email(sample["email"]) is not None:
        return False

    car_id = None
    if sample["car"] is not None:
        make, model, year, color = sample["car"]
        car_id = Car(None, make, model, year, color).id

    user = User(sample["email"], password_hash, sample["first_name"], sample["last_name"], sample["phone"],
                sample["gender"], sample["description"], sample["grad_year"], sample["major"], sample["street"],
                sample["city"], sample["state"], sample["zip"], sample["latitude"], sample["longitude"],
                sample["schedule"], sample["payment"], car_id)
    db.insert_user(user)
    return True


# Adds every sample user that isn't there yet. Returns how many were added.
def seed(password=DEFAULT_PASSWORD):
    db.create_relations()
    password_hash = generate_password_hash(password).decode("utf-8")
    return sum(add_user(sample, password_hash) for sample in SAMPLE_USERS)


def main():
    parser = argparse.ArgumentParser(description="Add sample LionLift users for demos.")
    parser.add_argument("--password", default=DEFAULT_PASSWORD, help="password for every sample account")
    args = parser.parse_args()

    added = seed(args.password)
    drivers = sum(sample["car"] is not None for sample in SAMPLE_USERS)
    print(f"Added {added} of {len(SAMPLE_USERS)} sample users ({drivers} drivers in the set).")
    print(f"Sign in as any of them with password: {args.password}")
    for sample in SAMPLE_USERS:
        role = "driver" if sample["car"] else "rider"
        print(f"  {sample['email']:<18} {sample['first_name']} {sample['last_name']} ({role})")


if __name__ == "__main__":
    main()
