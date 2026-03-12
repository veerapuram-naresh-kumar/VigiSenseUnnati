"""
spaCy NLP Text Analysis Service for VigiSense.

Analyses free-text ADR report descriptions to extract:
- Drug names (detected as CHEMICAL / PRODUCT entities)
- Medical reactions/symptoms (using rule-based matching + NER)
- Severity indicators (keyword-based classification)
- Timeline mentions (DATE / TIME entities)
"""

import spacy
from spacy.matcher import PhraseMatcher
import re

# Load the small English model (downloaded via: python -m spacy download en_core_web_sm)
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    raise RuntimeError(
        "spaCy model 'en_core_web_sm' not found. "
        "Run: python -m spacy download en_core_web_sm"
    )

# ── Severity keyword maps ──────────────────────────────────────
SEVERITY_KEYWORDS = {
    "Critical": [
        "death", "fatal", "life-threatening", "hospitalized", "hospitalised",
        "icu", "intensive care", "cardiac arrest", "anaphylaxis", "coma"
    ],
    "Severe": [
        "severe", "serious", "significant", "extreme", "dangerous",
        "emergency", "acute", "not breathing", "bleeding heavily"
    ],
    "Moderate": [
        "moderate", "noticeable", "considerable", "persistent",
        "worsening", "recurring", "prolonged"
    ],
    "Mild": [
        "mild", "slight", "minor", "light", "minimal", "manageable",
        "temporary", "brief", "low-grade"
    ],
}

# ── Common known drug names for PhraseMatcher ─────────────────
KNOWN_DRUGS = [
    "ibuprofen", "aspirin", "amoxicillin", "paracetamol", "metformin",
    "atorvastatin", "lisinopril", "omeprazole", "warfarin", "methotrexate",
    "prednisone", "ciprofloxacin", "doxycycline", "hydroxychloroquine",
    "azithromycin", "losartan", "amlodipine", "simvastatin", "gabapentin",
]

# Build a PhraseMatcher for known drug names
drug_matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
drug_patterns = [nlp.make_doc(drug) for drug in KNOWN_DRUGS]
drug_matcher.add("DRUG", drug_patterns)


# ── Public API ─────────────────────────────────────────────────

def extract_severity(text: str) -> str:
    """
    Classify the severity of an ADR description based on keyword matching.
    Returns the highest severity level found, defaults to "Mild".
    """
    text_lower = text.lower()
    for level in ["Critical", "Severe", "Moderate", "Mild"]:
        for keyword in SEVERITY_KEYWORDS[level]:
            if keyword in text_lower:
                return level
    return "Mild"


def extract_drug_names(text: str) -> list[str]:
    """
    Extract drug/medication names from free text using:
    1. PhraseMatcher against a known drug list
    2. spaCy NER labels: CHEMICAL, PRODUCT
    Returns a deduplicated list of drug name candidates.
    """
    doc = nlp(text)
    found = set()

    # Known drug list — highest precision
    matches = drug_matcher(doc)
    for _, start, end in matches:
        found.add(doc[start:end].text.capitalize())

    # spaCy NER fallback — picks up novel/brand names
    for ent in doc.ents:
        if ent.label_ in ("CHEMICAL", "PRODUCT"):
            found.add(ent.text.strip())

    return list(found)


def extract_timeline(text: str) -> str | None:
    """
    Extract any timeline / time reference from the text.
    Uses spaCy DATE and TIME entities; falls back to a regex scan.
    Returns the first found reference as a string, or None.
    """
    doc = nlp(text)

    # NER-based temporal extraction
    for ent in doc.ents:
        if ent.label_ in ("DATE", "TIME"):
            return ent.text

    # Regex fallback for patterns like "2 hours after", "on day 3"
    pattern = re.compile(
        r"\b(\d+\s*(hour|day|week|month|minute)s?\s*(after|before|later|ago)?|"
        r"(immediately|shortly|soon)\s*(after|before)?)\b",
        re.IGNORECASE
    )
    match = pattern.search(text)
    return match.group(0) if match else None


def extract_reactions(text: str) -> list[str]:
    """
    Extract potential reaction/symptom mentions from free text.
    Uses noun chunks filtered by medical keywords.
    Returns a list of candidate symptom phrases.
    """
    doc = nlp(text)

    REACTION_INDICATORS = {
        "pain", "rash", "nausea", "vomiting", "dizziness", "headache",
        "swelling", "itching", "fever", "fatigue", "bleeding", "reaction",
        "allergy", "anaphylaxis", "tremor", "seizure", "cough", "dyspnea",
        "shortness", "breath", "palpitation", "inflammation", "numbness"
    }

    reactions = []
    for chunk in doc.noun_chunks:
        chunk_lower = chunk.text.lower()
        if any(indicator in chunk_lower for indicator in REACTION_INDICATORS):
            reactions.append(chunk.text.strip())

    return list(dict.fromkeys(reactions))  # deduplicate preserving order


def analyse_report_text(text: str) -> dict:
    """
    Full analysis of an ADR free-text description.

    Args:
        text (str): Raw text from the description field of an ADR report.

    Returns:
        dict: Extracted NLP insights — drugs, reactions, severity, timeline.

    Example:
        >>> analyse_report_text(
        ...     "Patient took Ibuprofen 400mg and developed severe rash 2 hours after."
        ... )
        {
            "extracted_drugs":     ["Ibuprofen"],
            "extracted_reactions": ["severe rash"],
            "inferred_severity":   "Severe",
            "extracted_timeline":  "2 hours after",
            "word_count":          12
        }
    """
    return {
        "extracted_drugs":     extract_drug_names(text),
        "extracted_reactions": extract_reactions(text),
        "inferred_severity":   extract_severity(text),
        "extracted_timeline":  extract_timeline(text),
        "word_count":          len(text.split())
    }
