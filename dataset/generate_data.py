import csv
import math
import os
import random
from datetime import datetime, timedelta

# Real Tamil Nadu Urban Local Body locations with genuine coordinates
TN_SENSOR_NODES = [
    {"bin_id": 1, "location": "T. Nagar Panagal Park", "district": "Chennai", "local_body": "Greater Chennai Corporation", "ward": "Ward 136 - T. Nagar", "waste_type": "Dry Waste", "base_rate": 4.4},
    {"bin_id": 2, "location": "Marina Beach Service Road", "district": "Chennai", "local_body": "Greater Chennai Corporation", "ward": "Ward 119 - Triplicane", "waste_type": "Wet Waste", "base_rate": 4.7},
    {"bin_id": 3, "location": "Koyambedu Wholesale Market", "district": "Chennai", "local_body": "Greater Chennai Corporation", "ward": "Ward 127 - Koyambedu", "waste_type": "Wet Waste", "base_rate": 5.3},
    {"bin_id": 4, "location": "Anna Nagar Tower Park", "district": "Chennai", "local_body": "Greater Chennai Corporation", "ward": "Ward 102 - Anna Nagar", "waste_type": "Dry Waste", "base_rate": 3.5},
    {"bin_id": 5, "location": "Guindy Industrial Estate", "district": "Chennai", "local_body": "Greater Chennai Corporation", "ward": "Ward 170 - Guindy", "waste_type": "E-Waste", "base_rate": 2.8},
    {"bin_id": 6, "location": "Adyar LB Road Junction", "district": "Chennai", "local_body": "Greater Chennai Corporation", "ward": "Ward 175 - Adyar", "waste_type": "Sanitary Waste", "base_rate": 3.2},
    {"bin_id": 7, "location": "Chathiram Bus Stand", "district": "Tiruchirappalli", "local_body": "Tiruchirappalli City Corporation", "ward": "Ward 18 - Chathiram", "waste_type": "Wet Waste", "base_rate": 4.8},
    {"bin_id": 8, "location": "Thillai Nagar Main Road", "district": "Tiruchirappalli", "local_body": "Tiruchirappalli City Corporation", "ward": "Ward 24 - Thillai Nagar", "waste_type": "Dry Waste", "base_rate": 3.6},
    {"bin_id": 9, "location": "Srirangam Rajagopuram Zone", "district": "Tiruchirappalli", "local_body": "Tiruchirappalli City Corporation", "ward": "Ward 03 - Srirangam", "waste_type": "Wet Waste", "base_rate": 4.5},
    {"bin_id": 10, "location": "Meenakshi Amman East Tower", "district": "Madurai", "local_body": "Madurai City Corporation", "ward": "Ward 52 - Town Hall", "waste_type": "Wet Waste", "base_rate": 4.9},
    {"bin_id": 11, "location": "Mattuthavani Bus Terminus", "district": "Madurai", "local_body": "Madurai City Corporation", "ward": "Ward 29 - Mattuthavani", "waste_type": "Dry Waste", "base_rate": 4.6},
    {"bin_id": 12, "location": "Gandhipuram Central Bus Stand", "district": "Coimbatore", "local_body": "Coimbatore City Municipal Corporation", "ward": "Ward 68 - Gandhipuram", "waste_type": "Dry Waste", "base_rate": 4.5},
    {"bin_id": 13, "location": "RS Puram DB Road", "district": "Coimbatore", "local_body": "Coimbatore City Municipal Corporation", "ward": "Ward 72 - RS Puram", "waste_type": "Domestic Hazardous Waste", "base_rate": 3.1},
    {"bin_id": 14, "location": "Ukkadam Perur Market", "district": "Coimbatore", "local_body": "Coimbatore City Municipal Corporation", "ward": "Ward 82 - Ukkadam", "waste_type": "Wet Waste", "base_rate": 5.1},
    {"bin_id": 15, "location": "Five Roads Junction", "district": "Salem", "local_body": "Salem City Municipal Corporation", "ward": "Ward 14 - Fairlands", "waste_type": "C&D Waste", "base_rate": 3.4},
    {"bin_id": 16, "location": "Palayamkottai Market", "district": "Tirunelveli", "local_body": "Tirunelveli City Municipal Corporation", "ward": "Ward 31 - Palayamkottai", "waste_type": "Wet Waste", "base_rate": 4.2},
]


def generate_waste_data(filename, days=30):
    """Generate realistic 30-day Tamil Nadu hourly bin fill & waste weight dataset."""
    out_dir = os.path.dirname(filename)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    random.seed(42)
    base_time = datetime.now() - timedelta(days=days)
    rows = []

    for node in TN_SENSOR_NODES:
        fill = random.uniform(12.0, 42.0)
        for hour_idx in range(days * 24):
            ts = base_time + timedelta(hours=hour_idx)
            hr = ts.hour
            dow = ts.weekday()

            # Tamil Nadu urban diurnal curve: morning market & evening commercial peak
            diurnal = 0.35 + 1.15 * max(0.0, math.sin((hr - 5) * math.pi / 15))
            weekend_boost = 1.24 if dow >= 5 else 1.0
            # Occasional abnormal festival/market surge (~2% of hours)
            is_anomaly_event = 1 if random.random() < 0.018 else 0
            surge = random.uniform(2.1, 3.0) if is_anomaly_event else 1.0

            hourly_increase = node["base_rate"] * diurnal * weekend_boost * surge * random.uniform(0.7, 1.3)
            fill = min(100.0, fill + hourly_increase)
            waste_kg = round((fill / 100.0) * 145.0, 2)

            # Typical TN municipal morning collection (06:00-10:00) & evening sweep (17:00-20:00)
            collected = 0
            if fill >= 80.0 and hr in (6, 7, 8, 9, 17, 18, 19) and random.random() < 0.78:
                collected = 1
                next_fill = random.uniform(4.0, 10.0)
            else:
                next_fill = fill

            will_overflow = 1 if (fill >= 74.0 or (fill + node["base_rate"] * 5.0) >= 85.0) else 0
            # Realistic Tamil Nadu ambient temperature (26-37C)
            temp_c = round(29.5 + 5.5 * math.sin((hr - 9) * math.pi / 12) + random.uniform(-1.2, 1.2), 1)

            rows.append([
                node["bin_id"],
                node["location"],
                node["district"],
                node["local_body"],
                node["ward"],
                node["waste_type"],
                round(fill, 2),
                round(hourly_increase, 2),
                waste_kg,
                hr,
                dow,
                temp_c,
                collected,
                will_overflow,
                is_anomaly_event,
                ts.strftime("%Y-%m-%d %H:%M:%S"),
            ])

            fill = next_fill

    with open(filename, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "bin_id", "location", "district", "local_body", "ward", "waste_type",
            "fill_level", "fill_rate_per_hr", "waste_kg", "hour", "day_of_week",
            "temperature", "collected", "will_overflow", "is_anomaly", "timestamp"
        ])
        writer.writerows(rows)

    print(f"Generated {len(rows)} Tamil Nadu records in {filename}")
    return len(rows)


if __name__ == "__main__":
    script_dir = os.path.dirname(os.path.abspath(__file__))
    generate_waste_data(os.path.join(script_dir, "waste_data.csv"), days=30)
