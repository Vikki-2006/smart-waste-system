# SmartWaste TN — AI-Powered Smart Waste Management & Route Optimization Platform (Tamil Nadu, India) [![Live Demo](https://img.shields.io/badge/Live%20Demo-Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://smart-waste-system-tau.vercel.app/#dashboard)


A production-oriented Smart City Solid Waste Management (SWM) platform built specifically for **Tamil Nadu Urban Local Bodies** (Corporations, Municipalities, and Town Panchayats), integrating real **Machine Learning (Random Forest, OLS Regression, Z-Score Anomaly Detection)**, **OpenStreetMap + Leaflet** geospatial mapping, **Capacity-Aware Route Optimization**, **Indian SWM Rules 2016 6-stream segregation**, **Door-to-Door tracking**, **Citizen Grievance Portal**, and **English / தமிழ் (Tamil)** localization.

---

## Key Modules & Features

1. **Operations Dashboard**
   - Real-time KPIs: Total Bins, Full & Overflowing Bins, Empty Bins, Waste Collected Today (`kg` & `tonnes`), Pending & Missed Collections, Active Vehicles, AI Overflow & Anomaly Alerts, Open Citizen Complaints.
   - **Daily / Weekly / Monthly** collection analytics & **6-stream Indian Waste Segregation** charts.
   - Ward-wise waste statistics & collection shifts.

2. **Tamil Nadu Jurisdiction Integration**
   - Supports **Chennai, Tiruchirappalli (Trichy), Madurai, Coimbatore, Salem, and Tirunelveli** across **Corporations (மாநகராட்சி), Municipalities (நகராட்சி), and Town Panchayats (பேரூராட்சி)** with real Tamil Nadu GPS coordinates.
   - Administrators can configure additional Districts, Local Bodies, Zones, and Wards.

3. **Indian SWM 6-Category Segregation & Municipal Operations**
   - **Wet Waste (Organic)**, **Dry Waste**, **Domestic Hazardous Waste**, **Sanitary Waste**, **E-Waste**, and **C&D Waste**.
   - **Door-to-Door Collection Tracking**: Household coverage, daily waste weights in kg/tonnes, and segregation compliance %.
   - **Collection & Fleet Management**: TN-registered trucks, driver details, capacity tracking, and missed pickup reason logging.
   - **Citizen Complaints**: Submit grievance tickets (`CMP-TN-YYYY-XXX`) and track municipal staff resolution.

4. **AI Prediction Center (`backend/model.py`)**
   - **Random Forest Classifier** (15 CART Decision Trees trained on 11,520 Tamil Nadu hourly records in `dataset/waste_data.csv` — **98.5% test accuracy**).
   - **OLS Linear Regression** for 7-day waste generation & fleet demand forecasting.
   - **Z-Score Anomaly Detection** (`|z| >= 2.0`) to flag abnormal festival/market generation spikes.
   - Automated **Daily & Weekly AI Intelligence Briefs**.

5. **Capacity-Aware Smart Route Optimization (`backend/route_optimizer.py`)**
   - Considers vehicle payload limits (`kg`), bin fill %, traffic speed profiles, and fuel cost (`₹` INR/L).
   - Uses OpenStreetMap OSRM driving geometry (when online) with seamless fallback to **Dijkstra Shortest Path + 2-Opt TSP** on **Leaflet OpenStreetMap**.

6. **Bilingual & Theme Support**
   - **English / தமிழ் (Tamil)** UI switching, Indian date format (`DD/MM/YYYY`), metric units (`kg`, `tonnes`, `km`, `L`), and `₹` INR fuel costs.
   - **Light (Government Standard)** and **Dark (Command Center)** theme toggle.
   - Clear distinction between **Hardware Sensor**, **Simulated IoT**, and **Manual Entry** readings.

---

## How to Run Locally

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
2. **Optional environment configuration**:
   Copy `.env.example` to `.env` and adjust `SMART_WASTE_SECRET`, `FLASK_PORT`, or `DIESEL_PRICE_INR`.
3. **Start the backend**:
   ```bash
   python backend/app.py
   ```
4. **Open in browser**:
   `http://127.0.0.1:5000`

### Role-Based Demo Accounts
- **Admin**: `admin@tnwaste.gov.in` / `admin123`
- **Municipal Staff**: `staff@tnwaste.gov.in` / `staff123`
- **Driver**: `driver@tnwaste.gov.in` / `driver123`
- **Citizen**: `citizen@tnwaste.gov.in` / `citizen123`
