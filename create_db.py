from app import app
from finance import db

with app.app_context():
    db.create_all()

print("Database created successfully.")
