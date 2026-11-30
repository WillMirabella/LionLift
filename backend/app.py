from datetime import timedelta
from flask import Flask
from flask_bcrypt import Bcrypt
from flask_jwt_extended import JWTManager
from routes.example import example_bp
from routes.auth import auth_bp
from routes.users import users_bp
from routes.browse import browse_bp
from routes.admin import admin_bp
from routes.contacts import contacts_bp
import db
from models.user import User

app = Flask(__name__)

app.config["JWT_SECRET_KEY"] = "secret-string-change-this-later"  # Change this to an environmental var soon
# Sign-in tokens last a week, so users aren't signed out every 15 minutes (the default)
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(days=7)
Bcrypt().init_app(app)
JWTManager().init_app(app)

app.register_blueprint(example_bp)
app.register_blueprint(auth_bp)
app.register_blueprint(users_bp)
app.register_blueprint(browse_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(contacts_bp)

@app.route("/")
def hello_world():
    return "<p>Hello, World!</p>"

if __name__ == '__main__':
    db.create_relations()
    app.run(host="0.0.0.0",debug=True,port=8000)
