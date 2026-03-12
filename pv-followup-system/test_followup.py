import httpx, json

BASE = "http://127.0.0.1:8000"

print("=" * 60)
print("  Follow-Up System  End-to-End Test")
print("=" * 60)

# ── Step 1: Login as doctor ──
doctor_token = httpx.post(f"{BASE}/auth/login",
    data={"username": "smith@hospital.com", "password": "password123"}
).json()["access_token"]
doctor_headers = {"Authorization": f"Bearer {doctor_token}"}
print("\n[1] Doctor logged in.")

# ── Step 2: Submit an INCOMPLETE ADR report ──
report_resp = httpx.post(f"{BASE}/report/",
    json={"drug_name": "Metformin", "reaction": "Lactic acidosis", "severity": "Severe", "patient_age": 65},
    headers={**doctor_headers, "Content-Type": "application/json"}
).json()
report_id = report_resp["report_id"]
print(f"\n[2] Incomplete report submitted: {report_id}")
print(f"    Status : {report_resp['status']}")
print(f"    Message: {report_resp['message']}")

# ── Step 3: Register + login as analyst to generate follow-up ──
httpx.post(f"{BASE}/auth/register", json={
    "name": "Analyst Priya", "email": "priya@pv.com",
    "password": "analyst123", "role": "analyst"
})
analyst_token = httpx.post(f"{BASE}/auth/login",
    data={"username": "priya@pv.com", "password": "analyst123"}
).json()["access_token"]
analyst_headers = {"Authorization": f"Bearer {analyst_token}"}
print("\n[3] Analyst logged in.")

# ── Step 4: Generate follow-up ──
fu_resp = httpx.post(f"{BASE}/followups/generate",
    json={"report_id": report_id},
    headers={**analyst_headers, "Content-Type": "application/json"}
).json()
print(f"\n[4] Follow-up generated:")
print(f"    Follow-up ID : {fu_resp.get('followup_id')}")
print(f"    Questions ({len(fu_resp.get('questions', []))}):") 
for q in fu_resp.get("questions", []):
    print(f"      [{q['field']}] {q['question']}")

# ── Step 5: Doctor fetches their follow-ups ──
me_resp = httpx.get(f"{BASE}/auth/me", headers=doctor_headers).json()
doctor_id = me_resp["id"]
my_fus = httpx.get(f"{BASE}/followups/{doctor_id}", headers=doctor_headers).json()
print(f"\n[5] Doctor fetched own follow-ups: {len(my_fus)} found")

# ── Step 6: Doctor submits answers ──
submit_resp = httpx.post(f"{BASE}/followups/submit",
    json={"report_id": report_id, "answers": {
        "dosage": "1000mg twice daily",
        "treatment_duration": "6 months",
        "outcome": "Hospitalised and stable"
    }},
    headers={**doctor_headers, "Content-Type": "application/json"}
).json()
print(f"\n[6] Doctor submitted answers:")
print(json.dumps(submit_resp, indent=2))
