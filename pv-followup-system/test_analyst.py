import httpx, json

BASE = "http://127.0.0.1:8000"

# Login as analyst
token = httpx.post(f"{BASE}/auth/login",
    data={"username": "priya@pv.com", "password": "analyst123"}
).json()["access_token"]
H = {"Authorization": f"Bearer {token}"}

def pretty(title, resp):
    print(f"\n{'='*55}")
    print(f"  {title}")
    print(f"{'='*55}")
    try:
        data = resp.json()
        print(json.dumps(data, indent=2, default=str)[:1200])
    except Exception:
        print(resp.text[:600])

# 1. GET /analyst/signals
r = httpx.get(f"{BASE}/analyst/signals", headers=H)
pretty("GET /analyst/signals", r)

# 1b. Filtered by risk level
r = httpx.get(f"{BASE}/analyst/signals?risk_level=High", headers=H)
pretty("GET /analyst/signals?risk_level=High", r)

# 2. GET /analyst/reports/incomplete
r = httpx.get(f"{BASE}/analyst/reports/incomplete", headers=H)
pretty("GET /analyst/reports/incomplete", r)

# 3. GET /analyst/reports/by-drug
r = httpx.get(f"{BASE}/analyst/reports/by-drug", headers=H)
pretty("GET /analyst/reports/by-drug", r)

# 4. GET /analyst/reports/statistics
r = httpx.get(f"{BASE}/analyst/reports/statistics", headers=H)
pretty("GET /analyst/reports/statistics", r)
