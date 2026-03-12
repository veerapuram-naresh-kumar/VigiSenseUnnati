"""
Seed 12 identical drug+reaction records into the reports collection,
then trigger signal detection to verify risk level assignment.
"""
import httpx, json

BASE = "http://127.0.0.1:8000"

# Login as doctor
token = httpx.post(f"{BASE}/auth/login",
    data={"username": "smith@hospital.com", "password": "password123"}
).json()["access_token"]
doctor_h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

# Seed 12 Amoxicillin/Severe Rash reports  → should trigger High risk
print("Seeding 12 Amoxicillin + Severe Rash reports...")
for i in range(12):
    httpx.post(f"{BASE}/report/", headers=doctor_h, json={
        "drug_name": "Amoxicillin",
        "reaction":  "Severe Rash",
        "severity":  "Severe",
        "patient_age": 30 + i,
        "dosage": "500mg",
        "treatment_duration": "7 days",
        "outcome": "Recovered"
    })

# Seed 6 Ibuprofen/Nausea reports → should trigger Medium risk
print("Seeding 6 Ibuprofen + Nausea reports...")
for i in range(6):
    httpx.post(f"{BASE}/report/", headers=doctor_h, json={
        "drug_name": "Ibuprofen",
        "reaction":  "Nausea",
        "severity":  "Mild",
        "patient_age": 25 + i
    })

# Seed 2 Aspirin/Headache reports → should trigger Low risk
print("Seeding 2 Aspirin + Headache reports...")
for i in range(2):
    httpx.post(f"{BASE}/report/", headers=doctor_h, json={
        "drug_name": "Aspirin",
        "reaction":  "Headache",
        "severity":  "Mild",
        "patient_age": 40 + i
    })

# Login as analyst and trigger signal detection
analyst_token = httpx.post(f"{BASE}/auth/login",
    data={"username": "priya@pv.com", "password": "analyst123"}
).json()["access_token"]
analyst_h = {"Authorization": f"Bearer {analyst_token}", "Content-Type": "application/json"}

print("\nRunning signal detection...")
signals = httpx.post(f"{BASE}/signals/detect", headers=analyst_h).json()

print(f"\nDetected {len(signals)} signal(s):\n")
for s in sorted(signals, key=lambda x: x.get("cases", 0), reverse=True):
    print(f"  Drug     : {s.get('drug')}")
    print(f"  Reaction : {s.get('reaction')}")
    print(f"  Cases    : {s.get('cases')}")
    print(f"  Risk     : {s.get('risk_level')}")
    print()
