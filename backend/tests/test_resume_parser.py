from app.resume_processing.resume_parser import parse_resume
from app.resume_processing.text_cleaner import clean_resume_text
from tests.pdf_helpers import create_pdf


def test_parse_resume_cleans_text_and_keeps_page_count() -> None:
    pdf = create_pdf(
        [
            "SUMMARY\r\n  Python developer\twith C++ and C#",
            "EXPERIENCE\r\nBuilt APIs with Node.js and .NET",
        ]
    )

    resume = parse_resume(pdf)

    assert resume.page_count == 2
    assert resume.text_length == len(resume.text)
    assert "SUMMARY\nPython developer with C++ and C#" in resume.text
    assert "EXPERIENCE\nBuilt APIs with Node.js and .NET" in resume.text


def test_cleaner_preserves_technical_punctuation_and_sections() -> None:
    cleaned = clean_resume_text(
        "Skills:\r\n  C++  C#  Node.js  .NET\r\n\r\nExperience:\nPython"
    )

    assert cleaned == "Skills:\nC++ C# Node.js .NET\n\nExperience:\nPython"
