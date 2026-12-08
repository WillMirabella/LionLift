from functools import wraps

from flask import jsonify
from flask_jwt_extended import get_jwt, get_jwt_identity, verify_jwt_in_request

import db
from user_search import row_to_user

# Finds out who is making a request from the token /api/auth/login gave them.
# The app sends it as "Authorization: Bearer <token>". The token holds the
# user's email, so the user is looked up by that.


# The signed-in user as a dict (same keys as row_to_user), or None when the
# request has no valid token. A missing, expired or forged token, or a token
# for an account that no longer exists, all count as not signed in.
def current_user():
    email = token_email()
    if email is None:
        return None
    row = db.get_user_by_email(email)
    return None if row is None else row_to_user(row)


# The email in the request's token, or None without a valid login token.
# The short-lived tokens for finishing sign-up and resetting a password carry a
# "purpose" and only work on those two routes; here they count as no login.
def token_email():
    try:
        verify_jwt_in_request(optional=True)
        email = get_jwt_identity()
        purpose = get_jwt().get("purpose")
    except Exception:
        return None
    if purpose is not None:
        return None
    return email if isinstance(email, str) else None


# Turns a route away with a 401 unless the request has a valid token from
# /api/auth/login or /api/auth/set-password. A missing, expired or forged
# token all get the same answer, so the app can send the user to sign in.
def login_required(route):
    @wraps(route)
    def checked(*args, **kwargs):
        if token_email() is None:
            return jsonify({"error": "Sign in to continue"}), 401
        return route(*args, **kwargs)
    return checked
