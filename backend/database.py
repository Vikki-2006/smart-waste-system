import os
import random
import shutil
import sqlite3
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash

try:
    from .config import Config
except ImportError:
    from config import Config

DB_PATH = Config.DB_PATH

WASTE_CATEGORIES = [
    "Wet Waste",
    "Dry Waste",
    "Domestic Hazardous Waste",
    "Sanitary Waste",
    "E-Waste",
    "C&D Waste",
]

DEFAULT_DISTRICTS = [
    ("Tamil Nadu", "Chennai", "சென்னை", "TN-01"),
    ("Tamil Nadu", "Tiruchirappalli", "திருச்சிராப்பள்ளி", "TN-45"),
    ("Tamil Nadu", "Madurai", "மதுரை", "TN-58"),
    ("Tamil Nadu", "Coimbatore", "கோயம்புத்தூர்", "TN-38"),
    ("Tamil Nadu", "Salem", "சேலம்", "TN-30"),
    ("Tamil Nadu", "Tirunelveli", "திருநெல்வேலி", "TN-72"),
]

# (district_name, name, tamil_name, body_type, depot_lat, depot_lng, depot_name)
DEFAULT_LOCAL_BODIES = [
    ("Chennai", "Greater Chennai Corporation", "பெருநகர சென்னை மாநகராட்சி", "Corporation", 13.0604, 80.2496, "Ripon Building Central SWM Depot"),
    ("Chennai", "Tambaram City Municipal Corporation", "தாம்பரம் மாநகராட்சி", "Corporation", 12.9249, 80.1000, "Tambaram West Transfer Station"),
    ("Tiruchirappalli", "Tiruchirappalli City Corporation", "திருச்சிராப்பள்ளி மாநகராட்சி", "Corporation", 10.8155, 78.6885, "Ariyamangalam Micro-Compost Yard"),
    ("Tiruchirappalli", "Manachanallur Town Panchayat", "மண்ணச்சநல்லூர் பேரூராட்சி", "Town Panchayat", 10.9032, 78.7044, "Manachanallur Resource Recovery Park"),
    ("Madurai", "Madurai City Corporation", "மதுரை மாநகராட்சி", "Corporation", 9.9252, 78.1198, "Vellakkal SWM Processing Center"),
    ("Coimbatore", "Coimbatore City Municipal Corporation", "கோயம்புத்தூர் மாநகராட்சி", "Corporation", 11.0168, 76.9558, "Vellalore Integrated Waste Yard"),
    ("Coimbatore", "Pollachi Municipality", "பொள்ளாச்சி நகராட்சி", "Municipality", 10.6589, 77.0082, "Pollachi Municipal Compost Depot"),
    ("Salem", "Salem City Municipal Corporation", "சேலம் மாநகராட்சி", "Corporation", 11.6643, 78.1460, "Erumapalayam SWM Yard"),
    ("Tirunelveli", "Tirunelveli City Municipal Corporation", "திருநெல்வேலி மாநகராட்சி", "Corporation", 8.7139, 77.7567, "Ramayanpatti Compost Hub"),
]

# (local_body_name, zone_name, ward_number, ward_name, households, inspector, shift, segregation_pct)
DEFAULT_WARDS = [
    ("Greater Chennai Corporation", "Zone 9 - Teynampet", "136", "T. Nagar", 4200, "S. Karthikeyan", "06:00 AM - 10:30 AM", 84.5),
    ("Greater Chennai Corporation", "Zone 9 - Teynampet", "119", "Triplicane & Marina", 3850, "M. Selvi", "06:00 AM - 10:30 AM", 78.2),
    ("Greater Chennai Corporation", "Zone 10 - Kodambakkam", "127", "Koyambedu Market", 3100, "R. Vignesh", "05:30 AM - 10:00 AM", 72.4),
    ("Greater Chennai Corporation", "Zone 8 - Anna Nagar", "102", "Anna Nagar West", 4600, "P. Anitha", "06:00 AM - 10:30 AM", 89.0),
    ("Greater Chennai Corporation", "Zone 13 - Adyar", "170", "Guindy Industrial", 2400, "K. Prabhu", "07:00 AM - 11:30 AM", 81.0),
    ("Greater Chennai Corporation", "Zone 13 - Adyar", "175", "Adyar LB Road", 3900, "D. Lakshmi", "06:00 AM - 10:30 AM", 86.3),
    ("Tambaram City Municipal Corporation", "Zone 2 - Tambaram", "28", "Tambaram Sanatorium", 3150, "N. Rajesh", "06:30 AM - 11:00 AM", 80.5),
    ("Tiruchirappalli City Corporation", "Ariyamangalam Zone", "18", "Chathiram Bus Stand", 3400, "T. Murugan", "06:00 AM - 10:30 AM", 83.2),
    ("Tiruchirappalli City Corporation", "K. Abishekapuram Zone", "24", "Thillai Nagar", 3750, "V. Kavitha", "06:00 AM - 10:30 AM", 88.4),
    ("Tiruchirappalli City Corporation", "Srirangam Zone", "03", "Srirangam Temple", 3950, "A. Senthil", "05:30 AM - 10:00 AM", 85.1),
    ("Manachanallur Town Panchayat", "Central Panchayat", "05", "Manachanallur Bazaar", 1450, "R. Deepa", "06:30 AM - 10:30 AM", 79.0),
    ("Madurai City Corporation", "Zone 3 - Central", "52", "Town Hall & Meenakshi Zone", 3600, "B. Pandian", "05:30 AM - 10:00 AM", 76.8),
    ("Madurai City Corporation", "Zone 2 - North", "29", "Mattuthavani Terminus", 2950, "S. Revathi", "06:00 AM - 10:30 AM", 81.5),
    ("Coimbatore City Municipal Corporation", "Central Zone", "68", "Gandhipuram", 4100, "G. Natarajan", "06:00 AM - 10:30 AM", 87.6),
    ("Coimbatore City Municipal Corporation", "West Zone", "72", "RS Puram", 3800, "L. Priya", "06:00 AM - 10:30 AM", 90.2),
    ("Coimbatore City Municipal Corporation", "South Zone", "82", "Ukkadam Market", 3300, "M. Saravanan", "05:30 AM - 10:00 AM", 75.4),
    ("Pollachi Municipality", "Municipal North", "12", "Pollachi Gandhi Market", 2100, "K. Balaji", "06:30 AM - 11:00 AM", 82.0),
    ("Salem City Municipal Corporation", "Ammapet Zone", "14", "Five Roads & Fairlands", 3500, "R. Elango", "06:00 AM - 10:30 AM", 84.0),
    ("Tirunelveli City Municipal Corporation", "Palayamkottai Zone", "31", "Palayamkottai Bus Stand", 3200, "P. Subramanian", "06:00 AM - 10:30 AM", 81.9),
]

# Real Tamil Nadu geographical coordinates
# (code, location, local_body, ward_num, waste_type, cap_liters, cap_kg, fill_pct, lat, lng, source)
DEFAULT_TN_BINS = [
    ("TN-CHN-001", "T. Nagar Panagal Park", "Greater Chennai Corporation", "136", "Dry Waste", 360, 140, 84.5, 13.0418, 80.2341, "sensor"),
    ("TN-CHN-002", "Marina Beach Service Road", "Greater Chennai Corporation", "119", "Wet Waste", 360, 180, 91.2, 13.0500, 80.2824, "sensor"),
    ("TN-CHN-003", "Koyambedu Wholesale Market", "Greater Chennai Corporation", "127", "Wet Waste", 660, 320, 94.0, 13.0694, 80.1948, "sensor"),
    ("TN-CHN-004", "Anna Nagar Tower Park", "Greater Chennai Corporation", "102", "Dry Waste", 240, 110, 48.5, 13.0850, 80.2101, "sensor"),
    ("TN-CHN-005", "Guindy Industrial Estate", "Greater Chennai Corporation", "170", "E-Waste", 240, 160, 32.0, 13.0067, 80.2206, "manual"),
    ("TN-CHN-006", "Adyar LB Road Junction", "Greater Chennai Corporation", "175", "Sanitary Waste", 180, 95, 76.4, 13.0012, 80.2565, "sensor"),
    ("TN-TBM-007", "Tambaram Railway East Gate", "Tambaram City Municipal Corporation", "28", "Wet Waste", 360, 175, 81.0, 12.9258, 80.1180, "sensor"),
    ("TN-TRY-008", "Chathiram Bus Stand", "Tiruchirappalli City Corporation", "18", "Wet Waste", 400, 210, 88.6, 10.8305, 78.6968, "sensor"),
    ("TN-TRY-009", "Thillai Nagar 11th Cross", "Tiruchirappalli City Corporation", "24", "Dry Waste", 240, 115, 54.0, 10.8242, 78.6819, "sensor"),
    ("TN-TRY-010", "Srirangam Rajagopuram Gate", "Tiruchirappalli City Corporation", "03", "Wet Waste", 360, 185, 82.3, 10.8625, 78.6932, "sensor"),
    ("TN-TRY-011", "Manachanallur Bus Stand", "Manachanallur Town Panchayat", "05", "Wet Waste", 240, 125, 14.5, 10.9035, 78.7048, "manual"),
    ("TN-MDU-012", "Meenakshi Amman East Tower", "Madurai City Corporation", "52", "Wet Waste", 400, 210, 89.4, 9.9195, 78.1217, "sensor"),
    ("TN-MDU-013", "Mattuthavani Bus Terminus", "Madurai City Corporation", "29", "Dry Waste", 360, 150, 72.0, 9.9467, 78.1558, "sensor"),
    ("TN-CBE-014", "Gandhipuram Central Bus Stand", "Coimbatore City Municipal Corporation", "68", "Dry Waste", 360, 155, 85.2, 11.0183, 76.9674, "sensor"),
    ("TN-CBE-015", "RS Puram DB Road", "Coimbatore City Municipal Corporation", "72", "Domestic Hazardous Waste", 180, 105, 41.0, 11.0085, 76.9502, "manual"),
    ("TN-CBE-016", "Ukkadam Perur Market", "Coimbatore City Municipal Corporation", "82", "Wet Waste", 500, 260, 92.1, 10.9902, 76.9614, "sensor"),
    ("TN-POL-017", "Pollachi Gandhi Market", "Pollachi Municipality", "12", "Wet Waste", 300, 160, 16.0, 10.6602, 77.0051, "manual"),
    ("TN-SLM-018", "Salem Five Roads Junction", "Salem City Municipal Corporation", "14", "C&D Waste", 660, 420, 67.5, 11.6716, 78.1418, "manual"),
    ("TN-SLM-019", "Salem Old Bus Stand", "Salem City Municipal Corporation", "14", "Wet Waste", 360, 180, 83.4, 11.6538, 78.1586, "sensor"),
    ("TN-TVL-020", "Palayamkottai Market", "Tirunelveli City Municipal Corporation", "31", "Wet Waste", 360, 180, 78.8, 8.7241, 77.7370, "sensor"),
    ("TN-TVL-021", "Tirunelveli Junction Bus Hub", "Tirunelveli City Municipal Corporation", "31", "Dry Waste", 300, 130, 12.0, 8.7294, 77.7105, "sensor"),
]

DEFAULT_VEHICLES = [
    ("TN-01-G-4821", "Muruganandam S", "+91 98401 22310", "Partitioned Compactor", "Greater Chennai Corporation", 4500, 1420, 4.2, 84, "on_route", "Zone 9 & 10"),
    ("TN-01-G-5190", "Karthik Raja", "+91 98402 44120", "Electric Mini-Tipper", "Greater Chennai Corporation", 1500, 380, 0.0, 92, "available", "Zone 13"),
    ("TN-45-G-2104", "Senthil Kumar", "+91 94431 77890", "Compactor Truck", "Tiruchirappalli City Corporation", 4000, 960, 4.5, 88, "available", "Ariyamangalam"),
    ("TN-58-G-1190", "Pandi Selvam", "+91 94421 55312", "Hydraulic Tipper", "Madurai City Corporation", 3500, 1250, 4.8, 79, "on_route", "Zone 3"),
    ("TN-38-G-3302", "Aravind Krishnan", "+91 98422 61094", "Twin-Bin Compactor", "Coimbatore City Municipal Corporation", 5000, 1600, 4.0, 90, "available", "Central & South"),
    ("TN-30-G-1845", "Elangovan M", "+91 94432 90871", "C&D Dumper", "Salem City Municipal Corporation", 6000, 0, 3.8, 95, "available", "Ammapet"),
    ("TN-72-G-0942", "Subramanian P", "+91 94435 12874", "Light Tipper", "Tirunelveli City Municipal Corporation", 2500, 400, 5.4, 72, "maintenance", "Palayamkottai"),
]


def _ensure_writable_db():
    """On read-only serverless platforms (e.g., Vercel), copy bundled DB to /tmp once."""
    if DB_PATH != Config.SOURCE_DB_PATH and not os.path.exists(DB_PATH):
        db_dir = os.path.dirname(DB_PATH)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
        if os.path.exists(Config.SOURCE_DB_PATH):
            shutil.copy2(Config.SOURCE_DB_PATH, DB_PATH)


def get_db_connection():
    _ensure_writable_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def compute_bin_status(fill_level):
    if fill_level >= 80.0:
        return "full"
    if fill_level >= 60.0:
        return "warning"
    if fill_level <= 18.0:
        return "empty"
    return "normal"


def _ensure_column(cursor, table, column, definition):
    cols = {r["name"] for r in cursor.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in cols:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Check if upgrading from pre-TN schema (US coordinates or missing districts table)
    has_districts = cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='districts'").fetchone()
    legacy_non_tn = False
    if cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='bins'").fetchone():
        sample = cursor.execute("SELECT latitude FROM bins LIMIT 1").fetchone()
        if sample and (sample["latitude"] is None or sample["latitude"] > 15.0 or sample["latitude"] < 7.0):
            legacy_non_tn = True

    if legacy_non_tn and not has_districts:
        # Cleanly replace old non-TN demo records while preserving table upgrade structure
        for tbl in ("predictions", "collections", "fill_history", "bins", "vehicles"):
            cursor.execute(f"DROP TABLE IF EXISTS {tbl}")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS districts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            state TEXT NOT NULL DEFAULT 'Tamil Nadu',
            name TEXT UNIQUE NOT NULL,
            tamil_name TEXT,
            code TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS local_bodies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            district_id INTEGER NOT NULL,
            name TEXT UNIQUE NOT NULL,
            tamil_name TEXT,
            body_type TEXT NOT NULL DEFAULT 'Corporation',
            depot_lat REAL NOT NULL,
            depot_lng REAL NOT NULL,
            depot_name TEXT,
            FOREIGN KEY (district_id) REFERENCES districts(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS wards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            local_body_id INTEGER NOT NULL,
            zone_name TEXT NOT NULL,
            ward_number TEXT NOT NULL,
            ward_name TEXT NOT NULL,
            households INTEGER DEFAULT 2500,
            sanitary_inspector TEXT,
            schedule_shift TEXT DEFAULT '06:00 AM - 10:30 AM',
            segregation_pct REAL DEFAULT 80.0,
            FOREIGN KEY (local_body_id) REFERENCES local_bodies(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bin_code TEXT,
            location TEXT NOT NULL,
            district_id INTEGER,
            local_body_id INTEGER,
            ward_id INTEGER,
            zone TEXT DEFAULT 'Zone 1',
            ward_name TEXT,
            waste_type TEXT DEFAULT 'Wet Waste',
            capacity_liters INTEGER DEFAULT 360,
            capacity_kg REAL DEFAULT 180.0,
            fill_level REAL NOT NULL DEFAULT 0.0,
            status TEXT DEFAULT 'normal',
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            temperature REAL DEFAULT 31.0,
            battery_level INTEGER DEFAULT 94,
            sensor_status TEXT DEFAULT 'online',
            data_source TEXT DEFAULT 'sensor',
            last_collected DATETIME,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    for col, defn in [
        ("district_id", "INTEGER"), ("local_body_id", "INTEGER"), ("ward_id", "INTEGER"),
        ("ward_name", "TEXT"), ("capacity_kg", "REAL DEFAULT 180.0"),
        ("data_source", "TEXT DEFAULT 'sensor'"),
    ]:
        _ensure_column(cursor, "bins", col, defn)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS vehicles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_code TEXT UNIQUE NOT NULL,
            driver_name TEXT NOT NULL,
            driver_phone TEXT,
            vehicle_type TEXT DEFAULT 'Compactor Truck',
            local_body_id INTEGER,
            capacity_kg INTEGER DEFAULT 4000,
            current_load_kg INTEGER DEFAULT 0,
            fuel_efficiency_kmpl REAL DEFAULT 4.5,
            fuel_level INTEGER DEFAULT 85,
            status TEXT DEFAULT 'available',
            zone TEXT DEFAULT 'Citywide',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS collections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bin_id INTEGER NOT NULL,
            vehicle_id INTEGER,
            driver_name TEXT,
            ward_id INTEGER,
            status TEXT DEFAULT 'scheduled',
            fill_at_collection REAL,
            waste_weight_kg REAL DEFAULT 0,
            missed_reason TEXT,
            scheduled_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            completed_at DATETIME,
            notes TEXT,
            FOREIGN KEY (bin_id) REFERENCES bins(id),
            FOREIGN KEY (vehicle_id) REFERENCES vehicles(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS door_to_door_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ward_id INTEGER NOT NULL,
            log_date TEXT NOT NULL,
            households_total INTEGER NOT NULL,
            households_covered INTEGER NOT NULL,
            wet_waste_kg REAL DEFAULT 0,
            dry_waste_kg REAL DEFAULT 0,
            hazardous_kg REAL DEFAULT 0,
            sanitary_kg REAL DEFAULT 0,
            ewaste_kg REAL DEFAULT 0,
            cd_waste_kg REAL DEFAULT 0,
            segregation_compliance_pct REAL DEFAULT 80.0,
            vehicle_code TEXT,
            status TEXT DEFAULT 'completed',
            FOREIGN KEY (ward_id) REFERENCES wards(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_no TEXT UNIQUE NOT NULL,
            citizen_name TEXT NOT NULL,
            citizen_phone TEXT,
            district_id INTEGER,
            local_body_id INTEGER,
            ward_id INTEGER,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            location_detail TEXT,
            status TEXT DEFAULT 'open',
            assigned_to TEXT,
            resolution_notes TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            resolved_at DATETIME
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bin_id INTEGER NOT NULL,
            predicted_overflow INTEGER NOT NULL,
            overflow_probability REAL DEFAULT 0.0,
            predicted_fill_24h REAL DEFAULT 0.0,
            hours_to_full REAL DEFAULT 24.0,
            is_anomaly INTEGER DEFAULT 0,
            anomaly_score REAL DEFAULT 0.0,
            recommended_action TEXT DEFAULT 'Monitor',
            prediction_time DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (bin_id) REFERENCES bins(id)
        )
    """)
    _ensure_column(cursor, "predictions", "is_anomaly", "INTEGER DEFAULT 0")
    _ensure_column(cursor, "predictions", "anomaly_score", "REAL DEFAULT 0.0")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS fill_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bin_id INTEGER NOT NULL,
            fill_level REAL NOT NULL,
            source TEXT DEFAULT 'sensor',
            recorded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (bin_id) REFERENCES bins(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'citizen',
            phone TEXT,
            local_body_id INTEGER,
            status TEXT NOT NULL DEFAULT 'active',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    _ensure_column(cursor, "users", "phone", "TEXT")
    _ensure_column(cursor, "users", "local_body_id", "INTEGER")

    # Performance Indexes
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_bins_district ON bins(district_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_bins_ward ON bins(ward_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_collections_status ON collections(status)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_complaints_status ON complaints(status)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_d2d_date ON door_to_door_logs(log_date)")

    conn.commit()
    _seed_tn_data(conn)
    conn.close()


def _seed_tn_data(conn):
    cursor = conn.cursor()

    # 1. Districts
    if cursor.execute("SELECT COUNT(*) FROM districts").fetchone()[0] == 0:
        cursor.executemany(
            "INSERT INTO districts (state, name, tamil_name, code) VALUES (?, ?, ?, ?)",
            DEFAULT_DISTRICTS,
        )
    dist_map = {r["name"]: r["id"] for r in cursor.execute("SELECT id, name FROM districts").fetchall()}

    # 2. Local Bodies
    if cursor.execute("SELECT COUNT(*) FROM local_bodies").fetchone()[0] == 0:
        for d_name, lb_name, ta_name, btype, lat, lng, depot in DEFAULT_LOCAL_BODIES:
            cursor.execute(
                """INSERT INTO local_bodies (district_id, name, tamil_name, body_type, depot_lat, depot_lng, depot_name)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (dist_map[d_name], lb_name, ta_name, btype, lat, lng, depot),
            )
    lb_rows = cursor.execute("SELECT * FROM local_bodies").fetchall()
    lb_map = {r["name"]: dict(r) for r in lb_rows}

    # 3. Wards
    if cursor.execute("SELECT COUNT(*) FROM wards").fetchone()[0] == 0:
        for lb_name, zone_name, wnum, wname, hh, insp, shift, seg in DEFAULT_WARDS:
            cursor.execute(
                """INSERT INTO wards (local_body_id, zone_name, ward_number, ward_name, households,
                   sanitary_inspector, schedule_shift, segregation_pct)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (lb_map[lb_name]["id"], zone_name, wnum, wname, hh, insp, shift, seg),
            )
    ward_rows = cursor.execute("""
        SELECT w.*, lb.district_id, lb.name AS lb_name
        FROM wards w JOIN local_bodies lb ON w.local_body_id = lb.id
    """).fetchall()
    ward_lookup = {(r["lb_name"], r["ward_number"]): dict(r) for r in ward_rows}

    # 4. Users (4 roles: admin, staff, driver, citizen)
    chennai_lb = lb_map["Greater Chennai Corporation"]["id"]
    seed_users = [
        ("Dr. Arulmozhi V", "admin@tnwaste.gov.in", generate_password_hash("admin123"), "admin", "+91 94440 10001", chennai_lb),
        ("K. Meenakshi (SI)", "staff@tnwaste.gov.in", generate_password_hash("staff123"), "staff", "+91 94440 20002", chennai_lb),
        ("Muruganandam S", "driver@tnwaste.gov.in", generate_password_hash("driver123"), "driver", "+91 98401 22310", chennai_lb),
        ("Priyadharshini R", "citizen@tnwaste.gov.in", generate_password_hash("citizen123"), "citizen", "+91 98405 77112", chennai_lb),
    ]
    for uname, uemail, upw, urole, uphone, ulb in seed_users:
        if not cursor.execute("SELECT 1 FROM users WHERE LOWER(email) = LOWER(?)", (uemail,)).fetchone():
            cursor.execute(
                "INSERT INTO users (name, email, password_hash, role, phone, local_body_id, status) VALUES (?, ?, ?, ?, ?, ?, 'active')",
                (uname, uemail, upw, urole, uphone, ulb),
            )

    # 5. Bins
    if cursor.execute("SELECT COUNT(*) FROM bins").fetchone()[0] == 0:
        for code, loc, lb_name, wnum, wtype, cap_l, cap_kg, fill, lat, lng, src in DEFAULT_TN_BINS:
            w = ward_lookup[(lb_name, wnum)]
            last_col = (datetime.now() - timedelta(hours=random.randint(6, 32))).strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute(
                """INSERT INTO bins (bin_code, location, district_id, local_body_id, ward_id,
                   zone, ward_name, waste_type, capacity_liters, capacity_kg, fill_level, status,
                   latitude, longitude, temperature, battery_level, sensor_status, data_source, last_collected)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'online', ?, ?)""",
                (code, loc, w["district_id"], w["local_body_id"], w["id"], w["zone_name"],
                 f"Ward {w['ward_number']} - {w['ward_name']}", wtype, cap_l, cap_kg, fill,
                 compute_bin_status(fill), lat, lng, round(random.uniform(28.5, 35.2), 1),
                 random.randint(78, 100), src, last_col),
            )
            bid = cursor.lastrowid
            cursor.execute("INSERT INTO fill_history (bin_id, fill_level, source) VALUES (?, ?, ?)", (bid, fill, src))

    # 6. Vehicles
    if cursor.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0] == 0:
        for vcode, drv, phone, vtype, lb_name, cap_kg, load_kg, kmpl, fuel, status, zone in DEFAULT_VEHICLES:
            cursor.execute(
                """INSERT INTO vehicles (vehicle_code, driver_name, driver_phone, vehicle_type,
                   local_body_id, capacity_kg, current_load_kg, fuel_efficiency_kmpl, fuel_level, status, zone)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (vcode, drv, phone, vtype, lb_map[lb_name]["id"], cap_kg, load_kg, kmpl, fuel, status, zone),
            )

    # 7. Collections (completed 14-day history + pending/missed tasks)
    if cursor.execute("SELECT COUNT(*) FROM collections").fetchone()[0] == 0:
        bins = cursor.execute("SELECT id, ward_id, location, fill_level, capacity_kg FROM bins ORDER BY id").fetchall()
        vehicles = cursor.execute("SELECT id, driver_name FROM vehicles ORDER BY id").fetchall()
        now = datetime.now()
        for days_ago in range(13, -1, -1):
            pickups = 4 if days_ago > 0 else 3
            for i in range(pickups):
                b = bins[(days_ago * 3 + i * 5) % len(bins)]
                v = vehicles[(days_ago + i) % len(vehicles)]
                ts = (now - timedelta(days=days_ago, hours=random.randint(1, 5))).strftime("%Y-%m-%d %H:%M:%S")
                wt = round(b["capacity_kg"] * random.uniform(0.68, 0.94), 1)
                cursor.execute(
                    """INSERT INTO collections (bin_id, vehicle_id, driver_name, ward_id, status,
                       fill_at_collection, waste_weight_kg, scheduled_at, completed_at, notes)
                       VALUES (?, ?, ?, ?, 'completed', ?, ?, ?, ?, ?)""",
                    (b["id"], v["id"], v["driver_name"], b["ward_id"],
                     round(random.uniform(76.0, 95.0), 1), wt, ts, ts,
                     f"Ward morning collection - {b['location']}"),
                )

        # Scheduled / In-Progress / Missed pickups
        high_bins = [b for b in bins if b["fill_level"] >= 75.0]
        for idx, b in enumerate(high_bins[:5]):
            v = vehicles[idx % len(vehicles)]
            st = "in_progress" if idx == 0 else ("missed" if idx == 4 else "scheduled")
            reason = "Heavy traffic congestion near market entrance" if st == "missed" else None
            cursor.execute(
                """INSERT INTO collections (bin_id, vehicle_id, driver_name, ward_id, status,
                   fill_at_collection, waste_weight_kg, missed_reason, notes)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (b["id"], v["id"], v["driver_name"], b["ward_id"], st,
                 b["fill_level"], round(b["capacity_kg"] * b["fill_level"] / 100.0, 1),
                 reason, "Threshold priority pickup"),
            )

    # 8. Door-to-Door Logs (last 7 days across key wards)
    if cursor.execute("SELECT COUNT(*) FROM door_to_door_logs").fetchone()[0] == 0:
        today = datetime.now().date()
        for w in [dict(r) for r in ward_rows[:8]]:
            for d_off in range(6, -1, -1):
                ldate = (today - timedelta(days=d_off)).strftime("%Y-%m-%d")
                covered = int(w["households"] * random.uniform(0.84, 0.97))
                wet = round(covered * random.uniform(0.65, 0.85), 1)
                dry = round(covered * random.uniform(0.28, 0.42), 1)
                haz = round(covered * random.uniform(0.02, 0.05), 1)
                san = round(covered * random.uniform(0.03, 0.06), 1)
                ew = round(covered * random.uniform(0.01, 0.03), 1)
                cd = round(covered * random.uniform(0.04, 0.12), 1)
                cursor.execute(
                    """INSERT INTO door_to_door_logs (ward_id, log_date, households_total, households_covered,
                       wet_waste_kg, dry_waste_kg, hazardous_kg, sanitary_kg, ewaste_kg, cd_waste_kg,
                       segregation_compliance_pct, vehicle_code, status)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'completed')""",
                    (w["id"], ldate, w["households"], covered, wet, dry, haz, san, ew, cd,
                     round(w["segregation_pct"] + random.uniform(-2.5, 2.5), 1),
                     DEFAULT_VEHICLES[w["id"] % len(DEFAULT_VEHICLES)][0]),
                )

    # 9. Citizen Complaints
    if cursor.execute("SELECT COUNT(*) FROM complaints").fetchone()[0] == 0:
        sample_complaints = [
            ("CMP-TN-2026-001", "R. Muthukumar", "+91 98401 66712", "Chennai", "Greater Chennai Corporation", "127", "Overflowing Bin", "Wet waste bin near Koyambedu Gate 2 is overflowing since morning.", "Koyambedu Wholesale Market Gate 2", "assigned", "K. Meenakshi (SI)", None),
            ("CMP-TN-2026-002", "S. Ananthi", "+91 94431 22190", "Tiruchirappalli", "Tiruchirappalli City Corporation", "18", "Missed Door-to-Door Pickup", "Battery-operated cart did not cover 4th Cross Street today.", "Chathiram 4th Cross", "open", None, None),
            ("CMP-TN-2026-003", "V. Balasubramanian", "+91 98422 99401", "Coimbatore", "Coimbatore City Municipal Corporation", "82", "Unsegregated Dumping", "Mixed commercial dry and wet waste dumped beside market bin.", "Ukkadam Perur Road", "in_progress", "M. Saravanan", "Special squad dispatched for clearance."),
            ("CMP-TN-2026-004", "K. Divya", "+91 94421 88743", "Madurai", "Madurai City Corporation", "52", "Sanitary & E-Waste Drop", "Requesting separate sanitary & e-waste collection box in Ward 52.", "East Chithirai Street", "resolved", "B. Pandian", "Dedicated domestic hazardous & sanitary bin installed."),
        ]
        for tno, cname, cph, dname, lbname, wnum, cat, desc, locdet, st, assg, resnote in sample_complaints:
            w = ward_lookup[(lbname, wnum)]
            res_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S") if st == "resolved" else None
            cursor.execute(
                """INSERT INTO complaints (ticket_no, citizen_name, citizen_phone, district_id, local_body_id,
                   ward_id, category, description, location_detail, status, assigned_to, resolution_notes, resolved_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (tno, cname, cph, dist_map[dname], lb_map[lbname]["id"], w["id"], cat, desc, locdet, st, assg, resnote, res_at),
            )

    conn.commit()


# ====================
# LOCATION HIERARCHY QUERIES
# ====================

def get_districts():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM districts ORDER BY name").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_district(name, tamil_name="", code=""):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO districts (state, name, tamil_name, code) VALUES ('Tamil Nadu', ?, ?, ?)",
        (name, tamil_name, code),
    )
    did = cursor.lastrowid
    conn.commit()
    conn.close()
    return did


def get_local_bodies(district_id=None):
    conn = get_db_connection()
    if district_id:
        rows = conn.execute(
            """SELECT lb.*, d.name AS district_name FROM local_bodies lb
               JOIN districts d ON lb.district_id = d.id WHERE lb.district_id = ? ORDER BY lb.name""",
            (district_id,),
        ).fetchall()
    else:
        rows = conn.execute(
            """SELECT lb.*, d.name AS district_name FROM local_bodies lb
               JOIN districts d ON lb.district_id = d.id ORDER BY d.name, lb.name"""
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_local_body(district_id, name, body_type, depot_lat, depot_lng, tamil_name="", depot_name="Municipal SWM Depot"):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO local_bodies (district_id, name, tamil_name, body_type, depot_lat, depot_lng, depot_name)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (int(district_id), name, tamil_name, body_type, float(depot_lat), float(depot_lng), depot_name),
    )
    lbid = cursor.lastrowid
    conn.commit()
    conn.close()
    return lbid


def get_wards(local_body_id=None, district_id=None):
    conn = get_db_connection()
    sql = """
        SELECT w.*, lb.name AS local_body_name, lb.body_type, lb.district_id, d.name AS district_name
        FROM wards w
        JOIN local_bodies lb ON w.local_body_id = lb.id
        JOIN districts d ON lb.district_id = d.id
        WHERE 1=1
    """
    params = []
    if local_body_id:
        sql += " AND w.local_body_id = ?"
        params.append(int(local_body_id))
    if district_id:
        sql += " AND lb.district_id = ?"
        params.append(int(district_id))
    sql += " ORDER BY d.name, lb.name, CAST(w.ward_number AS INTEGER), w.ward_number"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_ward(local_body_id, zone_name, ward_number, ward_name, households=2500, sanitary_inspector="", schedule_shift="06:00 AM - 10:30 AM"):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO wards (local_body_id, zone_name, ward_number, ward_name, households, sanitary_inspector, schedule_shift)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (int(local_body_id), zone_name, str(ward_number), ward_name, int(households), sanitary_inspector, schedule_shift),
    )
    wid = cursor.lastrowid
    conn.commit()
    conn.close()
    return wid


# ====================
# BINS CRUD
# ====================

def get_all_bins(district_id=None, local_body_id=None, ward_id=None):
    conn = get_db_connection()
    sql = """
        SELECT b.*, d.name AS district_name, lb.name AS local_body_name, lb.body_type
        FROM bins b
        LEFT JOIN districts d ON b.district_id = d.id
        LEFT JOIN local_bodies lb ON b.local_body_id = lb.id
        WHERE 1=1
    """
    params = []
    if district_id:
        sql += " AND b.district_id = ?"
        params.append(int(district_id))
    if local_body_id:
        sql += " AND b.local_body_id = ?"
        params.append(int(local_body_id))
    if ward_id:
        sql += " AND b.ward_id = ?"
        params.append(int(ward_id))
    sql += " ORDER BY b.id ASC"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_bin(bin_id):
    conn = get_db_connection()
    row = conn.execute("""
        SELECT b.*, d.name AS district_name, lb.name AS local_body_name, lb.body_type
        FROM bins b
        LEFT JOIN districts d ON b.district_id = d.id
        LEFT JOIN local_bodies lb ON b.local_body_id = lb.id
        WHERE b.id = ?
    """, (bin_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def insert_bin(location, fill_level, waste_type="Wet Waste", capacity_liters=360,
               latitude=13.0827, longitude=80.2707, district_id=1, local_body_id=1,
               ward_id=1, zone="Zone 1", ward_name="Ward 1", data_source="manual"):
    conn = get_db_connection()
    cursor = conn.cursor()
    fill_val = max(0.0, min(100.0, float(fill_level)))
    cap_l = int(capacity_liters)
    cap_kg = round(cap_l * 0.5, 1)
    next_num = cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM bins").fetchone()[0]
    bin_code = f"TN-BIN-{next_num:03d}"

    if ward_id:
        w = cursor.execute(
            "SELECT w.*, lb.district_id FROM wards w JOIN local_bodies lb ON w.local_body_id=lb.id WHERE w.id=?",
            (int(ward_id),),
        ).fetchone()
        if w:
            district_id = w["district_id"]
            local_body_id = w["local_body_id"]
            zone = w["zone_name"]
            ward_name = f"Ward {w['ward_number']} - {w['ward_name']}"

    cursor.execute(
        """INSERT INTO bins (bin_code, location, district_id, local_body_id, ward_id, zone, ward_name,
           waste_type, capacity_liters, capacity_kg, fill_level, status, latitude, longitude,
           temperature, battery_level, sensor_status, data_source)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 31.2, 96, 'online', ?)""",
        (bin_code, location, district_id, local_body_id, ward_id, zone, ward_name,
         waste_type, cap_l, cap_kg, fill_val, compute_bin_status(fill_val),
         float(latitude), float(longitude), data_source),
    )
    bin_id = cursor.lastrowid
    cursor.execute("INSERT INTO fill_history (bin_id, fill_level, source) VALUES (?, ?, ?)", (bin_id, fill_val, data_source))
    conn.commit()
    conn.close()
    return bin_id


def update_bin(bin_id, fill_level, **kwargs):
    conn = get_db_connection()
    cursor = conn.cursor()
    existing = cursor.execute("SELECT * FROM bins WHERE id = ?", (bin_id,)).fetchone()
    if not existing:
        conn.close()
        return False

    fill_val = max(0.0, min(100.0, float(fill_level)))
    status = kwargs.get("status") or compute_bin_status(fill_val)
    source = kwargs.get("data_source", existing["data_source"])
    last_collected = existing["last_collected"]
    if fill_val <= 10.0 and existing["fill_level"] > 20.0:
        last_collected = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute(
        """UPDATE bins SET location=?, zone=?, ward_name=?, waste_type=?, capacity_liters=?, capacity_kg=?,
           fill_level=?, status=?, latitude=?, longitude=?, sensor_status=?, data_source=?,
           last_collected=?, timestamp=CURRENT_TIMESTAMP WHERE id=?""",
        (
            kwargs.get("location", existing["location"]),
            kwargs.get("zone", existing["zone"]),
            kwargs.get("ward_name", existing["ward_name"]),
            kwargs.get("waste_type", existing["waste_type"]),
            int(kwargs.get("capacity_liters", existing["capacity_liters"])),
            float(kwargs.get("capacity_kg", existing["capacity_kg"])),
            fill_val, status,
            float(kwargs.get("latitude", existing["latitude"])),
            float(kwargs.get("longitude", existing["longitude"])),
            kwargs.get("sensor_status", existing["sensor_status"]),
            source, last_collected, bin_id,
        ),
    )
    cursor.execute("INSERT INTO fill_history (bin_id, fill_level, source) VALUES (?, ?, ?)", (bin_id, fill_val, source))
    conn.commit()
    conn.close()
    return True


def delete_bin(bin_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    for tbl in ("predictions", "collections", "fill_history"):
        cursor.execute(f"DELETE FROM {tbl} WHERE bin_id = ?", (bin_id,))
    cursor.execute("DELETE FROM bins WHERE id = ?", (bin_id,))
    ok = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return ok


# ====================
# PREDICTIONS
# ====================

def insert_prediction(bin_id, predicted_overflow, overflow_probability=0.0,
                      predicted_fill_24h=0.0, hours_to_full=24.0, is_anomaly=0,
                      anomaly_score=0.0, recommended_action="Monitor"):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM predictions WHERE bin_id = ?", (bin_id,))
    cursor.execute(
        """INSERT INTO predictions (bin_id, predicted_overflow, overflow_probability,
           predicted_fill_24h, hours_to_full, is_anomaly, anomaly_score, recommended_action)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (bin_id, int(predicted_overflow), round(float(overflow_probability), 3),
         round(float(predicted_fill_24h), 2), round(float(hours_to_full), 1),
         int(is_anomaly), round(float(anomaly_score), 2), recommended_action),
    )
    conn.commit()
    conn.close()


def get_all_predictions():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM predictions ORDER BY bin_id ASC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ====================
# VEHICLES, COLLECTIONS, DOOR-TO-DOOR, COMPLAINTS
# ====================

def get_all_vehicles(local_body_id=None):
    conn = get_db_connection()
    sql = """
        SELECT v.*, lb.name AS local_body_name, d.name AS district_name
        FROM vehicles v
        LEFT JOIN local_bodies lb ON v.local_body_id = lb.id
        LEFT JOIN districts d ON lb.district_id = d.id
    """
    params = []
    if local_body_id:
        sql += " WHERE v.local_body_id = ?"
        params.append(int(local_body_id))
    sql += " ORDER BY v.id ASC"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_vehicle(vehicle_id):
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def insert_vehicle(vehicle_code, driver_name, driver_phone="", vehicle_type="Compactor Truck",
                   local_body_id=1, capacity_kg=4000, fuel_efficiency_kmpl=4.5, zone="Citywide"):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO vehicles (vehicle_code, driver_name, driver_phone, vehicle_type,
           local_body_id, capacity_kg, fuel_efficiency_kmpl, zone)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (vehicle_code, driver_name, driver_phone, vehicle_type, int(local_body_id),
         int(capacity_kg), float(fuel_efficiency_kmpl), zone),
    )
    vid = cursor.lastrowid
    conn.commit()
    conn.close()
    return vid


def get_all_collections():
    conn = get_db_connection()
    rows = conn.execute("""
        SELECT c.*, b.location AS bin_location, b.bin_code, b.zone, b.ward_name,
               b.waste_type, b.fill_level AS current_fill_level,
               v.vehicle_code, d.name AS district_name
        FROM collections c
        LEFT JOIN bins b ON c.bin_id = b.id
        LEFT JOIN vehicles v ON c.vehicle_id = v.id
        LEFT JOIN districts d ON b.district_id = d.id
        ORDER BY CASE c.status WHEN 'missed' THEN 0 WHEN 'in_progress' THEN 1 WHEN 'scheduled' THEN 2 ELSE 3 END,
                 c.scheduled_at DESC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def create_collection(bin_id, vehicle_id=None, driver_name=None, notes="Scheduled collection", status="scheduled"):
    conn = get_db_connection()
    cursor = conn.cursor()
    b = cursor.execute("SELECT * FROM bins WHERE id = ?", (bin_id,)).fetchone()
    if not b:
        conn.close()
        return None
    if vehicle_id and not driver_name:
        v = cursor.execute("SELECT driver_name FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
        if v:
            driver_name = v["driver_name"]
    est_kg = round((b["capacity_kg"] or 180.0) * (b["fill_level"] / 100.0), 1)
    cursor.execute(
        """INSERT INTO collections (bin_id, vehicle_id, driver_name, ward_id, status,
           fill_at_collection, waste_weight_kg, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (bin_id, vehicle_id, driver_name or "Unassigned", b["ward_id"], status, b["fill_level"], est_kg, notes),
    )
    cid = cursor.lastrowid
    conn.commit()
    conn.close()
    return cid


def update_collection_status(collection_id, status, missed_reason=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    col = cursor.execute("SELECT * FROM collections WHERE id = ?", (collection_id,)).fetchone()
    if not col:
        conn.close()
        return False

    completed_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S") if status == "completed" else col["completed_at"]
    cursor.execute(
        "UPDATE collections SET status = ?, completed_at = ?, missed_reason = COALESCE(?, missed_reason) WHERE id = ?",
        (status, completed_at, missed_reason, collection_id),
    )
    if status == "completed":
        cursor.execute(
            """UPDATE bins SET fill_level = 5.0, status = 'empty',
               last_collected = CURRENT_TIMESTAMP, timestamp = CURRENT_TIMESTAMP
               WHERE id = ?""",
            (col["bin_id"],),
        )
        cursor.execute("INSERT INTO fill_history (bin_id, fill_level, source) VALUES (?, 5.0, 'collection')", (col["bin_id"],))
    conn.commit()
    conn.close()
    return True


def get_door_to_door_logs(ward_id=None):
    conn = get_db_connection()
    sql = """
        SELECT l.*, w.ward_number, w.ward_name, w.zone_name, w.schedule_shift,
               lb.name AS local_body_name, d.name AS district_name
        FROM door_to_door_logs l
        JOIN wards w ON l.ward_id = w.id
        JOIN local_bodies lb ON w.local_body_id = lb.id
        JOIN districts d ON lb.district_id = d.id
    """
    params = []
    if ward_id:
        sql += " WHERE l.ward_id = ?"
        params.append(int(ward_id))
    sql += " ORDER BY l.log_date DESC, w.ward_number ASC"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_door_to_door_log(ward_id, households_covered, wet_kg, dry_kg, hazardous_kg=0,
                         sanitary_kg=0, ewaste_kg=0, cd_kg=0, segregation_pct=85.0, vehicle_code=""):
    conn = get_db_connection()
    cursor = conn.cursor()
    w = cursor.execute("SELECT households FROM wards WHERE id = ?", (int(ward_id),)).fetchone()
    if not w:
        conn.close()
        return None
    today_str = datetime.now().strftime("%Y-%m-%d")
    cursor.execute(
        """INSERT INTO door_to_door_logs (ward_id, log_date, households_total, households_covered,
           wet_waste_kg, dry_waste_kg, hazardous_kg, sanitary_kg, ewaste_kg, cd_waste_kg,
           segregation_compliance_pct, vehicle_code, status)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'completed')""",
        (int(ward_id), today_str, w["households"], int(households_covered),
         float(wet_kg), float(dry_kg), float(hazardous_kg), float(sanitary_kg),
         float(ewaste_kg), float(cd_kg), float(segregation_pct), vehicle_code),
    )
    lid = cursor.lastrowid
    conn.commit()
    conn.close()
    return lid


def get_complaints(status=None, district_id=None):
    conn = get_db_connection()
    sql = """
        SELECT c.*, d.name AS district_name, lb.name AS local_body_name,
               w.ward_number, w.ward_name
        FROM complaints c
        LEFT JOIN districts d ON c.district_id = d.id
        LEFT JOIN local_bodies lb ON c.local_body_id = lb.id
        LEFT JOIN wards w ON c.ward_id = w.id
        WHERE 1=1
    """
    params = []
    if status and status != "all":
        sql += " AND c.status = ?"
        params.append(status)
    if district_id:
        sql += " AND c.district_id = ?"
        params.append(int(district_id))
    sql += " ORDER BY c.created_at DESC"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def create_complaint(citizen_name, citizen_phone, category, description, location_detail="",
                     district_id=1, local_body_id=1, ward_id=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    next_id = cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM complaints").fetchone()[0]
    ticket_no = f"CMP-TN-{datetime.now().year}-{next_id:03d}"
    if ward_id:
        w = cursor.execute(
            "SELECT w.local_body_id, lb.district_id FROM wards w JOIN local_bodies lb ON w.local_body_id=lb.id WHERE w.id=?",
            (int(ward_id),),
        ).fetchone()
        if w:
            local_body_id = w["local_body_id"]
            district_id = w["district_id"]

    cursor.execute(
        """INSERT INTO complaints (ticket_no, citizen_name, citizen_phone, district_id, local_body_id,
           ward_id, category, description, location_detail, status)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'open')""",
        (ticket_no, citizen_name, citizen_phone, district_id, local_body_id, ward_id,
         category, description, location_detail),
    )
    cid = cursor.lastrowid
    conn.commit()
    conn.close()
    return {"id": cid, "ticket_no": ticket_no}


def update_complaint(complaint_id, status=None, assigned_to=None, resolution_notes=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    row = cursor.execute("SELECT * FROM complaints WHERE id = ?", (complaint_id,)).fetchone()
    if not row:
        conn.close()
        return False
    new_status = status or row["status"]
    resolved_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S") if new_status == "resolved" else row["resolved_at"]
    cursor.execute(
        """UPDATE complaints SET status = ?, assigned_to = COALESCE(?, assigned_to),
           resolution_notes = COALESCE(?, resolution_notes), resolved_at = ? WHERE id = ?""",
        (new_status, assigned_to, resolution_notes, resolved_at, complaint_id),
    )
    conn.commit()
    conn.close()
    return True


# ====================
# USERS & AUTH
# ====================

def get_user_by_email(email):
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM users WHERE LOWER(email) = LOWER(?)", (email,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_user_by_id(user_id):
    conn = get_db_connection()
    row = conn.execute(
        "SELECT id, name, email, role, phone, local_body_id, status, created_at FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_all_users():
    conn = get_db_connection()
    rows = conn.execute(
        "SELECT id, name, email, role, phone, local_body_id, status, created_at FROM users ORDER BY id ASC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def create_user(name, email, password, role="citizen", phone="", local_body_id=1):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO users (name, email, password_hash, role, phone, local_body_id, status)
           VALUES (?, ?, ?, ?, ?, ?, 'active')""",
        (name, email, generate_password_hash(password), role, phone, local_body_id),
    )
    uid = cursor.lastrowid
    conn.commit()
    conn.close()
    return uid


def update_user_role_status(user_id, role=None, status=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    row = cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not row:
        conn.close()
        return False
    cursor.execute(
        "UPDATE users SET role = ?, status = ? WHERE id = ?",
        (role or row["role"], status or row["status"], user_id),
    )
    conn.commit()
    conn.close()
    return True


def delete_user(user_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
    ok = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return ok


if __name__ == "__main__":
    init_db()
    print(f"Tamil Nadu SWM database initialized at {DB_PATH}")
