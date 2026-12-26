from datetime import datetime
from math import cos, hypot, radians

import db
import nlp

TIME_FORMAT = "%Y-%m-%d %H:%M"
STATUSES = ["Open", "In progress", "Resolved"]
SAME_SPOT_METRES = 300
URGENCY_POINTS = {"Low": 10, "Medium": 25, "High": 40}


def now():
    return datetime.now().strftime(TIME_FORMAT)


def metres_between(lat1, lon1, lat2, lon2):
    """Good enough for short distances inside one city."""
    x = radians(lon2 - lon1) * cos(radians((lat1 + lat2) / 2))
    y = radians(lat2 - lat1)
    return 6_371_000 * hypot(x, y)


def nearby(row, latitude, longitude):
    # If either report has no exact pin, the area match is all we can use
    if latitude is None or row["latitude"] is None:
        return True
    return metres_between(latitude, longitude, row["latitude"], row["longitude"]) <= SAME_SPOT_METRES


def log_status(issue_id, status, when):
    db.query("INSERT INTO status_log (issue_id, status, changed_at) VALUES (?, ?, ?)",
             (issue_id, status, when))


def save_complaint(text, area, latitude=None, longitude=None, created_at=None):
    created_at = created_at or now()
    category = nlp.classify(text)
    # A new report never joins an issue that is already resolved
    rows = db.query(
        "SELECT id, text, latitude, longitude FROM reports "
        "WHERE area = ? AND category = ? AND duplicate_of IS NULL AND status != 'Resolved'",
        (area, category),
    )
    candidates = [row for row in rows if nearby(row, latitude, longitude)]
    duplicate_of, _ = nlp.find_duplicate(text, candidates)
    saved = db.query(
        "INSERT INTO reports (text, area, latitude, longitude, category, urgency, "
        "duplicate_of, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, 'Open', ?) RETURNING *",
        (text, area, latitude, longitude, category, nlp.urgency(text), duplicate_of, created_at),
    )[0]
    if duplicate_of is None:
        log_status(saved["id"], "Open", created_at)
    return saved


def set_status(issue_id, status):
    found = db.query("SELECT status FROM reports WHERE id = ? AND duplicate_of IS NULL", (issue_id,))
    if not found:
        return False
    if found[0]["status"] != status:
        db.query("UPDATE reports SET status = ? WHERE id = ?", (status, issue_id))
        log_status(issue_id, status, now())
    return True


def history(issue_id):
    return {
        "reports": db.query("SELECT id, created_at, text FROM reports "
                            "WHERE id = ? OR duplicate_of = ? ORDER BY created_at, id",
                            (issue_id, issue_id)),
        "status_changes": db.query("SELECT status, changed_at FROM status_log "
                                   "WHERE issue_id = ? ORDER BY id", (issue_id,)),
    }


def list_issues():
    """One issue = the first complaint plus all its duplicates."""
    groups = {}
    for row in db.query("SELECT * FROM reports ORDER BY id"):
        groups.setdefault(row["duplicate_of"] or row["id"], []).append(row)

    issues = []
    for issue_id, rows in groups.items():
        first = rows[0]
        end = datetime.now()
        if first["status"] == "Resolved":
            changed = history(issue_id)["status_changes"][-1]["changed_at"]
            end = datetime.strptime(changed, TIME_FORMAT)
        started = min(row["created_at"] for row in rows)
        days_open = max((end - datetime.strptime(started, TIME_FORMAT)).days, 0)
        urgency = max((row["urgency"] for row in rows), key=URGENCY_POINTS.get)
        # Out of 100: urgency (40) + number of reports (40) + age (20)
        priority = URGENCY_POINTS[urgency] + min(len(rows) * 8, 40) + min(days_open, 20)
        pins = [row for row in rows if row["latitude"] is not None]
        issues.append({
            "issue_id": issue_id, "area": first["area"], "category": first["category"],
            "status": first["status"], "urgency": urgency, "reports": len(rows),
            "days_open": days_open, "priority": 0 if first["status"] == "Resolved" else priority,
            "first_reported": started, "problem": first["text"],
            "latitude": pins[0]["latitude"] if pins else None,
            "longitude": pins[0]["longitude"] if pins else None,
        })
    return sorted(issues, key=lambda issue: issue["priority"], reverse=True)
