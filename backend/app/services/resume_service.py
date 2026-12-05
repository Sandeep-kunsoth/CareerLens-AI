"""Orchestration for PDF resume analysis."""

from collections import defaultdict
from typing import Any

from app.ml.model_loader import ModelArtifactError, predict_category
from app.ml.model_metadata import load_model_metadata
from app.resume_processing.resume_parser import parse_resume
from app.resume_processing.skill_extractor import extract_skills


def analyze_resume(filename: str | None, pdf_content: bytes) -> dict[str, Any]:
    parsed_resume = parse_resume(pdf_content)
    detected_skills = extract_skills(parsed_resume.text)
    normalized_skills = [skill["name"] for skill in detected_skills]
    skill_categories: dict[str, list[str]] = defaultdict(list)
    for skill in detected_skills:
        skill_categories[skill["category"]].append(skill["name"])

    predicted_category = predict_category(parsed_resume.text)
    metadata = load_model_metadata()

    return {
        "original_filename": filename,
        "page_count": parsed_resume.page_count,
        "extracted_text_length": parsed_resume.text_length,
        "detected_skills": detected_skills,
        "normalized_skills": normalized_skills,
        "skill_categories": dict(skill_categories),
        "predicted_job_category": predicted_category,
        "model_version": metadata["model_version"],
        "warnings": [
            "Detected skill mentions do not verify proficiency."
        ],
    }
