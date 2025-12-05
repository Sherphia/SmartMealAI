from app import db, Nutrient, app
import json
import os

# Load the nutrients.json file
with open("nutrients.json", "r") as f:
    nutrient_data = json.load(f)

with app.app_context():

    # Clear old data (if any)
    Nutrient.query.delete()
    db.session.commit()

    # Insert new nutrient records
    for food_name, values in nutrient_data.items():
        nutrient = Nutrient(
            food_name = food_name,
            serving_size_g = values["serving_size_g"],
            calories = values["calories"],
            protein = values["protein"],
            carbohydrates = values["carbohydrates"],
            fat = values["fat"],
            fiber = values["fiber"],
            notes = values["notes"]
        )

        db.session.add(nutrient)

    db.session.commit()
    print("All nutrients inserted successfully!")
