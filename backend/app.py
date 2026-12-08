import os
import secrets
from datetime import timedelta
from pathlib import Path
from flask import Flask, jsonify
from flask_bcrypt import Bcrypt
from flask_jwt_extended import JWTManager
from routes.example import example_bp
from routes.auth import auth_bp
from routes.browse import browse_bp
from routes.admin import admin_bp
from routes.contacts import contacts_bp
import db
from models.user import User

app = Flask(__name__)


# The key that signs login tokens. Anyone who has it can make a token for any
# account, so it is never written in the code. A server sets JWT_SECRET_KEY
# (in backend/.env or the environment). Without one, a random key is made once
# and kept in backend/instance/jwt_secret, which Git ignores, so logins still
# survive a restart on a development machine.
def jwt_secret():
    key = os.environ.get("JWT_SECRET_KEY", "").strip()
    if len(key) >= 32:
        return key
    path = Path(app.instance_path) / "jwt_secret"
    try:
        saved = path.read_text().strip()
    except OSError:
        saved = ""
    if len(saved) >= 32:
        return saved
    key = secrets.token_hex(32)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(key)
    return key


app.config["JWT_SECRET_KEY"] = jwt_secret()
# Sign-in tokens last a week, so users aren't signed out every 15 minutes (the default)
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(days=7)
# Largest request the server reads. The biggest real one is a profile picture:
# 1 MB of JPEG is about 1.4 MB once base64 encoded. Without a limit, one huge
# request could use up the server's memory.
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024
Bcrypt().init_app(app)
JWTManager().init_app(app)

app.register_blueprint(example_bp)
app.register_blueprint(auth_bp)
app.register_blueprint(browse_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(contacts_bp)

# Flask's own answer to an oversized request is an HTML page; the app reads JSON
@app.errorhandler(413)
def request_too_large(error):
    return jsonify({"error": "That request is too large"}), 413


@app.route("/")
def hello_world():
    return "<p>Hello, World!</p>"

if __name__ == '__main__':
    db.create_relations()
    app.run(host="0.0.0.0",debug=True,port=8000)
