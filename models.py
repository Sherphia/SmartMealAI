from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()

# ---------------- USER MODEL ----------------
class User(UserMixin, db.Model):
    __bind_key__ = 'users'   # tells Flask to use users.db
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True)
    password = db.Column(db.String(150))
    age = db.Column(db.Integer)
    weight = db.Column(db.Float)
    height = db.Column(db.Float)

# ---------------- NUTRIENT MODEL ----------------
class Nutrient(db.Model):
    __bind_key__ = 'nutrients'   # tells Flask to use smartmeal.db
    id = db.Column(db.Integer, primary_key=True)

    food_name = db.Column(db.String(100), unique=True, nullable=False)

    serving_size_g = db.Column(db.Integer, nullable=False)   # NEW COLUMN

    calories = db.Column(db.String(50))
    protein = db.Column(db.String(50))
    carbohydrates = db.Column(db.String(50))
    fat = db.Column(db.String(50))
    fiber = db.Column(db.String(50))
    notes = db.Column(db.String(500))

