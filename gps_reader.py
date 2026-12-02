"""
gps_reader.py - sends GPS data from the ESP32-C3 (USB) to the website

How it works:
  ESP32-C3 --USB cable--> this program --HTTP--> Flask website (/api/location)

Run it in its own PyCharm Run window while app.py is also running.
Close the Arduino Serial Monitor first, because only one program can use
COM5 at a time.

Usage:
  python gps_reader.py          (uses the port written below)
  python gps_reader.py COM6     (uses another port, e.g. a second tracker)

Libraries:
  pyserial  - lets Python read the USB serial port
  requests  - lets Python send data to the Flask website
"""

import sys
import time

import requests
import serial

# ---------- Settings (change these if needed) ----------
SERIAL_PORT = "COM5"                                   # the ESP32-C3 port
BAUD_RATE = 115200                                     # same as Serial.begin() in Arduino
SERVER_URL = "http://127.0.0.1:5000/api/location"      # the Flask website
RETRY_SECONDS = 3                                      # wait before reconnecting


def checksum(text):
    """XOR of all characters. The Arduino code calculates the same number."""
    value = 0
    for character in text:
        value ^= ord(character)
    return value


def parse_line(line):
    """
    Turn one line like  GPS,COW001,12.966997,77.711693,12*2B  into a dictionary.
    Returns None if the line is not GPS data, and the text "bad" if it is damaged.
    """
    if not line.startswith("GPS,"):
        return None                      # debug text from the ESP32: ignore it

    body, star, given = line.rpartition("*")
    if star == "":
        return "bad"                     # no checksum: the line was cut short

    try:
        if int(given, 16) != checksum(body):
            return "bad"                 # checksum does not match: damaged line
        parts = body.split(",")
        if len(parts) != 5:
            return "bad"
        _, animal_id, latitude, longitude, satellites = parts
        if animal_id == "":
            return "bad"
        return {
            "animal_id": animal_id,
            "latitude": float(latitude),
            "longitude": float(longitude),
            "satellites": int(satellites),
        }
    except ValueError:
        return "bad"


def send_to_website(data):
    """Send one GPS reading to Flask and print what happened."""
    try:
        response = requests.post(SERVER_URL, json=data, timeout=3)
    except requests.exceptions.RequestException:
        print("Cannot reach the website. Is app.py running?")
        return

    if response.status_code == 200:
        print(f"Sent {data['animal_id']}: {data['latitude']}, {data['longitude']} "
              f"({data['satellites']} satellites)")
    else:
        try:
            reason = response.json().get("error", response.text)
        except ValueError:
            reason = response.text
        print(f"Website refused the data ({response.status_code}): {reason}")


def handle_line(line):
    """Decide what to do with one line received from the ESP32-C3."""
    result = parse_line(line)
    if result is None:
        return
    if result == "bad":
        print("Ignored a damaged GPS line:", line)
        return
    send_to_website(result)


def main():
    port = sys.argv[1] if len(sys.argv) > 1 else SERIAL_PORT
    print("GPS reader started. Press the red Stop button to quit.")

    while True:
        try:
            print(f"Opening {port} ...")
            with serial.Serial(port, BAUD_RATE, timeout=2) as connection:
                print(f"Connected to {port}. Waiting for GPS data ...")
                while True:
                    raw = connection.readline()      # waits up to 2 seconds
                    if not raw:
                        continue
                    line = raw.decode("utf-8", errors="ignore").strip()
                    handle_line(line)
        except serial.SerialException as error:
            # Cable unplugged, wrong port, or Serial Monitor still open
            print(f"Serial problem: {error}")
            print("Check the USB cable and close the Arduino Serial Monitor. "
                  f"Trying again in {RETRY_SECONDS} seconds ...")
            time.sleep(RETRY_SECONDS)
        except KeyboardInterrupt:
            print("GPS reader stopped.")
            break


if __name__ == "__main__":
    main()
