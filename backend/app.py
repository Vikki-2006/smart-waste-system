import csv
import io
import os
import random
from datetime import datetime, timedelta
from functools import wraps

from flask import Flask, Response, g, jsonify, request, send_from_directory
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash

try:
    from .config import Config
    from . import database as db
    from . import model
    from . import route_optimizer as router
except ImportError:
    from config import Config
    import database as db
    import model
    import route_optimizer as router

try:
    from flask_cors import CORS
    HAS_FLASK_CORS = True
except ImportError:
    HAS_FLASK_CORS = False

FRONTEND_DIR = Config.FRONTEND_DIR
app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="")
app.config["SECRET_KEY"] = Config.SECRET_KEY
serializer = URLSafeTimedSerializer(app.config["SECRET_KEY"])

if HAS_FLASK_CORS:
    CORS(app)


@app.after_request
def add_cors_headers(response):
    if not HAS_FLASK_CORS:
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
    return response


@app.before_request
def handle_preflight():
    if request.method == "OPTIONS":
        return ("", 204)


def _sync_all_predictions():
    bins = db.get_all_bins()
    for b in bins:
        pred = model.predict_bin_forecast(b)
        db.insert_prediction(
            b["id"],
            pred["predicted_overflow"],
            pred["overflow_probability"],
            pred["predicted_fill_24h"],
            pred["hours_to_full"],
            pred["is_anomaly"],
            pred["anomaly_score"],
            pred["recommended_action"],
        )


with app.app_context():
    db.init_db()
    if not os.path.exists(model.MODEL_JSON_PATH) and os.path.exists(model.DEFAULT_DATA_PATH):
        model.train_model(model.DEFAULT_DATA_PATH)
    _sync_all_predictions()


# ====================
# AUTH & RBAC HELPERS
# ====================

def create_token(user):
    return serializer.dumps({"user_id": user["id"], "role": user["role"]}, salt="tn-swm-auth")


def decode_token(token):
    try:
        data = serializer.loads(token, salt="tn-swm-auth", max_age=60 * 60 * 24 * 7)
        return db.get_user_by_id(data["user_id"])
    except (BadSignature, SignatureExpired, KeyError):
        return None


def get_current_user():
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return decode_token(auth_header.split(" ", 1)[1].strip())
    return None


def require_auth(roles=None):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = get_current_user()
            if not user:
                return jsonify({"error": "Authentication required. Please sign in."}), 401
            if user.get("status") != "active":
                return jsonify({"error": "User account is inactive."}), 403
            if roles and user.get("role") not in roles:
                return jsonify({"error": f"Access denied. Required role: {', '.join(roles)}"}), 403
            g.current_user = user
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def _enrich_bins(bins):
    preds = {p["bin_id"]: p for p in db.get_all_predictions()}
    enriched = []
    for b in bins:
        p = preds.get(b["id"]) or model.predict_bin_forecast(b)
        bc = dict(b)
        bc["predicted_overflow"] = p.get("predicted_overflow", 0)
        bc["overflow_probability"] = p.get("overflow_probability", 0.0)
        bc["predicted_fill_24h"] = p.get("predicted_fill_24h", b["fill_level"])
        bc["hours_to_full"] = p.get("hours_to_full", 24.0)
        bc["is_anomaly"] = p.get("is_anomaly", 0)
        bc["anomaly_score"] = p.get("anomaly_score", 0.0)
        bc["recommended_action"] = p.get("recommended_action", "Monitor")
        enriched.append(bc)
    return enriched


# ====================
# STATIC ROUTES
# ====================

@app.route("/")
def serve_index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/<path:path>")
def serve_static_file(path):
    full_path = os.path.join(FRONTEND_DIR, path)
    if os.path.exists(full_path) and os.path.isfile(full_path):
        return send_from_directory(FRONTEND_DIR, path)
    return jsonify({"error": "Resource not found"}), 404


# ====================
# AUTHENTICATION APIs
# ====================

@app.route("/api/auth/login", methods=["POST"])
def login():
    data = request.json or {}
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""
    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400
    user = db.get_user_by_email(email)
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid email or password"}), 401
    if user["status"] != "active":
        return jsonify({"error": "Account deactivated. Contact Admin."}), 403
    safe_user = {k: v for k, v in user.items() if k != "password_hash"}
    return jsonify({"token": create_token(safe_user), "user": safe_user})


@app.route("/api/auth/register", methods=["POST"])
def register():
    data = request.json or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""
    role = data.get("role", "citizen")
    if role not in ("citizen", "staff", "driver"):
        role = "citizen"
    if not name or not email or len(password) < 6:
        return jsonify({"error": "Name, valid email, and password (min 6 characters) required"}), 400
    if db.get_user_by_email(email):
        return jsonify({"error": "Email is already registered"}), 409

    uid = db.create_user(name, email, password, role=role, phone=data.get("phone", ""))
    user = db.get_user_by_id(uid)
    return jsonify({"token": create_token(user), "user": user}), 201


@app.route("/api/auth/me", methods=["GET"])
@require_auth()
def auth_me():
    return jsonify({"user": g.current_user})


# ====================
# TAMIL NADU LOCATION HIERARCHY APIs
# ====================

@app.route("/api/locations", methods=["GET"])
def get_locations_hierarchy():
    district_id = request.args.get("district_id", type=int)
    local_body_id = request.args.get("local_body_id", type=int)
    return jsonify({
        "state": Config.STATE_NAME,
        "districts": db.get_districts(),
        "local_bodies": db.get_local_bodies(district_id=district_id),
        "wards": db.get_wards(local_body_id=local_body_id, district_id=district_id),
        "waste_categories": db.WASTE_CATEGORIES,
    })


@app.route("/api/locations/districts", methods=["POST"])
@require_auth(roles=["admin"])
def create_district_api():
    data = request.json or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"error": "District name is required"}), 400
    try:
        did = db.add_district(name, data.get("tamil_name", ""), data.get("code", "TN"))
        return jsonify({"message": "District added", "id": did}), 201
    except Exception as exc:
        return jsonify({"error": str(exc)}), 409


@app.route("/api/locations/local-bodies", methods=["POST"])
@require_auth(roles=["admin"])
def create_local_body_api():
    data = request.json or {}
    if not data.get("district_id") or not data.get("name"):
        return jsonify({"error": "district_id and name are required"}), 400
    try:
        lbid = db.add_local_body(
            data["district_id"],
            data["name"].strip(),
            data.get("body_type", "Municipality"),
            data.get("depot_lat", 11.1271),
            data.get("depot_lng", 78.6569),
            data.get("tamil_name", ""),
            data.get("depot_name", "Municipal SWM Depot"),
        )
        return jsonify({"message": "Local body added", "id": lbid}), 201
    except Exception as exc:
        return jsonify({"error": str(exc)}), 409


@app.route("/api/locations/wards", methods=["POST"])
@require_auth(roles=["admin", "staff"])
def create_ward_api():
    data = request.json or {}
    if not data.get("local_body_id") or not data.get("ward_number") or not data.get("ward_name"):
        return jsonify({"error": "local_body_id, ward_number, and ward_name are required"}), 400
    wid = db.add_ward(
        data["local_body_id"],
        data.get("zone_name", "Central Zone"),
        data["ward_number"],
        data["ward_name"].strip(),
        data.get("households", 2500),
        data.get("sanitary_inspector", ""),
        data.get("schedule_shift", "06:00 AM - 10:30 AM"),
    )
    return jsonify({"message": "Ward added", "id": wid}), 201


# ====================
# DASHBOARD & ANALYTICS APIs
# ====================

@app.route("/api/dashboard", methods=["GET"])
def get_dashboard():
    district_id = request.args.get("district_id", type=int)
    local_body_id = request.args.get("local_body_id", type=int)
    period = request.args.get("period", "weekly")

    bins = _enrich_bins(db.get_all_bins(district_id=district_id, local_body_id=local_body_id))
    vehicles = db.get_all_vehicles(local_body_id=local_body_id)
    collections = db.get_all_collections()
    complaints = db.get_complaints(district_id=district_id)
    wards = db.get_wards(local_body_id=local_body_id, district_id=district_id)
    d2d_logs = db.get_door_to_door_logs()

    bin_ids = {b["id"] for b in bins}
    scoped_cols = [c for c in collections if c["bin_id"] in bin_ids] if (district_id or local_body_id) else collections
    completed_cols = [c for c in scoped_cols if c["status"] == "completed"]
    today_str = datetime.now().strftime("%Y-%m-%d")

    today_kg = round(sum(
        float(c.get("waste_weight_kg") or 0)
        for c in completed_cols
        if (c.get("completed_at") or "").startswith(today_str)
    ), 1)
    # Include today's D2D collection weight if available
    today_d2d_kg = round(sum(
        float(l["wet_waste_kg"] + l["dry_waste_kg"] + l["hazardous_kg"] + l["sanitary_kg"] + l["ewaste_kg"] + l["cd_waste_kg"])
        for l in d2d_logs
        if l["log_date"] == today_str
    ), 1)
    waste_today_kg = round(today_kg + (today_d2d_kg if not (district_id or local_body_id) else 0.0), 1)
    total_kg = round(sum(float(c.get("waste_weight_kg") or 0) for c in completed_cols), 1)

    # Period analytics series (daily = 24h blocks, weekly = 7 days, monthly = 4 weeks)
    today_dt = datetime.now().date()
    analytics_series = []
    if period == "daily":
        for blk in range(0, 24, 4):
            lbl = f"{blk:02d}:00"
            kg = round(sum(
                float(c.get("waste_weight_kg") or 0)
                for c in completed_cols
                if (c.get("completed_at") or "").startswith(today_str)
            ) / 6.0 * (1.3 if blk in (8, 16) else 0.7), 1)
            analytics_series.append({"label": lbl, "weight_kg": kg, "weight_tonnes": round(kg / 1000.0, 3)})
    elif period == "monthly":
        for wk in range(3, -1, -1):
            start_d = today_dt - timedelta(days=wk * 7 + 6)
            end_d = today_dt - timedelta(days=wk * 7)
            wk_kg = round(sum(
                float(c.get("waste_weight_kg") or 0)
                for c in completed_cols
                if start_d.strftime("%Y-%m-%d") <= (c.get("completed_at") or "")[:10] <= end_d.strftime("%Y-%m-%d")
            ), 1)
            analytics_series.append({
                "label": f"Week {4 - wk}",
                "weight_kg": wk_kg,
                "weight_tonnes": round(wk_kg / 1000.0, 2),
            })
    else:
        for off in range(6, -1, -1):
            d = today_dt - timedelta(days=off)
            d_str = d.strftime("%Y-%m-%d")
            d_kg = round(sum(
                float(c.get("waste_weight_kg") or 0)
                for c in completed_cols
                if (c.get("completed_at") or "").startswith(d_str)
            ), 1)
            analytics_series.append({
                "label": d.strftime("%d/%m (%a)"),
                "weight_kg": d_kg,
                "weight_tonnes": round(d_kg / 1000.0, 2),
            })

    # Waste segregation breakdown across 6 Indian SWM categories
    seg_totals = {cat: 0.0 for cat in db.WASTE_CATEGORIES}
    for l in d2d_logs:
        seg_totals["Wet Waste"] += float(l["wet_waste_kg"])
        seg_totals["Dry Waste"] += float(l["dry_waste_kg"])
        seg_totals["Domestic Hazardous Waste"] += float(l["hazardous_kg"])
        seg_totals["Sanitary Waste"] += float(l["sanitary_kg"])
        seg_totals["E-Waste"] += float(l["ewaste_kg"])
        seg_totals["C&D Waste"] += float(l["cd_waste_kg"])

    seg_sum = max(1.0, sum(seg_totals.values()))
    segregation_stats = [
        {"category": cat, "weight_kg": round(val, 1), "pct": round((val / seg_sum) * 100.0, 1)}
        for cat, val in seg_totals.items()
    ]

    # Ward-wise statistics
    ward_stats = []
    for w in wards[:10]:
        w_bins = [b for b in bins if b.get("ward_id") == w["id"]]
        avg_f = round(sum(b["fill_level"] for b in w_bins) / len(w_bins), 1) if w_bins else 0.0
        ward_stats.append({
            "ward_id": w["id"],
            "ward_label": f"W-{w['ward_number']} {w['ward_name']}",
            "district_name": w["district_name"],
            "households": w["households"],
            "segregation_pct": w["segregation_pct"],
            "bin_count": len(w_bins),
            "avg_fill": avg_f,
            "schedule_shift": w["schedule_shift"],
        })

    avg_seg = round(sum(w["segregation_pct"] for w in wards) / max(1, len(wards)), 1)

    return jsonify({
        "kpis": {
            "total_bins": len(bins),
            "full_bins": sum(1 for b in bins if b["fill_level"] >= 80.0),
            "warning_bins": sum(1 for b in bins if 60.0 <= b["fill_level"] < 80.0),
            "normal_bins": sum(1 for b in bins if 18.0 < b["fill_level"] < 60.0),
            "empty_bins": sum(1 for b in bins if b["fill_level"] <= 18.0),
            "waste_collected_today_kg": waste_today_kg,
            "waste_collected_today_tonnes": round(waste_today_kg / 1000.0, 2),
            "total_waste_tonnes": round(total_kg / 1000.0, 2),
            "pending_collections": sum(1 for c in scoped_cols if c["status"] in ("scheduled", "in_progress")),
            "missed_collections": sum(1 for c in scoped_cols if c["status"] == "missed"),
            "completed_collections": len(completed_cols),
            "active_vehicles": sum(1 for v in vehicles if v["status"] in ("available", "on_route")),
            "total_vehicles": len(vehicles),
            "predicted_alerts": sum(1 for b in bins if b["predicted_overflow"] == 1),
            "anomalies_count": sum(1 for b in bins if b.get("is_anomaly") == 1),
            "open_complaints": sum(1 for cm in complaints if cm["status"] != "resolved"),
            "avg_segregation_pct": avg_seg,
        },
        "bins": bins,
        "analytics_series": analytics_series,
        "segregation_stats": segregation_stats,
        "ward_stats": ward_stats,
        "ai_overview": {
            "model_info": model.get_model_metrics(),
            "high_risk_bins": sorted(bins, key=lambda x: x["overflow_probability"], reverse=True)[:5],
            "anomalies": [b for b in bins if b.get("is_anomaly") == 1],
        },
    })


# ====================
# BINS APIs (REST + Legacy)
# ====================

@app.route("/get_bins", methods=["GET"])
@app.route("/api/bins", methods=["GET"])
def get_bins():
    district_id = request.args.get("district_id", type=int)
    local_body_id = request.args.get("local_body_id", type=int)
    ward_id = request.args.get("ward_id", type=int)
    bins = _enrich_bins(db.get_all_bins(district_id=district_id, local_body_id=local_body_id, ward_id=ward_id))

    search = (request.args.get("search") or "").strip().lower()
    status_f = (request.args.get("status") or "").strip().lower()
    wtype_f = (request.args.get("waste_type") or "").strip().lower()
    source_f = (request.args.get("data_source") or "").strip().lower()

    if search:
        bins = [
            b for b in bins
            if search in b["location"].lower()
            or search in (b.get("bin_code") or "").lower()
            or search in (b.get("district_name") or "").lower()
            or search in (b.get("ward_name") or "").lower()
        ]
    if status_f and status_f != "all":
        bins = [b for b in bins if (b.get("status") or "").lower() == status_f]
    if wtype_f and wtype_f != "all":
        bins = [b for b in bins if (b.get("waste_type") or "").lower() == wtype_f]
    if source_f and source_f != "all":
        bins = [b for b in bins if (b.get("data_source") or "").lower() == source_f]
    return jsonify(bins)


@app.route("/add_bin", methods=["POST"])
@app.route("/api/bins", methods=["POST"])
def add_bin():
    data = request.json or {}
    if not data.get("location") or data.get("fill_level") is None:
        return jsonify({"error": "Location and fill_level are required"}), 400
    bid = db.insert_bin(
        location=data["location"].strip(),
        fill_level=float(data["fill_level"]),
        waste_type=data.get("waste_type", "Wet Waste"),
        capacity_liters=int(data.get("capacity_liters", 360)),
        latitude=float(data.get("latitude", 13.0827)),
        longitude=float(data.get("longitude", 80.2707)),
        district_id=data.get("district_id", 1),
        local_body_id=data.get("local_body_id", 1),
        ward_id=data.get("ward_id", 1),
        data_source=data.get("data_source", "manual"),
    )
    b = db.get_bin(bid)
    pred = model.predict_bin_forecast(b)
    db.insert_prediction(
        bid, pred["predicted_overflow"], pred["overflow_probability"],
        pred["predicted_fill_24h"], pred["hours_to_full"],
        pred["is_anomaly"], pred["anomaly_score"], pred["recommended_action"],
    )
    return jsonify({"message": "Smart bin added", "bin_id": bid, "bin": _enrich_bins([b])[0]}), 201


@app.route("/api/bins/<int:bin_id>", methods=["PUT"])
def update_bin_rest(bin_id):
    data = request.json or {}
    existing = db.get_bin(bin_id)
    if not existing:
        return jsonify({"error": "Bin not found"}), 404
    db.update_bin(
        bin_id,
        float(data.get("fill_level", existing["fill_level"])),
        location=data.get("location", existing["location"]),
        waste_type=data.get("waste_type", existing["waste_type"]),
        capacity_liters=int(data.get("capacity_liters", existing["capacity_liters"])),
        latitude=float(data.get("latitude", existing["latitude"])),
        longitude=float(data.get("longitude", existing["longitude"])),
        data_source=data.get("data_source", "manual"),
    )
    b = db.get_bin(bin_id)
    pred = model.predict_bin_forecast(b)
    db.insert_prediction(
        bin_id, pred["predicted_overflow"], pred["overflow_probability"],
        pred["predicted_fill_24h"], pred["hours_to_full"],
        pred["is_anomaly"], pred["anomaly_score"], pred["recommended_action"],
    )
    return jsonify({"message": "Bin updated", "bin": _enrich_bins([b])[0]})


@app.route("/api/bins/<int:bin_id>/empty", methods=["POST"])
def empty_bin_rest(bin_id):
    if not db.get_bin(bin_id):
        return jsonify({"error": "Bin not found"}), 404
    db.update_bin(bin_id, 4.0, data_source="manual")
    b = db.get_bin(bin_id)
    pred = model.predict_bin_forecast(b)
    db.insert_prediction(
        bin_id, pred["predicted_overflow"], pred["overflow_probability"],
        pred["predicted_fill_24h"], pred["hours_to_full"],
        pred["is_anomaly"], pred["anomaly_score"], pred["recommended_action"],
    )
    return jsonify({"message": "Bin marked emptied", "bin": _enrich_bins([b])[0]})


@app.route("/api/bins/<int:bin_id>", methods=["DELETE"])
@require_auth(roles=["admin", "staff"])
def delete_bin_rest(bin_id):
    if not db.delete_bin(bin_id):
        return jsonify({"error": "Bin not found"}), 404
    return jsonify({"message": "Bin deleted"})


@app.route("/update_bin", methods=["POST"])
def update_bin_legacy():
    data = request.json or {}
    if "bin_id" not in data or "fill_level" not in data:
        return jsonify({"error": "Missing bin_id or fill_level"}), 400
    bid = int(data["bin_id"])
    fl = float(data["fill_level"])
    if not db.update_bin(bid, fl, data_source=data.get("data_source", "sensor")):
        return jsonify({"error": "Bin not found"}), 404
    b = db.get_bin(bid)
    pred = model.predict_bin_forecast(b)
    db.insert_prediction(
        bid, pred["predicted_overflow"], pred["overflow_probability"],
        pred["predicted_fill_24h"], pred["hours_to_full"],
        pred["is_anomaly"], pred["anomaly_score"], pred["recommended_action"],
    )
    return jsonify({"message": "Bin updated", "prediction": pred["predicted_overflow"], "is_overflow": fl >= 80.0})


@app.route("/api/simulate", methods=["POST"])
def simulate_iot_telemetry():
    """Explicitly run simulated IoT fill updates (tagged data_source='simulated')."""
    bins = db.get_all_bins()
    if not bins:
        return jsonify({"updated": 0})
    chosen = random.sample(bins, min(5, len(bins)))
    active_cols = {c["bin_id"] for c in db.get_all_collections() if c["status"] in ("scheduled", "in_progress")}
    for b in chosen:
        cur = float(b["fill_level"])
        new_fill = round(random.uniform(5.0, 14.0), 1) if cur >= 95.0 else round(min(98.5, cur + random.uniform(5.0, 15.0)), 1)
        db.update_bin(b["id"], new_fill, data_source="simulated")
        ub = db.get_bin(b["id"])
        pred = model.predict_bin_forecast(ub)
        db.insert_prediction(
            b["id"], pred["predicted_overflow"], pred["overflow_probability"],
            pred["predicted_fill_24h"], pred["hours_to_full"],
            pred["is_anomaly"], pred["anomaly_score"], pred["recommended_action"],
        )
        if new_fill >= 80.0 and b["id"] not in active_cols:
            db.create_collection(b["id"], notes="Auto-scheduled via Simulated IoT Alert")
    return jsonify({"message": "Simulated IoT telemetry cycle updated 5 bins (tagged 'simulated')"})


# ====================
# AI PREDICTION CENTER & REPORTS
# ====================

@app.route("/api/predictions", methods=["GET"])
def get_predictions():
    district_id = request.args.get("district_id", type=int)
    bins = db.get_all_bins(district_id=district_id)
    forecasts = [model.predict_bin_forecast(b) for b in bins]
    forecast_7d = model.forecast_waste_generation(bins, days=7)
    collections = db.get_all_collections()
    vehicles = db.get_all_vehicles()
    daily_report = model.generate_ai_report(bins, collections, vehicles, forecasts, period="daily")
    weekly_report = model.generate_ai_report(bins, collections, vehicles, forecasts, period="weekly")

    return jsonify({
        "model": model.get_model_metrics(),
        "bin_forecasts": forecasts,
        "generation_forecast_7d": forecast_7d,
        "anomalies": [f for f in forecasts if f["is_anomaly"] == 1],
        "daily_report": daily_report,
        "weekly_report": weekly_report,
        "summary": {
            "immediate_dispatch": sum(1 for f in forecasts if f["recommended_action"] == "Immediate Dispatch"),
            "schedule_today": sum(1 for f in forecasts if f["recommended_action"] == "Schedule Today"),
            "anomalies_count": sum(1 for f in forecasts if f["is_anomaly"] == 1),
            "avg_24h_fill": round(sum(f["predicted_fill_24h"] for f in forecasts) / max(1, len(forecasts)), 1),
        },
    })


@app.route("/api/predictions/retrain", methods=["POST"])
@require_auth(roles=["admin", "staff"])
def retrain_model_api():
    artifact = model.train_model(model.DEFAULT_DATA_PATH)
    _sync_all_predictions()
    if not artifact:
        return jsonify({"error": "Training dataset missing"}), 400
    return jsonify({"message": "Random Forest & OLS models retrained", "metrics": artifact["metrics"]})


@app.route("/predict_overflow", methods=["POST"])
def predict_overflow_legacy():
    data = request.json or {}
    if "bin_id" not in data or "fill_level" not in data:
        return jsonify({"error": "Missing bin_id or fill_level"}), 400
    b = db.get_bin(int(data["bin_id"])) or {"id": int(data["bin_id"]), "waste_type": "Wet Waste"}
    b["fill_level"] = float(data["fill_level"])
    f = model.predict_bin_forecast(b)
    return jsonify({"bin_id": data["bin_id"], "predicted_overflow": f["predicted_overflow"], "forecast": f})


# ====================
# ROUTE OPTIMIZATION APIs
# ====================

@app.route("/optimize_route", methods=["GET"])
@app.route("/api/routes/optimize", methods=["GET"])
def optimize_route_api():
    district_id = request.args.get("district_id", type=int)
    local_body_id = request.args.get("local_body_id", type=int)
    vehicle_id = request.args.get("vehicle_id", type=int)
    threshold = request.args.get("threshold", default=80.0, type=float)
    include_predicted = request.args.get("include_predicted", "true").lower() == "true"

    bins = _enrich_bins(db.get_all_bins(district_id=district_id, local_body_id=local_body_id))
    if include_predicted:
        targets = [b for b in bins if b["fill_level"] >= threshold or b["predicted_overflow"] == 1]
    else:
        targets = [b for b in bins if b["fill_level"] >= threshold]

    # Pick appropriate depot for selected local body or district
    lbs = db.get_local_bodies(district_id=district_id)
    depot_lb = next((lb for lb in lbs if lb["id"] == local_body_id), None) if local_body_id else (lbs[0] if lbs else None)
    depot = None
    if depot_lb:
        depot = {
            "id": 0,
            "bin_code": "DEPOT",
            "location": depot_lb["depot_name"] or depot_lb["name"],
            "zone": depot_lb["name"],
            "fill_level": 0.0,
            "latitude": depot_lb["depot_lat"],
            "longitude": depot_lb["depot_lng"],
        }

    vehicle = db.get_vehicle(vehicle_id) if vehicle_id else (db.get_all_vehicles()[0] if db.get_all_vehicles() else None)
    res = router.optimize_route(targets, all_bins=bins, depot=depot, vehicle=vehicle, threshold=threshold)
    res["all_bins"] = bins
    return jsonify(res)


@app.route("/api/routes/dispatch", methods=["POST"])
@require_auth(roles=["admin", "staff"])
def dispatch_route_api():
    data = request.json or {}
    bin_ids = data.get("bin_ids") or []
    vehicle_id = data.get("vehicle_id")
    created = []
    for bid in bin_ids:
        if int(bid) == 0:
            continue
        cid = db.create_collection(int(bid), vehicle_id=vehicle_id, notes="Dispatched via Smart Route Optimizer", status="scheduled")
        if cid:
            created.append(cid)
    return jsonify({"message": f"Dispatched {len(created)} stops to fleet schedule", "collection_ids": created}), 201


# ====================
# COLLECTIONS, FLEET & DOOR-TO-DOOR
# ====================

@app.route("/api/vehicles", methods=["GET"])
def list_vehicles():
    return jsonify(db.get_all_vehicles(local_body_id=request.args.get("local_body_id", type=int)))


@app.route("/api/vehicles", methods=["POST"])
@require_auth(roles=["admin", "staff"])
def add_vehicle_api():
    data = request.json or {}
    if not data.get("vehicle_code") or not data.get("driver_name"):
        return jsonify({"error": "vehicle_code and driver_name are required"}), 400
    try:
        vid = db.insert_vehicle(
            data["vehicle_code"].strip(),
            data["driver_name"].strip(),
            data.get("driver_phone", ""),
            data.get("vehicle_type", "Compactor Truck"),
            int(data.get("local_body_id", 1)),
            int(data.get("capacity_kg", 4000)),
            float(data.get("fuel_efficiency_kmpl", 4.5)),
            data.get("zone", "Citywide"),
        )
        return jsonify({"message": "Vehicle added", "id": vid}), 201
    except Exception as exc:
        return jsonify({"error": str(exc)}), 409


@app.route("/api/collections", methods=["GET"])
def list_collections():
    return jsonify(db.get_all_collections())


@app.route("/api/collections", methods=["POST"])
@require_auth(roles=["admin", "staff"])
def create_collection_api():
    data = request.json or {}
    if not data.get("bin_id"):
        return jsonify({"error": "bin_id is required"}), 400
    cid = db.create_collection(
        int(data["bin_id"]),
        vehicle_id=data.get("vehicle_id"),
        driver_name=data.get("driver_name"),
        notes=data.get("notes", "Ward pickup scheduled"),
    )
    if not cid:
        return jsonify({"error": "Bin not found"}), 404
    return jsonify({"message": "Collection scheduled", "id": cid}), 201


@app.route("/api/collections/<int:collection_id>", methods=["PATCH"])
@require_auth(roles=["admin", "staff", "driver"])
def patch_collection_api(collection_id):
    data = request.json or {}
    status = data.get("status")
    if status not in ("scheduled", "in_progress", "completed", "missed"):
        return jsonify({"error": "Invalid status"}), 400
    if not db.update_collection_status(collection_id, status, missed_reason=data.get("missed_reason")):
        return jsonify({"error": "Collection not found"}), 404
    return jsonify({"message": f"Collection marked {status}"})


@app.route("/api/door-to-door", methods=["GET"])
def list_door_to_door():
    return jsonify(db.get_door_to_door_logs(ward_id=request.args.get("ward_id", type=int)))


@app.route("/api/door-to-door", methods=["POST"])
@require_auth(roles=["admin", "staff", "driver"])
def create_door_to_door():
    data = request.json or {}
    if not data.get("ward_id") or data.get("households_covered") is None:
        return jsonify({"error": "ward_id and households_covered are required"}), 400
    lid = db.add_door_to_door_log(
        data["ward_id"],
        data["households_covered"],
        data.get("wet_waste_kg", 0),
        data.get("dry_waste_kg", 0),
        data.get("hazardous_kg", 0),
        data.get("sanitary_kg", 0),
        data.get("ewaste_kg", 0),
        data.get("cd_waste_kg", 0),
        data.get("segregation_compliance_pct", 85.0),
        data.get("vehicle_code", ""),
    )
    if not lid:
        return jsonify({"error": "Ward not found"}), 404
    return jsonify({"message": "Door-to-door log recorded", "id": lid}), 201


# ====================
# CITIZEN COMPLAINTS APIs
# ====================

@app.route("/api/complaints", methods=["GET"])
def list_complaints_api():
    return jsonify(db.get_complaints(
        status=request.args.get("status"),
        district_id=request.args.get("district_id", type=int),
    ))


@app.route("/api/complaints", methods=["POST"])
def submit_complaint_api():
    data = request.json or {}
    name = (data.get("citizen_name") or "").strip()
    desc = (data.get("description") or "").strip()
    cat = (data.get("category") or "Overflowing Bin").strip()
    if not name or not desc:
        return jsonify({"error": "Citizen name and complaint description are required"}), 400
    res = db.create_complaint(
        citizen_name=name,
        citizen_phone=(data.get("citizen_phone") or "").strip(),
        category=cat,
        description=desc,
        location_detail=(data.get("location_detail") or "").strip(),
        district_id=data.get("district_id", 1),
        local_body_id=data.get("local_body_id", 1),
        ward_id=data.get("ward_id"),
    )
    return jsonify({"message": f"Complaint submitted ({res['ticket_no']})", **res}), 201


@app.route("/api/complaints/<int:complaint_id>", methods=["PATCH"])
@require_auth(roles=["admin", "staff"])
def update_complaint_api(complaint_id):
    data = request.json or {}
    status = data.get("status")
    if status and status not in ("open", "assigned", "in_progress", "resolved"):
        return jsonify({"error": "Invalid complaint status"}), 400
    if not db.update_complaint(
        complaint_id,
        status=status,
        assigned_to=data.get("assigned_to"),
        resolution_notes=data.get("resolution_notes"),
    ):
        return jsonify({"error": "Complaint not found"}), 404
    return jsonify({"message": "Complaint updated"})


# ====================
# USER MANAGEMENT & REPORTS (ADMIN)
# ====================

@app.route("/api/users", methods=["GET"])
@require_auth(roles=["admin"])
def list_users_api():
    return jsonify(db.get_all_users())


@app.route("/api/users", methods=["POST"])
@require_auth(roles=["admin"])
def create_user_api():
    data = request.json or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""
    role = data.get("role", "staff")
    if not name or not email or len(password) < 6:
        return jsonify({"error": "Name, email, and password (min 6 chars) required"}), 400
    if db.get_user_by_email(email):
        return jsonify({"error": "Email already exists"}), 409
    uid = db.create_user(name, email, password, role=role, phone=data.get("phone", ""))
    return jsonify({"message": "User created", "user": db.get_user_by_id(uid)}), 201


@app.route("/api/users/<int:user_id>", methods=["PATCH"])
@require_auth(roles=["admin"])
def update_user_api(user_id):
    data = request.json or {}
    if not db.update_user_role_status(user_id, role=data.get("role"), status=data.get("status")):
        return jsonify({"error": "User not found"}), 404
    return jsonify({"message": "User updated", "user": db.get_user_by_id(user_id)})


@app.route("/api/users/<int:user_id>", methods=["DELETE"])
@require_auth(roles=["admin"])
def delete_user_api(user_id):
    if g.current_user["id"] == user_id:
        return jsonify({"error": "Cannot delete active admin session"}), 400
    if not db.delete_user(user_id):
        return jsonify({"error": "User not found"}), 404
    return jsonify({"message": "User deleted"})


@app.route("/api/reports/summary", methods=["GET"])
def reports_summary_api():
    bins = _enrich_bins(db.get_all_bins())
    collections = db.get_all_collections()
    vehicles = db.get_all_vehicles()
    complaints = db.get_complaints()

    by_type = {}
    for b in bins:
        wt = b.get("waste_type") or "Wet Waste"
        by_type.setdefault(wt, {"waste_type": wt, "bins": 0, "total_fill": 0.0})
        by_type[wt]["bins"] += 1
        by_type[wt]["total_fill"] += b["fill_level"]

    waste_breakdown = [
        {"waste_type": v["waste_type"], "bins": v["bins"], "avg_fill": round(v["total_fill"] / v["bins"], 1)}
        for v in by_type.values()
    ]
    completed = [c for c in collections if c["status"] == "completed"]
    total_kg = round(sum(float(c.get("waste_weight_kg") or 0) for c in completed), 1)

    return jsonify({
        "generated_at": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "total_bins": len(bins),
        "total_vehicles": len(vehicles),
        "completed_collections": len(completed),
        "missed_collections": sum(1 for c in collections if c["status"] == "missed"),
        "total_waste_kg": total_kg,
        "total_waste_tonnes": round(total_kg / 1000.0, 2),
        "resolved_complaints": sum(1 for c in complaints if c["status"] == "resolved"),
        "open_complaints": sum(1 for c in complaints if c["status"] != "resolved"),
        "waste_type_breakdown": waste_breakdown,
    })


@app.route("/api/reports/export", methods=["GET"])
def export_csv_report():
    bins = _enrich_bins(db.get_all_bins())
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Bin Code", "District", "Local Body", "Ward", "Location", "Waste Category",
        "Capacity (L)", "Capacity (kg)", "Fill (%)", "Status", "Data Source",
        "AI Overflow Risk", "Overflow Prob", "24h Pred (%)", "Anomaly", "Latitude", "Longitude"
    ])
    for b in bins:
        writer.writerow([
            b.get("bin_code"), b.get("district_name"), b.get("local_body_name"),
            b.get("ward_name"), b["location"], b.get("waste_type"),
            b.get("capacity_liters"), b.get("capacity_kg"), b["fill_level"],
            b.get("status"), b.get("data_source"),
            "HIGH" if b["predicted_overflow"] else "LOW",
            b.get("overflow_probability"), b.get("predicted_fill_24h"),
            "YES" if b.get("is_anomaly") else "NO",
            b.get("latitude"), b.get("longitude"),
        ])
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=tamilnadu_swm_report.csv"},
    )


if __name__ == "__main__":
    app.run(host=Config.HOST, debug=Config.DEBUG, use_reloader=False, port=Config.PORT)
