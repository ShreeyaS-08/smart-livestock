# SmartHerd - Livestock Management Website

A simple website for our first-year B.Tech mini project,
**"IoT-Based Smart Livestock Tracking and Management System"**.

Farmers can register animals, search and filter them, open a profile for each
animal, edit details and delete records. Everything is saved in a local SQLite
database, so records are still there after you refresh or restart the site.

## Features

- Add animals with ID, name, age (years and months), breed, gender, species,
  optional diseases and an optional photo
- Dashboard with statistics and a full list of animals
- Search by name or ID, and filter by species, breed and gender
- Individual profile page for each animal
- Edit animal details (including the Animal ID, duplicates are blocked)
- Delete with a confirmation message
- Form checks: required fields cannot be empty and age cannot be negative
- Works on desktop and mobile
- **Live GPS tracking:** a map on each animal's profile and a herd map on the dashboard, updated automatically from the ESP32-C3 + NEO-6M tracker

## Technology

| Part | Tool |
|------|------|
| Backend | Python Flask |
| Database | SQLite (a single file, `livestock.db`) |
| Frontend | HTML and CSS, plus small JavaScript files for the live maps (Leaflet + OpenStreetMap) |
| GPS link | ESP32-C3 + NEO-6M, USB serial, `gps_reader.py` (pyserial + requests) |

## Project structure

```
smart-livestock/
├── app.py              <- all the website code (routes, database, validation, GPS API)
├── gps_reader.py       <- reads the ESP32-C3 over USB and sends GPS data to the website
├── arduino/gps_tracker/gps_tracker.ino  <- the ESP32-C3 program (Arduino IDE)
├── requirements.txt    <- Python packages needed
├── README.md
├── .gitignore
├── livestock.db        <- created automatically when you first run the site
├── templates/          <- HTML pages
│   ├── base.html         (sidebar and page frame shared by all pages)
│   ├── dashboard.html
│   ├── animal_form.html  (used for both Add and Edit)
│   ├── profile.html
│   └── 404.html
└── static/
    ├── css/style.css   <- all the styling
    ├── js/             <- map scripts (gps_common.js, profile_map.js, dashboard_map.js)
    └── uploads/        <- animal photos are saved here
```

## How to install and run locally

You need **Python 3.9 or newer**. Check with `python --version`
(on Mac/Linux you may need `python3`).

1. Open a terminal in the project folder.

2. Create a virtual environment (keeps packages for this project separate):

   ```
   # Windows
   python -m venv venv
   venv\Scripts\activate

   # Mac / Linux
   python3 -m venv venv
   source venv/bin/activate
   ```

3. Install the packages:

   ```
   pip install -r requirements.txt
   ```

4. Start the website:

   ```
   python app.py
   ```

5. Open **http://127.0.0.1:5000** in your browser.

The database file `livestock.db` is created automatically the first time you run
the site. To stop the site, press `Ctrl + C` in the terminal.

### Open it on a phone (same WiFi)

Change the last line of `app.py` to `app.run(debug=True, host="0.0.0.0")`, find your
laptop's IP address, and open `http://<laptop-ip>:5000` on the phone.
Only do this on a trusted WiFi network.

## How to upload the project to GitHub

1. Create an account at https://github.com and click **New repository**.
   Give it a name (for example `smart-livestock`) and click **Create repository**.
   Do not add a README there, we already have one.

2. In the project folder, run:

   ```
   git init
   git add .
   git commit -m "First version of SmartHerd livestock website"
   git branch -M main
   git remote add origin https://github.com/YOUR-USERNAME/smart-livestock.git
   git push -u origin main
   ```

3. Teammates can then download it with:

   ```
   git clone https://github.com/YOUR-USERNAME/smart-livestock.git
   ```

   and follow the install steps above.

### What is NOT uploaded

The `.gitignore` file keeps these out of GitHub:

- `livestock.db` (the local database with your animal records)
- photos inside `static/uploads/`
- `venv/` and `__pycache__/`
- `.env` files and key files

This project has **no passwords or private keys in the code**. Flask needs a secret
value only to sign the "success message" cookie. By default `app.py` makes a random one
each time it starts. If you want to set your own, use an environment variable
instead of writing it in the code:

```
# Windows (PowerShell)
$env:SECRET_KEY = "type-any-long-random-text"

# Mac / Linux
export SECRET_KEY="type-any-long-random-text"
```

Never commit passwords, API keys or `.env` files to GitHub.

## GPS tracking setup (ESP32-C3 + NEO-6M)

Data path: **NEO-6M -> ESP32-C3 -> USB cable -> `gps_reader.py` -> Flask website -> SQLite -> maps**

Your existing wiring is unchanged: GPS TX -> GPIO 5, GPS RX -> GPIO 4, 9600 baud.

### 1. Register the animal first
Open the website, click **Add Animal** and register an animal whose **Animal ID is exactly `COW001`**
(capital letters do not matter, but the spelling must match the one in the Arduino code).
The website refuses GPS data for IDs that are not registered.

### 2. Upload the new program to the ESP32-C3
1. Open Arduino IDE 2.3.11 and choose **File -> Open**. Select `arduino/gps_tracker/gps_tracker.ino`.
2. Keep your usual settings: **Tools -> Board -> ESP32C3 Dev Module** and **Tools -> Port -> COM5**.
3. If you registered a different Animal ID, change the line `#define ANIMAL_ID "COW001"`.
4. Click **Upload**. Then open **Serial Monitor** (115200 baud). Once the GPS has a fix you will see your
   normal status block plus a line like `GPS,COW001,12.966997,77.711693,12*2B`.
5. **Close the Serial Monitor** (only one program can use COM5 at a time).

### 3. Run the website and the reader in PyCharm
1. Install the new libraries in the PyCharm Terminal: `pip install -r requirements.txt`
2. Run `app.py` (right-click -> Run 'app'). Leave it running.
3. Run `gps_reader.py` (right-click -> Run 'gps_reader'). It opens in a second Run tab.
   You should see `Connected to COM5` and then `Sent COW001: 12.96..., 77.71... (12 satellites)` every 2 seconds.
4. Open the animal's profile and the dashboard. The **Live location** card and the **Live herd map**
   show the marker, and it moves by itself every 3 seconds.

The maps need an internet connection (Leaflet and the OpenStreetMap pictures load from the internet).
Everything else works offline.

### Troubleshooting
| Message or problem | What to do |
|--------------------|-----------|
| `Serial problem: could not open port 'COM5'` | Close the Arduino Serial Monitor, check the cable, check the port number in Device Manager. Change `SERIAL_PORT` in `gps_reader.py` or run `python gps_reader.py COM6`. |
| `Cannot reach the website. Is app.py running?` | Start `app.py` first. |
| `No registered animal has the ID ...` | Register the animal on the website with the same ID as in the Arduino code. |
| `Ignored a damaged GPS line` | Seen once at start-up is normal. If it repeats, try another USB cable. |
| Profile says "No GPS location has been received" | GPS has no fix yet (go near a window or outdoors) or `gps_reader.py` is not running. |
| Badge says "Last seen ... ago" | The tracker has stopped sending (no fix, unplugged, or reader stopped). The last known position is still shown. |
| Cannot upload from Arduino IDE | Stop `gps_reader.py` first because it is using COM5. |

### How the GPS parts work (for viva questions)
- **Line format:** `GPS,<animal id>,<latitude>,<longitude>,<satellites>*<checksum>`. The checksum is the XOR of all
  characters before the `*`. `gps_reader.py` recalculates it, so damaged lines are thrown away.
  Other ESP32 messages are ignored because they do not start with `GPS,`.
- **Why a separate reader program?** Flask's debug mode starts two copies of the site, and both would fight for
  the USB port. A separate script also never blocks the website.
- **Database:** a new table `animal_locations` stores the *latest* location of each animal using the animal's
  internal `id`, so one animal's coordinates can never show on another animal's profile.
  Existing animal records are not changed. If an animal is deleted, its location is deleted too.
- **API routes:** `POST /api/location` (receives and validates data), `GET /api/locations` (all animals),
  `GET /api/locations/<id>` (one animal). Invalid, out-of-range or `0,0` coordinates are rejected.
- **Live updates:** the map scripts ask the API every 3 seconds. A tracker is "Live" if it reported in
  the last 30 seconds.

### Adding more trackers later
Each tracker is one ESP32-C3 + NEO-6M with its **own Animal ID** in its program. The website needs no changes.

- **Several trackers on one laptop:** plug each ESP32-C3 into its own USB port and start one reader per port,
  for example `python gps_reader.py COM5` and `python gps_reader.py COM6` (two PyCharm Run tabs).
- **Collars worn by animals in a field:** USB will not reach them. Each ESP32-C3 then needs a wireless link
  (Wi-Fi or LoRa) and can send the same message to `/api/location`. Before doing that, add a tracker key to the
  API (the API currently trusts anything on your own computer).
- Two GPS modules on one ESP32-C3 are not two independent trackers, so use one ESP32-C3 per animal.

## How the main parts work (for viva questions)

- **Routes**: each page is a Python function with `@app.route(...)`.
- **Database**: `init_db()` creates the `animals` table. `query_db()` reads data and
  `execute_db()` adds, changes or deletes data. Queries use `?` placeholders so typed
  text can never break the SQL (this prevents SQL injection).
- **Duplicate IDs**: the `animal_id` column is `UNIQUE`, and `validate()` also checks
  before saving, so the farmer sees a friendly message.
- **Editing**: the Edit page opens the same form as Add, already filled in. The
  update uses the animal's internal `id`, so the Animal ID can be corrected safely.
- **Templates**: `base.html` holds the sidebar. Other pages fill the `content` block.
- **Photos**: saved in `static/uploads/` with a random file name; only the file name
  is stored in the database.

## Planned future features

The code is organised so these can be added without rewriting everything:

| Feature | Where it would fit |
|---------|--------------------|
| QR code for each animal | New route using the profile URL `/animals/<id>` |
| Vaccination records and reminders | New `vaccinations` table linked to `animals.id`, new card on the profile page |
| GPS herd tracking | **Done for USB trackers** (`animal_locations`, maps). Next: wireless collars and a `location_history` table to draw paths |
| BLE / RFID detection | New `detections` table filled by the lead collar |
| Missing animal alerts | Compare latest detections with the animals list |
| Farmer login, multiple herds | New `farmers` and `herds` tables, `herd_id` column in `animals` |

## Team

Add your team members' names and college here.
