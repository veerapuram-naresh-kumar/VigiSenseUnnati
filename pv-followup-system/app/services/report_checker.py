"""
Service module for detecting missing fields in ADR (Adverse Drug Reaction) reports.
Used to automatically determine report completeness status.
"""

from typing import Optional

# Fields that are required for a report to be marked COMPLETE
REQUIRED_FIELDS = [
    "drug_name",
    "reaction",
    "severity",
    "dosage",
    "treatment_duration",
    "outcome",
]

COMPLETE_STATUS = "complete"
INCOMPLETE_STATUS = "incomplete"


def detect_missing_fields(report: dict) -> list[str]:
    """
    Check which required fields are missing or empty in a given ADR report.

    Args:
        report (dict): A dictionary representing the ADR report document.

    Returns:
        list[str]: A list of field names that are missing or empty.

    Example:
        >>> report = {"drug_name": "Ibuprofen", "reaction": "Rash", "severity": "Mild"}
        >>> detect_missing_fields(report)
        ["dosage", "treatment_duration", "outcome"]
    """
    missing = []
    for field in REQUIRED_FIELDS:
        value = report.get(field)
        # Treat None, empty string, and whitespace-only strings as missing
        if value is None or (isinstance(value, str) and not value.strip()):
            missing.append(field)
    return missing


def determine_status(report: dict) -> str:
    """
    Determine whether an ADR report is complete or incomplete.

    Args:
        report (dict): A dictionary representing the ADR report document.

    Returns:
        str: "complete" if all required fields are present, "incomplete" otherwise.
    """
    missing = detect_missing_fields(report)
    return COMPLETE_STATUS if not missing else INCOMPLETE_STATUS


def annotate_report(report: dict) -> dict:
    """
    Annotate a report dictionary in-place with its missing fields and status.

    Args:
        report (dict): A dictionary representing the ADR report document.

    Returns:
        dict: The same report, updated with 'missing_fields' and 'status' keys.

    Example:
        >>> report = {"drug_name": "Ibuprofen", "reaction": "Rash", "severity": "Mild",
        ...           "dosage": None, "treatment_duration": "", "outcome": None}
        >>> annotate_report(report)
        {
            ...,
            "missing_fields": ["dosage", "treatment_duration", "outcome"],
            "status": "incomplete"
        }
    """
    missing = detect_missing_fields(report)
    report["missing_fields"] = missing
    report["status"] = COMPLETE_STATUS if not missing else INCOMPLETE_STATUS
    return report
