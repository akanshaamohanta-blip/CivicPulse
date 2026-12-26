# Leave empty to use a local file database (SQLite, no setup needed).
# For PostgreSQL, put your own password here:
# DATABASE_URL = "postgresql://postgres:YOUR_PASSWORD@localhost:5432/civicpulse"
DATABASE_URL = ""

API_URL = "http://127.0.0.1:8000"

# Approximate centre of each area (latitude, longitude)
AREAS = {
    "Patia": (20.3534, 85.8266),
    "Jaydev Vihar": (20.2961, 85.8189),
    "Saheed Nagar": (20.2893, 85.8439),
    "Nayapalli": (20.2914, 85.8083),
    "Khandagiri": (20.2560, 85.7815),
    "Jagamara": (20.2606, 85.7921),
    "Old Town": (20.2382, 85.8338),
    "Rasulgarh": (20.2970, 85.8614),
}
