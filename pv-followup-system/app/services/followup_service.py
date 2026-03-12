"""
Service module for generating follow-up questions based on missing fields in ADR reports.
Maps each missing field to a clinically meaningful follow-up question.
"""
import google.generativeai as genai
import json

genai.configure(api_key="AIzaSyBhGsKVJv_NsmEj2O66oV4xftfAYNebPIY")

# Maps each required field name → the follow-up question that should be sent to the doctor
FIELD_QUESTION_MAP: dict[str, str] = {
    "drug_name": "What is the exact name (and brand, if applicable) of the drug that caused the reaction?",
    "reaction": "Please describe the adverse reaction or symptom the patient experienced.",
    "severity": "How would you classify the severity of the reaction? (Mild / Moderate / Severe / Critical)",
    "dosage": "What dosage of the drug was administered to the patient?",
    "treatment_duration": "What was the total duration of treatment before the reaction occurred?",
    "outcome": "What was the clinical outcome for the patient after the adverse event?",
    "patient_age": "What is the age of the patient who experienced the adverse reaction?",
}


def generate_followup_questions(missing_fields: list[str], report_context: dict = None) -> list[dict]:
    """
    Generate a list of follow-up question objects for each missing field using AI if possible, 
    otherwise falls back to a predefined map.
    """
    if not missing_fields:
        return []
        
    try:
        model = genai.GenerativeModel("gemini-1.5-flash")
        
        # Remove _id or non-serializable stuff
        clean_context = {}
        if report_context:
            clean_context = {k: str(v) for k, v in report_context.items() if k != "_id"}
            
        context_str = json.dumps(clean_context, default=str)
        
        prompt = f"""
        You are an expert pharmacovigilance AI assistant. Your task is to generate specific, natural language medical follow-up questions to ask a doctor for an Adverse Drug Reaction (ADR) report.
        
        The following fields are missing from the report: {', '.join(missing_fields)}.
        
        Here is the context of the reported case so far (to help you tailor your questions specifically to this patient and their specific reaction/drug if known):
        {context_str}
        
        For each missing field, generate a clear, professional medical question to ask the reporting doctor to gather the missing information.
        
        Return your answer as a valid JSON array of objects, with each object containing exactly two keys: "field" (which must exactly match the missing field string) and "question" (the generated question).
        Example:
        [
            {{"field": "dosage", "question": "What dosage of the drug was administered?"}}
        ]
        
        Respond ONLY with valid JSON. Do not include markdown formatting or backticks around the json.
        """
        
        result = model.generate_content(prompt)
        text = result.text.strip()
        
        if text.startswith('```json'):
            text = text[7:]
        elif text.startswith('```'):
            text = text[3:]
        if text.endswith('```'):
            text = text[:-3]
            
        ai_questions = json.loads(text.strip())
        
        final_questions = []
        for field in missing_fields:
            # Find the AI question for this field
            ai_q = next((q for q in ai_questions if q.get("field") == field), None)
            if ai_q and ai_q.get("question"):
                final_questions.append({
                    "field": field,
                    "question": ai_q["question"]
                })
            else:
                final_questions.append({
                    "field": field,
                    "question": FIELD_QUESTION_MAP.get(field, f"Please provide the missing information for the field: '{field}'.")
                })
                
        return final_questions
        
    except Exception as e:
        print(f"AI Generation Error: {e}")
        # Fallback to predefined questions
        questions = []
        for field in missing_fields:
            question_text = FIELD_QUESTION_MAP.get(
                field,
                f"Please provide the missing information for the field: '{field}'."
            )
            questions.append({
                "field": field,
                "question": question_text
            })
        return questions
