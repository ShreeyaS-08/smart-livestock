"""
SmartHerd - Livestock Management Website
IoT-Based Smart Livestock Tracking and Management System (mini project)

This file contains the whole backend:
  1. Setup            (Flask app, database path, upload folder)
  2. Database helpers (open the database, create the table)
  3. Validation       (check what the farmer typed in the forms)
  4. Pages / routes   (dashboard, add, profile, edit, delete)

Run it with:  python app.py
"""

import math
import os
import re
import sqlite3
import uuid
from datetime import datetime, timezone

from flask import (Flask, render_template, request, redirect, url_for,
                   flash, abort, jsonify)

# ---------------------------------------------------------------
# 1. SETUP
# ---------------------------------------------------------------
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "livestock.db")          # the SQLite file
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")  # animal photos
ALLOWED_PHOTO_TYPES = {"png", "jpg", "jpeg", "webp"}

# Lists used by the forms and the filters
SPECIES_LIST = ["Cow", "Buffalo", "Goat", "Sheep", "Horse", "Pig", "Other"]
GENDER_LIST = ["Male", "Female"]

app = Flask(__name__)

# The secret key is only used to sign the "success message" cookie.
# It is NOT stored in the code. Set your own with the SECRET_KEY
# environment variable, otherwise a random one is made at start-up.
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or os.urandom(24).hex()
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # photos up to 5 MB


# ---------------------------------------------------------------
# 2. DATABASE HELPERS
# ---------------------------------------------------------------
def get_db():
    """Open a connection to the SQLite database."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row            # lets us use row["name"]
    conn.execute("PRAGMA foreign_keys = ON")  # needed later for related tables
    return conn


def query_db(sql, args=(), one=False):
    """Run a SELECT query and return the rows (or just one row)."""
    conn = get_db()
    rows = conn.execute(sql, args).fetchall()
    conn.close()
    if one:
        return rows[0] if rows else None
    return rows


def execute_db(sql, args=()):
    """Run an INSERT / UPDATE / DELETE query and save the change."""
    conn = get_db()
    cursor = conn.execute(sql, args)
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id


def init_db():
    """Create the animals table the first time the website runs."""
    conn = get_db()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS animals (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,  -- used inside the website links
            animal_id   TEXT NOT NULL UNIQUE COLLATE NOCASE, -- the farmer's own ID (no duplicates)
            name        TEXT NOT NULL,
            age_years   INTEGER NOT NULL DEFAULT 0,
            age_months  INTEGER NOT NULL DEFAULT 0,
            breed       TEXT NOT NULL,
            gender      TEXT NOT NULL,
            species     TEXT NOT NULL,
            diseases    TEXT,
            photo       TEXT,
            created_at  TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    # GPS: the LATEST known location of each animal (one row per animal).
    # animal_pk points to animals.id, so a location can never belong to the
    # wrong animal, even if the farmer later edits the Animal ID.
    # ON DELETE CASCADE removes the location automatically with the animal.
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS animal_locations (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            animal_pk   INTEGER NOT NULL UNIQUE
                        REFERENCES animals(id) ON DELETE CASCADE,
            latitude    REAL NOT NULL,
            longitude   REAL NOT NULL,
            satellites  INTEGER NOT NULL DEFAULT 0,
            updated_at  TEXT NOT NULL      -- UTC time, e.g. 2026-12-02T10:15:30Z
        )
        """
    )
    # FUTURE: new tables go here, for example
    #   location_history (to draw the path an animal walked)
    #   vaccinations (id, animal_pk REFERENCES animals(id), vaccine, date_given, next_due)
    #   herds / farmers (for login and multiple herds)
    conn.commit()
    conn.close()


def get_animal_or_404(pk):
    """Find one animal by its internal id, or show a 'not found' page."""
    animal = query_db("SELECT * FROM animals WHERE id = ?", (pk,), one=True)
    if animal is None:
        abort(404)
    return animal


# ---------------------------------------------------------------
# 3. PHOTOS AND VALIDATION
# ---------------------------------------------------------------
def photo_extension(file):
    """Return the file type of an uploaded photo, e.g. 'jpg'."""
    if "." not in file.filename:
        return ""
    return file.filename.rsplit(".", 1)[1].lower()


def save_photo(file):
    """Save an uploaded photo with a random name. Returns the new file name."""
    if file is None or file.filename == "":
        return None
    new_name = uuid.uuid4().hex + "." + photo_extension(file)
    file.save(os.path.join(UPLOAD_FOLDER, new_name))
    return new_name


def delete_photo(file_name):
    """Remove a photo file from the uploads folder (if it exists)."""
    if file_name:
        path = os.path.join(UPLOAD_FOLDER, file_name)
        if os.path.exists(path):
            os.remove(path)


def read_form(form):
    """Collect the text the farmer typed (spaces trimmed)."""
    return {
        "animal_id": form.get("animal_id", "").strip(),
        "name": form.get("name", "").strip(),
        "age_years": form.get("age_years", "").strip(),
        "age_months": form.get("age_months", "").strip(),
        "breed": form.get("breed", "").strip(),
        "gender": form.get("gender", "").strip(),
        "species": form.get("species", "").strip(),
        "diseases": form.get("diseases", "").strip(),
    }


def validate(values, photo_file, current_pk=None):
    """
    Check the form values. Returns a dictionary of error messages.
    An empty dictionary means everything is fine.
    current_pk is given when editing, so an animal can keep its own ID.
    """
    errors = {}

    # Animal ID: required, simple characters only, and must be unique
    if values["animal_id"] == "":
        errors["animal_id"] = "Please enter an Animal ID."
    elif not re.fullmatch(r"[A-Za-z0-9_-]{1,20}", values["animal_id"]):
        errors["animal_id"] = "Use only letters, numbers, - and _ (up to 20 characters)."
    else:
        same = query_db("SELECT id FROM animals WHERE animal_id = ?",
                        (values["animal_id"],), one=True)
        if same is not None and same["id"] != current_pk:
            errors["animal_id"] = "This Animal ID is already used by another animal."

    # Required text fields
    if values["name"] == "":
        errors["name"] = "Please enter the animal's name."
    elif len(values["name"]) > 50:
        errors["name"] = "Name is too long (maximum 50 characters)."

    if values["breed"] == "":
        errors["breed"] = "Please enter the breed."
    elif len(values["breed"]) > 50:
        errors["breed"] = "Breed is too long (maximum 50 characters)."

    if values["species"] not in SPECIES_LIST:
        errors["species"] = "Please choose a species."

    if values["gender"] not in GENDER_LIST:
        errors["gender"] = "Please choose Male or Female."

    # Age: years is required, months is optional (blank means 0)
    if values["age_years"] == "":
        errors["age"] = "Please enter the age in years (enter 0 for a young animal)."
    elif not values["age_years"].lstrip("-").isdigit():
        errors["age"] = "Age must be a whole number."
    elif int(values["age_years"]) < 0:
        errors["age"] = "Age cannot be negative."
    elif int(values["age_years"]) > 40:
        errors["age"] = "Please check the age. Years must be 40 or less."
    elif values["age_months"] != "":
        if not values["age_months"].lstrip("-").isdigit():
            errors["age"] = "Months must be a whole number."
        elif int(values["age_months"]) < 0:
            errors["age"] = "Months cannot be negative."
        elif int(values["age_months"]) > 11:
            errors["age"] = "Months must be between 0 and 11."

    if len(values["diseases"]) > 500:
        errors["diseases"] = "Disease notes are too long (maximum 500 characters)."

    # Photo is optional, but if one is chosen it must be a picture
    if photo_file is not None and photo_file.filename != "":
        if photo_extension(photo_file) not in ALLOWED_PHOTO_TYPES:
            errors["photo"] = "Photo must be a PNG, JPG or WEBP picture."

    return errors


# A small helper so templates can show age as "2 years 6 months"
@app.template_filter("age_text")
def age_text(animal):
    years = animal["age_years"]
    months = animal["age_months"]
    parts = []
    if years:
        parts.append(f"{years} year" + ("s" if years != 1 else ""))
    if months:
        parts.append(f"{months} month" + ("s" if months != 1 else ""))
    return " ".join(parts) if parts else "Under 1 month"


# ---------------------------------------------------------------
# 4. PAGES (ROUTES)
# ---------------------------------------------------------------
@app.route("/")
def dashboard():
    """Home page: statistics, search, filters and the list of animals."""
    search = request.args.get("search", "").strip()
    species = request.args.get("species", "").strip()
    breed = request.args.get("breed", "").strip()
    gender = request.args.get("gender", "").strip()

    # Build the SQL step by step. The ? marks keep the query safe.
    sql = "SELECT * FROM animals WHERE 1 = 1"
    args = []
    if search:
        sql += " AND (name LIKE ? OR animal_id LIKE ?)"
        args += ["%" + search + "%", "%" + search + "%"]
    if species:
        sql += " AND species = ?"
        args.append(species)
    if breed:
        sql += " AND breed = ? COLLATE NOCASE"
        args.append(breed)
    if gender:
        sql += " AND gender = ?"
        args.append(gender)
    sql += " ORDER BY name COLLATE NOCASE"
    animals = query_db(sql, args)

    # Statistics always count ALL animals, not only the filtered ones
    stats = query_db(
        """SELECT COUNT(*) AS total,
                  COALESCE(SUM(gender = 'Female'), 0) AS females,
                  COALESCE(SUM(gender = 'Male'), 0) AS males,
                  COALESCE(SUM(diseases IS NOT NULL AND diseases != ''), 0) AS with_disease
           FROM animals""", one=True)

    # Breed list for the filter drop-down (only breeds that exist)
    breeds = query_db("SELECT MIN(breed) AS breed FROM animals "
                      "GROUP BY LOWER(breed) ORDER BY LOWER(breed)")

    filters_active = bool(search or species or breed or gender)
    return render_template("dashboard.html", animals=animals, stats=stats,
                           breeds=breeds, species_list=SPECIES_LIST,
                           gender_list=GENDER_LIST, search=search,
                           species=species, breed=breed, gender=gender,
                           filters_active=filters_active)


@app.route("/animals/add", methods=["GET", "POST"])
def add_animal():
    """Show the Add Animal form and save a new animal."""
    values = {"animal_id": "", "name": "", "age_years": "", "age_months": "",
              "breed": "", "gender": "", "species": "", "diseases": ""}
    errors = {}

    if request.method == "POST":
        values = read_form(request.form)
        photo_file = request.files.get("photo")
        errors = validate(values, photo_file)

        if not errors:
            photo = save_photo(photo_file)
            try:
                new_pk = execute_db(
                    """INSERT INTO animals (animal_id, name, age_years, age_months,
                                            breed, gender, species, diseases, photo)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (values["animal_id"], values["name"],
                     int(values["age_years"]), int(values["age_months"] or 0),
                     values["breed"], values["gender"], values["species"],
                     values["diseases"], photo))
            except sqlite3.IntegrityError:
                # Safety net: the database also refuses duplicate IDs
                delete_photo(photo)
                errors["animal_id"] = "This Animal ID is already used by another animal."
            else:
                flash(f"{values['name']} was added successfully.", "success")
                return redirect(url_for("animal_profile", pk=new_pk))

    return render_template("animal_form.html", mode="add", values=values,
                           errors=errors, animal=None,
                           species_list=SPECIES_LIST, gender_list=GENDER_LIST)


@app.route("/animals/<int:pk>")
def animal_profile(pk):
    """Profile page of one animal."""
    animal = get_animal_or_404(pk)
    return render_template("profile.html", animal=animal)


@app.route("/animals/<int:pk>/edit", methods=["GET", "POST"])
def edit_animal(pk):
    """Show the Edit form (filled with current details) and save changes."""
    animal = get_animal_or_404(pk)
    errors = {}

    # Start with the details already saved in the database
    values = {"animal_id": animal["animal_id"], "name": animal["name"],
              "age_years": str(animal["age_years"]),
              "age_months": str(animal["age_months"]),
              "breed": animal["breed"], "gender": animal["gender"],
              "species": animal["species"], "diseases": animal["diseases"] or ""}

    if request.method == "POST":
        values = read_form(request.form)
        photo_file = request.files.get("photo")
        errors = validate(values, photo_file, current_pk=pk)

        if not errors:
            photo = animal["photo"]                  # keep the old photo by default
            new_photo = save_photo(photo_file)
            if new_photo:                            # a new photo replaces the old one
                delete_photo(photo)
                photo = new_photo
            elif request.form.get("remove_photo"):   # farmer ticked "remove photo"
                delete_photo(photo)
                photo = None

            try:
                execute_db(
                    """UPDATE animals SET animal_id = ?, name = ?, age_years = ?,
                              age_months = ?, breed = ?, gender = ?, species = ?,
                              diseases = ?, photo = ?
                       WHERE id = ?""",
                    (values["animal_id"], values["name"],
                     int(values["age_years"]), int(values["age_months"] or 0),
                     values["breed"], values["gender"], values["species"],
                     values["diseases"], photo, pk))
            except sqlite3.IntegrityError:
                errors["animal_id"] = "This Animal ID is already used by another animal."
            else:
                flash(f"{values['name']} was updated successfully.", "success")
                return redirect(url_for("animal_profile", pk=pk))

    return render_template("animal_form.html", mode="edit", values=values,
                           errors=errors, animal=animal,
                           species_list=SPECIES_LIST, gender_list=GENDER_LIST)


@app.route("/animals/<int:pk>/delete", methods=["POST"])
def delete_animal(pk):
    """Delete an animal (the browser asks for confirmation first)."""
    animal = get_animal_or_404(pk)
    delete_photo(animal["photo"])
    execute_db("DELETE FROM animals WHERE id = ?", (pk,))
    flash(f"{animal['name']} was deleted.", "success")
    return redirect(url_for("dashboard"))


# ---------------------------------------------------------------
# 5. GPS API (used by gps_reader.py and by the maps on the website)
# ---------------------------------------------------------------
# Every tracker sends the same kind of message to /api/location, so adding
# more trackers later needs NO change here: each one just uses its own Animal ID.

def location_to_dict(row):
    """Turn a database row into a dictionary that can be sent as JSON."""
    return {
        "animal_pk": row["animal_pk"],
        "animal_id": row["animal_id"],
        "name": row["name"],
        "species": row["species"],
        "latitude": row["latitude"],
        "longitude": row["longitude"],
        "satellites": row["satellites"],
        "updated_at": row["updated_at"],
    }


LOCATION_SELECT = """
    SELECT l.animal_pk, a.animal_id, a.name, a.species,
           l.latitude, l.longitude, l.satellites, l.updated_at
    FROM animal_locations l
    JOIN animals a ON a.id = l.animal_pk
"""


@app.route("/api/location", methods=["POST"])
def receive_location():
    """
    Receive one GPS reading, for example:
      {"animal_id": "COW001", "latitude": 12.966997, "longitude": 77.711693, "satellites": 12}
    Checks the data, finds the animal by its Animal ID and saves the location.
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Please send the GPS data as JSON."), 400

    animal_id = str(data.get("animal_id", "")).strip()
    if animal_id == "":
        return jsonify(error="animal_id is missing."), 400

    # Convert the numbers (this fails if they are missing or not numbers)
    try:
        latitude = float(data.get("latitude"))
        longitude = float(data.get("longitude"))
        satellites = int(data.get("satellites", 0))
    except (TypeError, ValueError):
        return jsonify(error="latitude, longitude and satellites must be numbers."), 400

    # Validate the coordinates
    if not (math.isfinite(latitude) and math.isfinite(longitude)):
        return jsonify(error="Coordinates are not valid numbers."), 400
    if not (-90 <= latitude <= 90) or not (-180 <= longitude <= 180):
        return jsonify(error="Coordinates are outside the valid range."), 400
    if latitude == 0 and longitude == 0:
        return jsonify(error="Coordinates 0,0 mean 'no GPS fix', so they are ignored."), 400
    if not (0 <= satellites <= 60):
        return jsonify(error="Satellite count is not valid."), 400

    # Find the registered animal that owns this Animal ID
    animal = query_db("SELECT id, name FROM animals WHERE animal_id = ?",
                      (animal_id,), one=True)
    if animal is None:
        return jsonify(error=f"No registered animal has the ID {animal_id}. "
                             "Add the animal on the website first."), 404

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Insert the first location, or update the existing one for this animal
    execute_db(
        """INSERT INTO animal_locations (animal_pk, latitude, longitude, satellites, updated_at)
           VALUES (?, ?, ?, ?, ?)
           ON CONFLICT(animal_pk) DO UPDATE SET
               latitude = excluded.latitude,
               longitude = excluded.longitude,
               satellites = excluded.satellites,
               updated_at = excluded.updated_at""",
        (animal["id"], latitude, longitude, satellites, now))

    return jsonify(status="saved", animal=animal["name"], updated_at=now)


@app.route("/api/locations")
def api_all_locations():
    """Latest location of every animal that has a GPS tracker (used by the dashboard map)."""
    rows = query_db(LOCATION_SELECT + " ORDER BY a.name COLLATE NOCASE")
    return jsonify([location_to_dict(row) for row in rows])


@app.route("/api/locations/<int:pk>")
def api_animal_location(pk):
    """Latest location of ONE animal (used by the profile page map)."""
    animal = query_db("SELECT id FROM animals WHERE id = ?", (pk,), one=True)
    if animal is None:
        return jsonify(error="Animal not found."), 404
    row = query_db(LOCATION_SELECT + " WHERE l.animal_pk = ?", (pk,), one=True)
    if row is None:
        return jsonify(has_location=False)
    result = location_to_dict(row)
    result["has_location"] = True
    return jsonify(result)


# ---------------------------------------------------------------
# ERROR PAGES
# ---------------------------------------------------------------
@app.errorhandler(404)
def page_not_found(error):
    return render_template("404.html"), 404


@app.errorhandler(413)
def photo_too_large(error):
    flash("That photo is too large. Please choose a picture under 5 MB.", "error")
    return redirect(request.referrer or url_for("dashboard"))


# ---------------------------------------------------------------
# START THE WEBSITE
# ---------------------------------------------------------------
init_db()  # make sure the database and table exist

if __name__ == "__main__":
    # debug=True reloads the site when you change the code (use only while learning)
    app.run(debug=True)
