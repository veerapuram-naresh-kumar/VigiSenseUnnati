from app.services.report_checker import check_missing_fields, determine_status, annotate_report

print("=" * 55)
print("  ADR Report Checker Service — Unit Tests")
print("=" * 55)

# Test 1: All fields present → complete
report_complete = {
    "drug_name": "Aspirin",
    "reaction": "Stomach bleeding",
    "severity": "Severe",
    "dosage": "100mg daily",
    "treatment_duration": "14 days",
    "outcome": "Hospitalised and recovered"
}
missing = check_missing_fields(report_complete)
status  = determine_status(report_complete)
print(f"\n[Test 1] All fields present:")
print(f"  Missing: {missing}")
print(f"  Status : {status}")
assert missing == [], f"Expected [], got {missing}"
assert status == "complete"

# Test 2: dosage and outcome missing → incomplete
report_partial = {
    "drug_name": "Ibuprofen",
    "reaction": "Severe rash",
    "severity": "Moderate",
    "dosage": None,
    "treatment_duration": "7 days",
    "outcome": ""
}
missing = check_missing_fields(report_partial)
status  = determine_status(report_partial)
print(f"\n[Test 2] dosage=None, outcome='':")
print(f"  Missing: {missing}")
print(f"  Status : {status}")
assert "dosage" in missing
assert "outcome" in missing
assert status == "incomplete"

# Test 3: annotate_report updates in-place
report_raw = {
    "drug_name": "Metformin",
    "reaction": "Nausea",
    "severity": "Mild",
}
annotated = annotate_report(report_raw)
print(f"\n[Test 3] annotate_report (minimal fields):")
print(f"  Missing: {annotated['missing_fields']}")
print(f"  Status : {annotated['status']}")
assert set(annotated["missing_fields"]) == {"dosage", "treatment_duration", "outcome"}
assert annotated["status"] == "incomplete"

# Test 4: Whitespace-only fields should count as missing
report_ws = {
    "drug_name": "  ",
    "reaction": "Headache",
    "severity": "Mild",
    "dosage": "500mg",
    "treatment_duration": "   ",
    "outcome": "Recovered"
}
missing = check_missing_fields(report_ws)
print(f"\n[Test 4] Whitespace-only fields:")
print(f"  Missing: {missing}")
assert "drug_name" in missing
assert "treatment_duration" in missing

print("\n" + "=" * 55)
print("  All tests passed! ✓")
print("=" * 55)
