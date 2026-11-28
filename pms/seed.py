"""Seed data for PitfieldDesk. Demo day is 2026-11-28 ("today").

Scenario guests (SPEC section 4, same refs as console/mock_data.py):
  E1 Claire Dupont   PH-1042  room 104 Double, arrives today, room Dirty, ready 11:30, ETA 15:00
  E2 Daniel Okafor   PH-1048  room 107 Double, arrives today, ETA 18:00   (email has no ref)
  E3 Priya Patel     PH-1057  room 302 Family, 30 Nov -> 3 Dec, 0 children, no cot
  E4 Tomas Novak     PH-1039  room 205 Twin, in house, departs 29 Nov    (email has no ref)
                     -> night of 29 Nov: exactly ONE Twin free (205 itself); 205 is booked again from 30 Nov
  E5 Giulia Rossi    PH-1063  room 108 Double, 29 Nov -> 2 Dec
  E6 Martin Grant    PH-1071  room 203 Twin, in house, prepaid non-refundable rate
"""

import sqlite3

TODAY = "2026-11-28"

SCHEMA = """
DROP TABLE IF EXISTS rooms;
DROP TABLE IF EXISTS bookings;
DROP TABLE IF EXISTS audit;
CREATE TABLE rooms (
    room_no TEXT PRIMARY KEY, room_type TEXT NOT NULL, floor INTEGER NOT NULL,
    status TEXT NOT NULL, ready_at TEXT NOT NULL DEFAULT '', hk_note TEXT NOT NULL DEFAULT ''
);
CREATE TABLE bookings (
    ref TEXT PRIMARY KEY, guest_name TEXT NOT NULL, email TEXT NOT NULL DEFAULT '', phone TEXT NOT NULL DEFAULT '',
    adults INTEGER NOT NULL DEFAULT 2, children INTEGER NOT NULL DEFAULT 0,
    room_type TEXT NOT NULL, room_no TEXT NOT NULL,
    arrival_date TEXT NOT NULL, departure_date TEXT NOT NULL, eta TEXT NOT NULL DEFAULT '',
    early_check_in INTEGER NOT NULL DEFAULT 0, late_checkout INTEGER NOT NULL DEFAULT 0,
    cot INTEGER NOT NULL DEFAULT 0, extra_bed INTEGER NOT NULL DEFAULT 0,
    notes TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'Confirmed', rate TEXT NOT NULL DEFAULT ''
);
CREATE TABLE audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, ref TEXT NOT NULL,
    field TEXT NOT NULL, old TEXT, new TEXT
);
"""

# room_no, type, floor, housekeeping status, ready at, housekeeping note
ROOMS = [
    ("101", "Double", 1, "Occupied", "", ""),
    ("102", "Double", 1, "Occupied", "", "Due out today"),
    ("103", "Double", 1, "Inspected", "Ready", ""),
    ("104", "Double", 1, "Dirty", "11:30", "Previous guest checked out 09:40"),
    ("105", "Double", 1, "Clean", "Ready", ""),
    ("106", "Double", 1, "Clean", "Ready", ""),
    ("107", "Double", 1, "Clean", "Ready", ""),
    ("108", "Double", 1, "Inspected", "Ready", ""),
    ("109", "Double", 1, "Clean", "Ready", ""),
    ("110", "Double", 1, "Dirty", "14:00", "Maintenance: shower head replaced"),
    ("201", "Twin", 2, "Dirty", "12:30", ""),
    ("202", "Twin", 2, "Inspected", "Ready", ""),
    ("203", "Twin", 2, "Occupied", "", ""),
    ("204", "Twin", 2, "Occupied", "", ""),
    ("205", "Twin", 2, "Occupied", "", ""),
    ("206", "Twin", 2, "Clean", "Ready", ""),
    ("301", "Family", 3, "Occupied", "", ""),
    ("302", "Family", 3, "Clean", "Ready", ""),
    ("303", "Family", 3, "Inspected", "Ready", ""),
    ("304", "Family", 3, "Dirty", "13:00", ""),
]

# ref, guest, email, phone, adults, children, room, arrival, departure, eta, status, notes, rate, flags
B = [
    ("PH-1031", "Sarah Whitfield", "s.whitfield@example.com", "+44 7700 900111", 2, 0, "104", "2026-11-25", "2026-11-28", "16:00", "Checked out", "", "Flexible", {}),
    ("PH-1033", "James Holloway", "jholloway@example.com", "+44 7700 900145", 1, 0, "101", "2026-11-26", "2026-11-29", "19:00", "Checked in", "Business guest, invoice to company", "Corporate", {}),
    ("PH-1034", "Amelia Clarke", "amelia.clarke@example.com", "+44 7700 900162", 2, 0, "102", "2026-11-27", "2026-11-28", "14:00", "Checked in", "", "Flexible", {"late_checkout": 1}),
    ("PH-1036", "Lukas Weber", "lukas.weber@example.de", "+49 151 2345 6789", 2, 0, "204", "2026-11-26", "2026-11-30", "15:30", "Checked in", "", "Flexible", {}),
    ("PH-1038", "Sophie Martin", "sophie.martin@example.fr", "+33 6 12 34 56 78", 2, 2, "301", "2026-11-26", "2026-11-29", "17:00", "Checked in", "Children aged 6 and 9", "Family", {"extra_bed": 1}),
    ("PH-1039", "Tomas Novak", "tomas.novak@example.com", "+420 601 234 567", 2, 0, "205", "2026-11-25", "2026-11-29", "15:00", "Checked in", "", "Flexible", {}),
    ("PH-1041", "Oliver Bennett", "o.bennett@example.com", "+44 7700 900188", 1, 0, "103", "2026-11-28", "2026-11-29", "20:00", "Confirmed", "", "Flexible", {}),
    ("PH-1042", "Claire Dupont", "claire.dupont@example.com", "+33 6 98 76 54 32", 2, 0, "104", "2026-11-28", "2026-11-30", "15:00", "Confirmed", "", "Flexible", {}),
    ("PH-1044", "Hannah Schmidt", "hannah.schmidt@example.de", "+49 160 9876 5432", 2, 0, "201", "2026-11-28", "2026-12-01", "16:00", "Confirmed", "", "Advance purchase", {}),
    ("PH-1045", "Yuki Tanaka", "yuki.tanaka@example.jp", "+81 90 1234 5678", 2, 0, "105", "2026-11-28", "2026-12-02", "14:00", "Confirmed", "Quiet room requested", "Flexible", {}),
    ("PH-1048", "Daniel Okafor", "d.okafor@example.com", "+234 803 123 4567", 2, 0, "107", "2026-11-28", "2026-12-01", "18:00", "Confirmed", "", "Flexible", {}),
    ("PH-1050", "Emma Johansson", "emma.johansson@example.se", "+46 70 123 45 67", 2, 0, "202", "2026-11-29", "2026-12-02", "15:00", "Confirmed", "", "Flexible", {}),
    ("PH-1052", "Carlos Mendes", "carlos.mendes@example.pt", "+351 912 345 678", 2, 0, "109", "2026-11-29", "2026-12-01", "13:00", "Confirmed", "", "Advance purchase", {}),
    ("PH-1053", "Fatima Al-Sayed", "fatima.alsayed@example.com", "+971 50 123 4567", 2, 0, "206", "2026-11-28", "2026-11-30", "21:00", "Confirmed", "", "Flexible", {}),
    ("PH-1055", "Liam O'Connor", "liam.oconnor@example.ie", "+353 87 123 4567", 2, 0, "110", "2026-11-30", "2026-12-02", "16:00", "Confirmed", "", "Flexible", {}),
    ("PH-1057", "Priya Patel", "priya.patel@example.com", "+44 7700 900234", 2, 0, "302", "2026-11-30", "2026-12-03", "15:00", "Confirmed", "", "Family", {}),
    ("PH-1059", "Isabelle Laurent", "i.laurent@example.fr", "+33 7 11 22 33 44", 2, 0, "101", "2026-11-30", "2026-12-04", "15:00", "Confirmed", "", "Flexible", {}),
    ("PH-1061", "Noah Fischer", "noah.fischer@example.ch", "+41 79 123 45 67", 2, 1, "303", "2026-12-01", "2026-12-04", "14:00", "Confirmed", "", "Family", {}),
    ("PH-1063", "Giulia Rossi", "giulia.rossi@example.com", "+39 347 123 4567", 2, 0, "108", "2026-11-29", "2026-12-02", "15:00", "Confirmed", "", "Flexible", {}),
    ("PH-1066", "Chloe Evans", "chloe.evans@example.com", "+44 7700 900277", 2, 0, "205", "2026-11-30", "2026-12-03", "15:00", "Confirmed", "", "Flexible", {}),
    ("PH-1068", "Ahmed Khan", "ahmed.khan@example.com", "+44 7700 900301", 1, 0, "106", "2026-12-02", "2026-12-05", "18:30", "Confirmed", "", "Corporate", {}),
    ("PH-1071", "Martin Grant", "m.grant@example.com", "+44 7700 900322", 2, 0, "203", "2026-11-27", "2026-11-30", "15:00", "Checked in", "Prepaid, non-refundable rate. Asked for canal view (not guaranteed).", "Non-refundable", {}),
    ("PH-1073", "Mia Kowalski", "mia.kowalski@example.pl", "+48 501 234 567", 2, 2, "304", "2026-12-03", "2026-12-05", "15:00", "Confirmed", "", "Family", {}),
    ("PH-1075", "Ben Taylor", "ben.taylor@example.com", "+44 7700 900356", 2, 0, "102", "2026-12-01", "2026-12-03", "15:00", "Confirmed", "", "Flexible", {}),
    ("PH-1077", "Grace Lee", "grace.lee@example.com", "+44 7700 900389", 2, 0, "104", "2026-12-04", "2026-12-05", "15:00", "Confirmed", "", "Flexible", {}),
    ("PH-1079", "Robert Hughes", "r.hughes@example.com", "+44 7700 900412", 2, 0, "109", "2026-12-02", "2026-12-04", "17:00", "Cancelled", "Cancelled by guest 20 Nov", "Flexible", {}),
]


def load(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.executemany("INSERT INTO rooms VALUES (?,?,?,?,?,?)", ROOMS)
    types = {r[0]: r[1] for r in ROOMS}
    for ref, name, email, phone, ad, ch, room, arr, dep, eta, status, notes, rate, flags in B:
        conn.execute(
            """INSERT INTO bookings (ref, guest_name, email, phone, adults, children, room_type, room_no,
               arrival_date, departure_date, eta, early_check_in, late_checkout, cot, extra_bed, notes, status, rate)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (ref, name, email, phone, ad, ch, types[room], room, arr, dep, eta,
             flags.get("early_check_in", 0), flags.get("late_checkout", 0), flags.get("cot", 0),
             flags.get("extra_bed", 0), notes, status, rate),
        )
    conn.commit()
