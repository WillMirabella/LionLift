from models.car import Car
from schedule_similarity import schedule_similarity
import db

class User:
    def __init__(self, email, password, first_name=None, last_name=None, phone=None, gender=None, description=None, grad_year=None, major=None, street=None, city=None, state=None, zip=None, latitude=None, longitude=None, schedule=None, preferred_payment=None, car_id=None):
        self.email = email
        self.password = password
        self.first_name = first_name
        self.last_name = last_name
        self.phone = phone
        self.gender = gender
        self.description = description
        self.grad_year = grad_year
        self.major = major
        if(schedule==None): self.schedule = [None] * 5 # List of tuples (start_time, end_time) for each weekday (0=Monday, 4=Friday)
        else: self.schedule=schedule
        self.street = street
        self.city = city
        self.state = state
        self.zip = zip
        self.latitude = latitude
        self.longitude = longitude
        self.preferred_payment = preferred_payment
        self.car_id = car_id
        # Set once the user is saved (to_db) or loaded (from_db)
        self.id = None

    def __str__(self):
        # Format schedule
        DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday"]
        result = []
        for day_index, day in enumerate(DAYS):
            if self.schedule[day_index] is not None:
                start_time, end_time = self.schedule[day_index]
                result.append(f"\t{day}: {start_time} - {end_time}")

        schedule_str = "\n" if result else str(None)
        schedule_str += "\n".join(result)

        return ("id: " + str(self.id) +
                "\nfirst_name: " + self.first_name +
                "\nlast_name: " + self.last_name +
                "\nphone: " + str(self.phone) +
                "\nemail: " + self.email +
                "\npassword: " + self.password +
                "\ngender: " + self.gender +
                "\ndescription: " + self.description +
                "\ngrad_year: " + str(self.grad_year) +
                "\nmajor: " + self.major +
                "\nstreet: " + str(self.street) +
                "\ncity: " + str(self.city) +
                "\nstate: " + str(self.state) +
                "\nzip: " + str(self.zip) +
                "\nlatitude: " + str(self.latitude) +
                "\nlongitude: " + str(self.longitude) +
                "\npreferred_payment: " + str(self.preferred_payment) +
                "\nschedule: " + schedule_str +
                "\ncar_id: " + str(self.car_id))

    # Promotes a user to a driver by filling in extra fields and links a user to a specified car
    def make_driver(self, car_id):
        self.car_id = car_id
        
        db.update_user(self)

    
    def set_day_schedule(self, day_index, start_time, end_time):
        if day_index < 0 or day_index > 4:
            raise ValueError("day_index must be between 0 and 4 (inclusive)")
        elif start_time >= end_time:
            raise ValueError("start_time must be less than end_time")
        elif start_time < 0 or start_time > 24 or end_time < 0 or end_time > 24:
            raise ValueError("start_time and end_time must be between 0 and 24 (inclusive)")

        self.schedule[day_index] = (start_time, end_time)

    # Returns how compatible this user's schedule is with another user's, from 0 to 100
    def schedule_similarity(self, other):
        return schedule_similarity(self.schedule, other.schedule)

    # Creates a user object from a row of the db
    @classmethod
    def from_db(cls, id):
        # Imported here because user_search would otherwise be loaded with this module
        from schedule_similarity import parse_schedule
        from user_search import row_to_user

        row = db.get_user_by_id(id)
        if row is None:
            return None
        # Read by column name, so the order of the columns doesn't matter
        data = row_to_user(row)
        schedule = data["schedule"]
        try:
            schedule = parse_schedule(schedule) if schedule is not None else None
        except ValueError:
            pass
        new_user = User(
            data["email"], data["password"], data["first_name"], data["last_name"], data["phone"],
            data["gender"], data["description"], data["grad_year"], data["major"], data["street"],
            data["city"], data["state"], data["zip"], data["latitude"], data["longitude"], schedule,
            data["preferred_payment"], data["car_id"],
        )
        new_user.id = data["id"]
        return new_user

    # Adds a newly created user to the db and returns its id
    def to_db(self):
        self.id = db.insert_user(self)
        return self.id