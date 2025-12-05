import base64
import shutil
from tkinter import Image
from flask import Flask, jsonify, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from PIL import Image
import io
import time
from ultralytics import YOLO
from werkzeug.security import generate_password_hash, check_password_hash
import os
from werkzeug.utils import secure_filename
from google import genai
from google.genai import types
from models import db, User, Nutrient

app = Flask(__name__)


app.config['SECRET_KEY'] = "smartmeal_secret"
app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:///users.db"
app.config['SQLALCHEMY_BINDS'] = {
    'users': 'sqlite:///users.db',
    'nutrients': 'sqlite:///smartmeal.db'
}
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ---------------- ROUTES ----------------

@app.route("/")
def home():
    return render_template("welcome.html")  # Welcome page

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        hashed = generate_password_hash(password)
        new_user = User(name=name, email=email, password=hashed)
        db.session.add(new_user)
        db.session.commit()

        return redirect(url_for("profile"))  # Go to profile page after registration
    return render_template("register.html")

@app.route("/profile", methods=["GET","POST"])
@login_required  # ensure only logged-in users can access
def profile():
    if request.method == "POST":
        user = current_user
        user.age = request.form["age"]
        user.weight = request.form["weight"]
        user.height = request.form["height"]
        db.session.commit()
        return redirect(url_for("dashboard"))  # go to dashboard after edit
    return render_template("profile.html", user=current_user)


@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for("dashboard"))  # Go to dashboard after login
        return "Invalid credentials"
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("home"))

@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")

UPLOAD_FOLDER = "static/uploads"

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {"png","jpg","jpeg","bmp"}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".",1)[1].lower() in ALLOWED_EXTENSIONS

# -------------------- Upload Image --------------------
@app.route("/process_image", methods=["POST"])
@login_required
def process_image():
    if "food_image" not in request.files:
        return jsonify({"error":"No file uploaded"}),400
    file = request.files["food_image"]
    if file.filename == "":
        return jsonify({"error":"Empty filename"}),400
    if allowed_file(file.filename):
        filename = secure_filename(file.filename)
        save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        file.save(save_path)
        return jsonify({"filename":filename})
    return jsonify({"error":"Invalid file type"}),400

# -------------------- Camera Image --------------------
@app.route("/process_image_camera", methods=["POST"])
@login_required
def process_image_camera():
    data = request.get_json()
    img_data = data["image"]  # base64 string
    img_str = img_data.split(",")[1]  # remove header
    img_bytes = base64.b64decode(img_str)

    # Open image using PIL
    img = Image.open(io.BytesIO(img_bytes))

    # Save to static/uploads
    filename = secure_filename(f"camera_{int(time.time())}.png")
    filepath = os.path.join("static/uploads", filename)
    img.save(filepath)

    return jsonify({"filename": filename})

@app.route("/recommendations", methods=["GET", "POST"])
@login_required
def recommendations():
    return render_template("recommendations_chat.html", user=current_user)
    
# Load YOLO model (do this once)
yolo_model = YOLO("models/south_indian_yolov11s.pt")

@app.route("/detect_food", methods=["POST"])
@login_required
def detect_food_page():
    filename = request.form.get("filename")
    if not filename:
        return "No image provided!", 400

    input_path = os.path.join("static/uploads", filename)

    # YOLO detection
    results = yolo_model.predict(
        source=input_path,
        save=True,
        save_dir="runs/detect",  # YOLO default output folder
        imgsz=640,
        conf=0.1
    )

    # YOLO saves output in subfolder like 'runs/detect/predict/image.jpg'
    yolo_output_path = results[0].path

    # Ensure static/detected exists
    detected_folder = "static/detected"
    if not os.path.exists(detected_folder):
        os.makedirs(detected_folder)

    # Copy the YOLO output to static/detected
    dest_path = os.path.join(detected_folder, os.path.basename(yolo_output_path))
    shutil.copy(yolo_output_path, dest_path)

    # URL for template
    detected_image_url = url_for("static", filename="detected/" + os.path.basename(dest_path))

    # Take only the first detected class
    detected_text = "No food detected"
    if len(results[0].boxes.cls) > 0:
        detected_text = yolo_model.names[int(results[0].boxes.cls[0])]

    return render_template("detect.html", filename=detected_image_url, detected_text=detected_text)

client = genai.Client(api_key="api_key")

@app.route("/freshness", methods=["POST"])
@login_required
def freshness():
    # Get the filename of the uploaded/captured image from POST request
    filename = request.form.get("filename")  # sent from dashboard JS
    if not filename:
        return "No image provided!", 400

    # Full path to static/uploads
    img_path = os.path.join("static", "uploads", filename)

    # Read image bytes
    with open(img_path, "rb") as f:
        img_bytes = f.read()

    # Gemini prompt
    prompt = ("Here is a photograph. Check whether its a food or not.If its a food,Based solely on visual appearance — color, texture, signs of spoilage like discoloration, mold, bruises — "
              "tell me whether the food appears FRESH or SPOILED. Respond with only 'FRESH' or 'PARTIALLY SPOILED' or 'SPOILED' and a short explanation.Additionally, add 1 line to say whether you can eat it or not.If its not a Food,say what is that image and then say 'Its not a food,Please upload a food image.'")

    # Call Gemini API
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[
            types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"),
            prompt
        ],
        config=types.GenerateContentConfig(response_mime_type="text/plain")
    )

    result_text = response.text.strip()

    # Render freshness page
    return render_template("freshness.html", filename=filename, freshness=result_text)

@app.route("/nutrients", methods=["POST"])
@login_required
def nutrients_page():
    filename = request.form.get("filename")
    if not filename:
        return "No image provided!", 400

    # YOLO INPUT
    input_path = os.path.join("static/uploads", filename)

    results = yolo_model.predict(
        source=input_path,
        save=True,
        save_dir="runs/nutri_detect",
        imgsz=640,
        conf=0.1
    )

    # Get detected food name
    if len(results[0].boxes.cls) > 0:
        detected_food = yolo_model.names[int(results[0].boxes.cls[0])]
    else:
        detected_food = None

    # If YOLO detects nothing, return safety message
    if not detected_food:
        return render_template(
            "nutrients.html",
            filename=filename,
            detected_food="No food detected",
            nutrient_data=None
        )

    # 🎯 Fetch nutrient from DB
    nutrient_data = Nutrient.query.filter_by(food_name=detected_food).first()

    # If nutrient not found in DB
    if not nutrient_data:
        return render_template(
            "nutrients.html",
            filename=filename,
            detected_food=detected_food,
            nutrient_data=None
        )

    # Prepare image output
    yolo_output_path = results[0].path
    detected_folder = "static/detected_nutrients"
    os.makedirs(detected_folder, exist_ok=True)

    dest_path = os.path.join(detected_folder, os.path.basename(yolo_output_path))
    shutil.copy(yolo_output_path, dest_path)

    detected_image_url = url_for("static", filename="detected_nutrients/" + os.path.basename(dest_path))

    return render_template(
        "nutrients.html",
        filename=detected_image_url,
        detected_food=detected_food,
        nutrient_data=nutrient_data
    )

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
