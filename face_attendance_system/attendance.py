import csv
import os
from datetime import datetime, time

FILE = "attendance.csv"

HEADERS = [
    "ID",
    "Name",
    "Date",
    "CheckIn",
    "CheckOut",
    "Status",
    "Attendance",
    "Remarks"
]


# --------------------------------------------------
# Create CSV if not exists
# --------------------------------------------------
def _ensure_file():
    if not os.path.exists(FILE):
        with open(FILE, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(HEADERS)
        return

    with open(FILE, "r", newline="") as f:
        rows = list(csv.reader(f))

    if len(rows) == 0:
        with open(FILE, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(HEADERS)
        return

    if rows[0] != HEADERS:
        with open(FILE, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(HEADERS)
            if len(rows) > 1:
                writer.writerows(rows[1:])


# --------------------------------------------------
# Attendance
# --------------------------------------------------
def mark_attendance(name):

    _ensure_file()

    now = datetime.now()

    today = now.strftime("%Y-%m-%d")
    current_time = now.strftime("%H:%M:%S")

    checkin_start = time(9, 0)
    checkin_end = time(9, 30)
    checkout_time = time(15, 0)

    with open(FILE, "r", newline="") as f:
        rows = list(csv.reader(f))

    # -----------------------------
    # Existing record?
    # -----------------------------
    for i in range(1, len(rows)):

        if rows[i][1] == name and rows[i][2] == today:

            # Already checked out
            if rows[i][4] != "":
                return

            # Checkout only after 3 PM
            if now.time() >= checkout_time:

                rows[i][4] = current_time
                rows[i][5] = "Checked Out"

                with open(FILE, "w", newline="") as f:
                    writer = csv.writer(f)
                    writer.writerows(rows)

                print(f"{name} Checked Out")
                return

            else:
                return

    # -----------------------------
    # New Check-In
    # -----------------------------
    attendance = "Present"

    if now.time() <= checkin_end:
        remarks = "On Time"
    else:
        remarks = "Late"

    new_id = len(rows)

    rows.append([
        new_id,
        name,
        today,
        current_time,
        "",
        "Checked In",
        attendance,
        remarks
    ])

    with open(FILE, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerows(rows)

    print(f"{name} Checked In")


# --------------------------------------------------
# Dashboard
# --------------------------------------------------
def get_all_records():

    _ensure_file()

    records = []

    with open(FILE, "r", newline="") as f:

        reader = csv.DictReader(f)

        for row in reader:
            records.append({
                "ID": row.get("ID", ""),
                "Name": row.get("Name", ""),
                "Date": row.get("Date", ""),
                "CheckIn": row.get("CheckIn", ""),
                "CheckOut": row.get("CheckOut", ""),
                "Status": row.get("Status", ""),
                "Attendance": row.get("Attendance", ""),
                "Remarks": row.get("Remarks", "")
            })

    return records


_ensure_file()