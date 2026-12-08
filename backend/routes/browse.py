import base64

from flask import Blueprint, Response, jsonify, request

import bans
import db
import json
from schedule_similarity import DAYS_PER_WEEK, parse_schedule, schedule_similarity, to_hours
from signed_in import current_user, login_required
from user_search import (UsersTableOutOfDate, approximate_location, parse_sort, row_to_user, search_users,
                         user_distance, user_location)
from services.location import miles_away as miles_away_service
from geopy.exc import GeopyError
from services.location import address_to_lat_long
from models.car import Car 

# Blueprint for browsing users, with filtering and sorting. It shares the
# /api/users prefix with routes/users.py but lives in its own file.
browse_bp = Blueprint("browse", __name__, url_prefix="/api/users")

# Fields left out of the browse list: the password hash, contact info, and the
# parts of the address that pin down where someone lives (city and state stay)
PRIVATE_FIELDS = ("password", "phone", "email", "street", "zip")

MAX_PICTURE_BYTES = 1024 * 1024


# An out-of-date users table is a server problem (500), but the message says
# exactly how to fix it, so it shows up in the app's error instead of as
# values under the wrong names
@browse_bp.errorhandler(UsersTableOutOfDate)
def users_table_out_of_date(error):
    return jsonify({"error": str(error)}), 500


# How well two users' schedules line up for sharing rides, as a whole
# percentage. None if either schedule can't be read, or if either person
# hasn't entered any days yet, since there is nothing to compare.
def _match_percent(viewer, user):
    try:
        if not any(parse_schedule(viewer.get("schedule"))) or not any(parse_schedule(user.get("schedule"))):
            return None
        return round(schedule_similarity(viewer.get("schedule"), user.get("schedule")))
    except ValueError:
        return None


# The user's schedule as one [arrival, departure] pair in hours per weekday,
# or None for days off, so the app can draw it without parsing database text.
# None when the stored schedule can't be read.
def _schedule_hours(user):
    try:
        return [None if day is None else list(day) for day in parse_schedule(user.get("schedule"))]
    except ValueError:
        return None


# Adds schedule_hours to a user being sent to the app, and rewrites their
# schedule as JSON text ("[[9.0,17.0],null,...]"), so the app can JSON.parse it
# even if it was saved in Postgres' own array format ("{{9,17},{NULL,NULL}}").
def _send_schedule(user):
    hours = _schedule_hours(user)
    user["schedule_hours"] = hours
    if hours is not None:
        user["schedule"] = json.dumps(hours, separators=(",", ":"))
    return user


# Turns a schedule sent by the app into the JSON text that gets saved:
# one [arrival, departure] pair in hours per weekday, or null for a day off.
# Accepts a list or JSON text. A day left blank ([null, null], [] or null),
# or with no time between arrival and departure, is a day off.
# Raises ValueError for anything else that can't be read.
def _clean_schedule(value):
    if value is None or (isinstance(value, str) and not value.strip()):
        return json.dumps([None] * DAYS_PER_WEEK)

    days = value
    if isinstance(value, str):
        days = json.loads(value) if value.strip().startswith("[") else parse_schedule(value)
    if not isinstance(days, list) or len(days) > 7:
        raise ValueError("schedule must be a list of at most 7 days")

    cleaned = []
    for day in days:
        if day is None or (isinstance(day, (list, tuple)) and all(part is None for part in day)):
            cleaned.append(None)
            continue
        if not isinstance(day, (list, tuple)) or len(day) != 2:
            raise ValueError("each day must be [arrival, departure] or null")
        start, end = to_hours(day[0]), to_hours(day[1])
        cleaned.append([start, end] if end > start else None)

    cleaned += [None] * (DAYS_PER_WEEK - len(cleaned))
    return json.dumps(cleaned, separators=(",", ":"))


# Copy of a user with their location snapped to about a mile. Distances are
# measured from this point too, so many searches from different places can't
# be combined to find where someone lives.
def _with_approximate_location(user):
    user = dict(user)
    location = user_location(user)
    if location is None:
        user.pop("latitude", None)
        user.pop("longitude", None)
    else:
        user["latitude"], user["longitude"] = approximate_location(location)
    return user


# Reads a query parameter that can be repeated or comma separated,
# e.g. ?gender=male&gender=female or ?gender=male,female
def _get_list(name):
    values = []
    for value in request.args.getlist(name):
        values += [part.strip() for part in value.split(",") if part.strip()]
    return values or None


# Reads a whole number query parameter, or None if it wasn't given
def _get_int(name):
    value = request.args.get(name, "").strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        raise ValueError(f"{name} must be a whole number, got {value!r}")


# Reads a decimal number query parameter, or None if it wasn't given
def _get_float(name):
    value = request.args.get(name, "").strip()
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        raise ValueError(f"{name} must be a number, got {value!r}")


# Reads a list of whole numbers, e.g. ?grad_year=2027,2028
def _get_int_list(name):
    values = _get_list(name)
    if values is None:
        return None
    try:
        return [int(value) for value in values]
    except ValueError:
        raise ValueError(f"{name} must be whole numbers, got {values!r}")


# Reads the location to measure distance from. Both lat and lon are needed.
def _get_origin():
    latitude = _get_float("lat")
    longitude = _get_float("lon")
    if latitude is None and longitude is None:
        return None
    if latitude is None or longitude is None:
        raise ValueError("lat and lon must be given together")
    return latitude, longitude


# Returns users matching the filters in the query string, in the requested order.
#
# Filters: gender, major, payment, grad_year, grad_year_min, grad_year_max,
#          role (driver or rider), name, max_distance (miles), exclude (user ids)
# Sorting: sort, e.g. sort=distance or sort=-grad_year,last_name
#          A leading "-" sorts that field in descending order.
# Location: lat and lon, needed for max_distance and sorting by distance
# strict_slashes=False answers /api/users and /api/users/ the same, with no
# redirect. Some phones drop the Authorization header when following a
# redirect, which would make a signed-in request look signed out.
@browse_bp.get("/", strict_slashes=False)  # this route would be .../api/users/
@login_required
def browse_users():
    try:
        filters = {
            "genders": _get_list("gender"),
            "majors": _get_list("major"),
            "payments": _get_list("payment"),
            "grad_years": _get_int_list("grad_year"),
            "grad_year_min": _get_int("grad_year_min"),
            "grad_year_max": _get_int("grad_year_max"),
            "role": request.args.get("role") or None,
            "name": request.args.get("name") or None,
            "max_distance": _get_float("max_distance"),
            "exclude_ids": _get_int_list("exclude"),
        }
        order = parse_sort(request.args.get("sort"))
        origin = _get_origin()
    # Bad input from the client gets a 400 with the reason
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    # A signed-in user doesn't see themselves, and distances default to
    # their own location when lat and lon aren't given
    viewer = current_user()
    if viewer is not None:
        filters["exclude_ids"] = (filters["exclude_ids"] or []) + [viewer["id"]]
        if origin is None:
            origin = user_location(viewer)

    # Outside the try, so a problem with the stored data is a server error (500),
    # not blamed on the request
    # Banned accounts are left out of the list
    banned = bans.banned_emails()
    users = [_with_approximate_location(row_to_user(row)) for row in db.get_all_users()]
    users = [user for user in users if not bans.in_banned(user["email"], banned)]

    try:
        results = search_users(users, filters, order, origin)
    # Filters that don't fit together, e.g. max_distance without lat and lon
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    for user in results:
        # Schedule match is only known when the viewer is signed in
        if viewer is not None:
            user["match"] = _match_percent(viewer, user)
        _send_schedule(user)
        for field in PRIVATE_FIELDS:
            user.pop(field, None)

    return jsonify(results)


# Returns the signed-in user's own profile, everything except the password.
# Needs the token from /api/auth/login in an Authorization: Bearer header.
@browse_bp.get("/me")
def my_profile():
    user = current_user()
    if user is None:
        return jsonify({"error": "Sign in to see your profile"}), 401
    user.pop("password", None)
    _send_schedule(user)
    return jsonify(user)

# Returns the signed-in user's own car
# Needs the token from /api/auth/login in an Authorization: Bearer header.
@browse_bp.get("/car")
def my_car():
    user = current_user()
    if user is None:
        return jsonify({"error": "Sign in to see your profile"}), 401

    car_id = user.get("car_id")
    if not car_id:
        return jsonify(None), 200

    return jsonify(_car(user)), 200

# The size of the VARCHAR(100) text columns in the users table, and of the
# description, which holds a longer bio (VARCHAR(500))
MAX_TEXT_LENGTH = 100
MAX_DESCRIPTION_LENGTH = 500


# A user's address as a tuple of (street, city, state, zip), for telling
# whether it changed. Blank values and the app's "-" placeholder count as empty.
def _address(user):
    parts = []
    for field in ("street", "city", "state", "zip"):
        value = user.get(field)
        value = "" if value is None else str(value).strip()
        parts.append("" if value == "-" else value)
    return tuple(parts)


# Latitude and longitude for an address, or (None, None) when there's no
# address or it can't be found
def _look_up(address):
    if not any(address):
        return None, None
    try:
        return address_to_lat_long(*address)
    except GeopyError:
        return None, None


# Updates the signed-in user's own profile, everything except the email and password.
# Needs the token from /api/auth/login in an Authorization: Bearer header.
@browse_bp.post("/update")
def update_my_profile():
    user = current_user()
    if user is None:
        return jsonify({"error": "Sign in to update your profile"}), 401

    data = request.get_json(silent=True) or {}

    # car_id isn't in this list on purpose. The app sends it back with every
    # save, but taking it from the request let anyone point their profile at
    # another user's car and then change that car. The server sets car_id
    # itself when a driver saves their car below.
    updatable_fields = [
        "first_name",
        "last_name",
        "description",
        "gender",
        "major",
        "grad_year",
        "preferred_payment",
        "phone",
        "street",
        "city",
        "state",
        "zip",
        "schedule",
    ]

    # Every text column in the users table holds at most 100 characters, and
    # anything longer made the save fail with a server error
    for field in updatable_fields:
        value = data.get(field)
        limit = MAX_DESCRIPTION_LENGTH if field == "description" else MAX_TEXT_LENGTH
        if isinstance(value, str) and len(value) > limit and field != "schedule":
            label = field.replace("_", " ").capitalize()
            return jsonify({"error": f"{label} can be at most {limit} characters"}), 400

    old_address = _address(user)

    for field in updatable_fields:
        if field in data:
            user[field] = data[field]

    # The schedule is saved as JSON text with null for days off. Saving the
    # app's list directly made Postgres store "{{9,17},{NULL,NULL}}", which the
    # app's JSON.parse can't read, and a plain null day made the save fail.
    if "schedule" in data:
        try:
            user["schedule"] = _clean_schedule(data["schedule"])
        except ValueError as error:
            return jsonify({"error": f"Couldn't read the schedule: {error}"}), 400

    # The app sends the whole profile on every save, address included, so the
    # address is only looked up again when it actually changed. Looking it up
    # on every save erased the saved location whenever the lookup failed (or
    # was rate limited), even if only the description was edited.
    new_address = _address(user)
    if new_address != old_address:
        user["latitude"], user["longitude"] = _look_up(new_address)

    raw_driver = data.get("driver")
    driver = raw_driver is True or str(raw_driver).lower() == "true"

    if driver:
        make = data.get("car_make")
        model = data.get("car_model")
        year = data.get("car_year")
        color = data.get("car_color")

        existing_car_id = user.get("car_id")

        if existing_car_id and existing_car_id > 0:
            db.update_car(Car(existing_car_id, make, model, year, color))
        else:
            new_car_id = Car(None, make, model, year, color)
            user["car_id"] = new_car_id.id
    
    db.update_user(user)

    user.pop("password", None)
    _send_schedule(user)
    return jsonify(user)


@browse_bp.post("/me/picture")
def update_my_picture():
    user = current_user()
    if user is None:
        return jsonify({"error": "Sign in to update your picture"}), 401

    data = request.get_json(silent=True) or {}
    try:
        image = base64.b64decode(data.get("image"), validate=True)
    except (AttributeError, TypeError, ValueError):
        return jsonify({"error": "Picture could not be read"}), 400

    if not image.startswith(b"\xff\xd8\xff"):
        return jsonify({"error": "Picture must be a JPEG"}), 400
    if len(image) > MAX_PICTURE_BYTES:
        return jsonify({"error": "Picture is too large"}), 400

    db.save_profile_picture(user["id"], image)
    return jsonify({"status": "picture_saved"}), 200


@browse_bp.get("/<int:user_id>/picture")
@login_required
def user_picture(user_id):
    image = db.get_profile_picture(user_id)
    if image is None:
        return jsonify({"error": "No profile picture"}), 404
    return Response(image, mimetype="image/jpeg")


# The car a user drives as a dict, or None if they don't have one
def _car(user):
    if user.get("car_id") is None:
        return None
    row = db.get_car_by_id(user["car_id"])
    if row is None:
        return None
    car_id, make, model, color, year, capacity = row
    return {"make": make, "model": model, "color": color, "year": year, "capacity": capacity}


# Returns one user's public profile, for the screen that opens when a user
# card is tapped. It hides the same private fields as the browse list and
# rounds the location the same way. Signed in, it also has the distance from
# the viewer and how well their schedules match. Contact info is only given
# out by POST /api/contacts/<id>, which records that it was asked for.
@browse_bp.get("/<int:user_id>")
@login_required
def user_profile(user_id):
    row = db.get_user_by_id(user_id)
    # A banned account looks the same as a missing one
    if row is None or bans.is_banned(row_to_user(row)["email"]):
        return jsonify({"error": "User not found"}), 404

    user = _with_approximate_location(row_to_user(row))
    viewer = current_user()
    if viewer is not None:
        origin = user_location(viewer)
        if origin is not None:
            distance = user_distance(user, origin)
            user["distance"] = None if distance is None else round(distance, 2)
        user["match"] = _match_percent(viewer, user)
    _send_schedule(user)
    user["car"] = _car(user)

    for field in PRIVATE_FIELDS:
        user.pop(field, None)
    return jsonify(user)
    
@browse_bp.post("miles-away")
def miles_away():
    data = request.get_json(silent=True) or {}
    lat1 = data.get("lat1")
    lon1 = data.get("lon1")
    lat2 = data.get("lat2")
    lon2 = data.get("lon2")

    # Reject missing or (0, 0) default coordinates
    if not all([lat1, lon1, lat2, lon2]):
        return jsonify({"miles": None, "error": "Missing valid coordinates"}), 400

    distance = miles_away_service(lat1, lon1, lat2, lon2)
    return jsonify({"miles": round(distance, 1)})