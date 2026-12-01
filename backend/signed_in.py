from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

import db
from user_search import row_to_user

# Finds out who is making a request from the token /api/auth/login gave them.
# The app sends it as "Authorization: Bearer <token>". The token holds the
# user's email, so the user is looked up by that.


# The signed-in user as a dict (same keys as row_to_user), or None when the
# request has no valid token. A missing, expired or forged token, or a token
# for an account that no longer exists, all count as not signed in.
def current_user():
    try:
        verify_jwt_in_request(optional=True)
        email = get_jwt_identity()
    except Exception:
        return None
    if not isinstance(email, str):
        return None
    row = db.get_user_by_email(email)
    return None if row is None else row_to_user(row)
