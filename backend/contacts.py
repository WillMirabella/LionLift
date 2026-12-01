from datetime import datetime, timezone

import db

# Contact records: when someone presses Contact on another user's profile,
# a row goes in the contacts table (sender, receiver, method, datetime) and
# they get that user's email and phone. One row is kept per pair and
# direction, so pressing Contact again doesn't add duplicates.

# Method saved for a contact made with the Contact button
REVEAL = "reveal"


# Runs one query and returns its rows (an empty list for an INSERT without RETURNING)
def _run(query, params=()):
    conn = db.get_connection()
    try:
        curr = conn.cursor()
        curr.execute(query, params)
        rows = curr.fetchall() if curr.description else []
        conn.commit()
        return rows
    finally:
        conn.close()


# When sender first contacted receiver, as ISO text, or None if never
def contacted_at(sender_id, receiver_id):
    rows = _run(
        "SELECT datetime FROM contacts WHERE sender = %s AND receiver = %s ORDER BY id LIMIT 1;",
        (sender_id, receiver_id),
    )
    return rows[0][0] if rows else None


# Records that sender contacted receiver, unless they already had.
# Returns (when it was first recorded, whether this call recorded it).
def record_contact(sender_id, receiver_id, method=REVEAL):
    earlier = contacted_at(sender_id, receiver_id)
    if earlier is not None:
        return earlier, False

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    _run(
        "INSERT INTO contacts (sender, receiver, method, datetime) VALUES (%s, %s, %s, %s);",
        (sender_id, receiver_id, method, now),
    )
    return now, True


# The people this user has contacted ("sent") or been contacted by
# ("received"), newest first: (user id, first contacted at) pairs
def contacts_for(user_id):
    sent = _run(
        """
        SELECT receiver, MIN(datetime) FROM contacts WHERE sender = %s
        GROUP BY receiver ORDER BY MIN(datetime) DESC, receiver;
        """,
        (user_id,),
    )
    received = _run(
        """
        SELECT sender, MIN(datetime) FROM contacts WHERE receiver = %s
        GROUP BY sender ORDER BY MIN(datetime) DESC, sender;
        """,
        (user_id,),
    )
    return {"sent": sent, "received": received}
