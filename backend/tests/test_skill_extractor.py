from app.resume_processing.skill_extractor import extract_skills
from app.resume_processing.skill_normalizer import normalize_skill


def test_extracts_aliases_and_avoids_c_inside_ordinary_words() -> None:
    text = (
        "Experience: C, C++, C#, JavaScript (JS), NodeJS, sklearn, PyTorch. "
        "The word concurrent is ordinary prose."
    )

    skills = extract_skills(text)
    by_name = {skill["name"]: skill for skill in skills}

    assert {
        "C",
        "C++",
        "C#",
        "JavaScript",
        "Node.js",
        "scikit-learn",
        "PyTorch",
    }.issubset(by_name)
    assert len(by_name["JavaScript"]["evidence"]) == 2
    assert all(skill["proficiency_verified"] is False for skill in skills)
    assert [item["text"] for item in by_name["C"]["evidence"]] == ["C"]


def test_normalizes_requested_aliases_case_insensitively() -> None:
    assert normalize_skill("JS") == "JavaScript"
    assert normalize_skill("NodeJS") == "Node.js"
    assert normalize_skill("sklearn") == "scikit-learn"
    assert normalize_skill("pytorch") == "PyTorch"
    assert normalize_skill("unknown-skill") is None


def test_deduplicates_skills_but_keeps_all_evidence() -> None:
    skills = extract_skills("Python, PYTHON and Python")

    assert len(skills) == 1
    assert skills[0]["name"] == "Python"
    assert len(skills[0]["evidence"]) == 3
