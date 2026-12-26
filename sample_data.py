from datetime import datetime, timedelta

import db
from service import TIME_FORMAT, save_complaint

# (text, area, days ago)
SAMPLES = [
    ("There has been no water supply in our area for three days.", "Patia", 6),
    ("There is no water supply in our area for three days.", "Patia", 5),
    ("No water supply in our area since three days.", "Patia", 4),
    ("Still no water supply in our area for three days.", "Patia", 2),
    ("Huge pothole on the main road is causing accidents.", "Jaydev Vihar", 25),
    ("The road near the bus stop is badly broken.", "Jaydev Vihar", 12),
    ("Garbage has not been collected for one week.", "Saheed Nagar", 9),
    ("The drain is blocked and overflowing onto the street.", "Saheed Nagar", 3),
    ("Street light is not working near the park.", "Nayapalli", 15),
    ("A live wire is hanging from the electric pole, very dangerous.", "Khandagiri", 1),
    ("Power cut since last night in our colony.", "Old Town", 1),
    ("Dustbins are full and there is a bad smell.", "Rasulgarh", 8),
]

if __name__ == "__main__":
    db.init_db()
    if db.query("SELECT id FROM reports LIMIT 1"):
        print("Database already has complaints. Nothing added.")
    else:
        for text, area, days in SAMPLES:
            when = (datetime.now() - timedelta(days=days)).strftime(TIME_FORMAT)
            row = save_complaint(text, area, created_at=when)
            print(row["id"], row["category"], row["urgency"], row["duplicate_of"], "|", text)
