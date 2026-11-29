from flask import Blueprint, jsonify, request

import bans
import contacts
import db
from signed_in import current_user
from user_search import row_to_user

# Blueprint for revealing contact info. Browse and profiles never include a
# user's email or phone; these routes are the only place they're given out,
# and each time it's recorded in the contacts table. Both need the login token.
contacts_bp = Blueprint("contacts", __name__, url_prefix="/api/contacts")


# What the app shows for someone once their contact info is revealed
def _contact_card(user, contacted_at):
    return {
        "id": user["id"],
        "first_name": user["first_name"],
        "last_name": user["last_name"],
        "email": user["email"],
        "phone": user["phone"],
        "contacted_at": contacted_at,
    }


# True if the user's email is on the ban list
def _banned(user):
    return bans.is_banned(user["email"])


# POST /api/contacts/<id>
# Reveals that user's email and phone to the signed-in user and records it.
# Body (optional): {"method": "..."}, how they plan to reach out; defaults to "reveal".
# Pressing Contact again returns the same info without a second record.
@contacts_bp.post("/<int:user_id>")
def contact_user(user_id):
    me = current_user()
    if me is None:
        return jsonify({"error": "Sign in to contact other users"}), 401
    if _banned(me):
        return jsonify({"error": "This account can't contact other users"}), 403
    if user_id == me["id"]:
        return jsonify({"error": "You can't contact yourself"}), 400

    row = db.get_user_by_id(user_id)
    # A banned user looks the same as a missing one, so bans aren't revealed
    if row is None or _banned(row_to_user(row)):
        return jsonify({"error": "User not found"}), 404
    other = row_to_user(row)

    body = request.get_json(silent=True)
    method = body.get("method") if isinstance(body, dict) else None
    if method is not None and (not isinstance(method, str) or not method.strip() or len(method) > 100):
        return jsonify({"error": "method must be short text"}), 400

    when, first_time = contacts.record_contact(me["id"], other["id"], (method or contacts.REVEAL).strip())
    card = _contact_card(other, when)
    card["first_time"] = first_time
    return jsonify(card), 201 if first_time else 200


# GET /api/contacts/
# Everyone the signed-in user has contacted ("sent") and everyone who has
# contacted them ("received"), with email and phone. Someone who contacted
# you has asked to connect, so their info is shared back with you.
@contacts_bp.get("/")
def my_contacts():
    me = current_user()
    if me is None:
        return jsonify({"error": "Sign in to see your contacts"}), 401

    result = {}
    for direction, pairs in contacts.contacts_for(me["id"]).items():
        cards = []
        for other_id, when in pairs:
            row = db.get_user_by_id(other_id)
            # Skips accounts that were deleted or banned since
            if row is None or _banned(row_to_user(row)):
                continue
            cards.append(_contact_card(row_to_user(row), when))
        result[direction] = cards
    return jsonify(result)
