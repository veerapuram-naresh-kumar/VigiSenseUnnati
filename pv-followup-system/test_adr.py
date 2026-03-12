import httpx, json

TOKEN_URL = "http://127.0.0.1:8000/auth/login"
REPORT_URL = "http://127.0.0.1:8000/report/"

# Step 1: Login
login_resp = httpx.post(TOKEN_URL, data={"username": "smith@hospital.com", "password": "password123"})
token = login_resp.json()["access_token"]
print(f"Token: {token[:50]}...")

headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

# Step 2: Submit INCOMPLETE report (missing dosage, treatment_duration, outcome)
incomplete_payload = {
    "drug_name": "Ibuprofen",
    "reaction": "Severe rash and itching",
    "severity": "Severe",
    "patient_age": 55
}
r1 = httpx.post(REPORT_URL, json=incomplete_payload, headers=headers)
print("\n--- INCOMPLETE Report ---")
print(json.dumps(r1.json(), indent=2))

# Step 3: Submit COMPLETE report (all fields filled)
complete_payload = {
    "drug_name": "Amoxicillin",
    "reaction": "Mild nausea and headache",
    "severity": "Mild",
    "patient_age": 32,
    "dosage": "500mg twice daily",
    "treatment_duration": "7 days",
    "outcome": "Recovered fully after stopping medication"
}
r2 = httpx.post(REPORT_URL, json=complete_payload, headers=headers)
print("\n--- COMPLETE Report ---")
print(json.dumps(r2.json(), indent=2))

# Step 4: Test unauthorized access (no token)
r3 = httpx.post(REPORT_URL, json=incomplete_payload)
print("\n--- Unauthorized (no token) ---")
print(json.dumps(r3.json(), indent=2))
