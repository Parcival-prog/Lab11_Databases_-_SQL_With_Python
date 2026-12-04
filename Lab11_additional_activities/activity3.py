import os
import sqlite3
from flask import Flask, flash, redirect, render_template_string, request, url_for
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "dev-secret-key-change-in-production"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
DB_PATH = os.path.join(BASE_DIR, "profiles.db")

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png"}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            display_name TEXT NOT NULL,
            image_filename TEXT
        )
        """)
        existing = conn.execute("SELECT COUNT(*) AS cnt FROM users").fetchone()["cnt"]
        if existing == 0:
            conn.execute(
                "INSERT INTO users (display_name, image_filename) VALUES (?, ?)",
                ("Kaizer Nathan R. Canales", None),
            )
        conn.commit()

def allowed_file(filename, mimetype):
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS and mimetype in ALLOWED_MIME_TYPES

def get_current_user():
    # Simulated logged-in user ID (replace with Flask-Login's current_user.id in full auth apps)
    current_user_id = 1
    with get_db() as conn:
        return conn.execute("SELECT * FROM users WHERE id = ?", (current_user_id,)).fetchone()

DASHBOARD_TEMPLATE = """
<!doctype html>
<html>
<head><title>Profile Dashboard</title></head>
<body>
  {% with messages = get_flashed_messages() %}
    {% if messages %}
      <ul>
        {% for msg in messages %}
          <li><strong>{{ msg }}</strong></li>
        {% endfor %}
      </ul>
    {% endif %}
  {% endwith %}

  <h1>Dashboard</h1>
  <p>Display Name: <strong>{{ user.display_name }}</strong></p>

  {% if user.image_filename %}
    <img src="{{ url_for('static', filename='uploads/' + user.image_filename) }}"
         alt="Profile Picture" width="160">
  {% else %}
    <p><em>No profile picture uploaded yet.</em></p>
  {% endif %}

  <h2>Update Profile</h2>
  <form method="POST" action="{{ url_for('update_profile') }}" enctype="multipart/form-data">
    <label>Display Name:</label><br>
    <input type="text" name="display_name" value="{{ user.display_name }}" required><br><br>

    <label>Profile Picture (.jpg, .jpeg, .png):</label><br>
    <input type="file" name="profile_pic" accept=".jpg,.jpeg,.png,image/jpeg,image/png"><br><br>

    <button type="submit">Save Profile</button>
  </form>
</body>
</html>
"""

@app.route("/", methods=["GET"])
def dashboard():
    user = get_current_user()
    return render_template_string(DASHBOARD_TEMPLATE, user=user)


@app.route("/profile/update", methods=["POST"])
def update_profile():
    user = get_current_user()
    display_name = request.form.get("display_name", "").strip()
    file = request.files.get("profile_pic")

    if not display_name:
        flash("Display name cannot be empty.")
        return redirect(url_for("dashboard"))

    new_filename = user["image_filename"]

    if file and file.filename:
        if not allowed_file(file.filename, file.mimetype):
            flash("Invalid file. Only .jpg, .jpeg, and .png images are allowed.")
            return redirect(url_for("dashboard"))

        safe_name = secure_filename(file.filename)
        stored_name = f"user_{user['id']}_{safe_name}"
        save_path = os.path.join(UPLOAD_FOLDER, stored_name)
        file.save(save_path)
        new_filename = stored_name

    with get_db() as conn:
        conn.execute(
            "UPDATE users SET display_name = ?, image_filename = ? WHERE id = ?",
            (display_name, new_filename, user["id"]),
        )
        conn.commit()

    flash("Profile updated successfully!")
    return redirect(url_for("dashboard"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)