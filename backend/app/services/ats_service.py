"""Evidence-based, text-only ATS readiness heuristics for PDF resumes."""

import re
from collections import Counter
from typing import Literal

from app.config import Settings
from app.resume_processing.resume_parser import ParsedResume, parse_resume
from app.schemas.ats import ATSCategoryScore, ATSCheck, ATSCheckResponse, ATSIssue

_SECTION_ALIASES: dict[str, tuple[str, ...]] = {
    "summary": ("summary", "professional summary", "profile", "objective"),
    "experience": (
        "experience",
        "work experience",
        "employment",
        "professional experience",
        "work history",
        "employment history",
        "professional history",
        "career history",
        "career experience",
        "internships",
        "internship experience",
        "volunteer experience",
        "leadership experience",
    ),
    "education": ("education", "academic background"),
    "skills": (
        "skills",
        "technical skills",
        "core competencies",
        "skill set",
        "key skills",
        "key competencies",
        "areas of expertise",
        "skills competencies",
        "skills and competencies",
        "technical expertise",
    ),
    "projects": (
        "projects",
        "selected projects",
        "personal projects",
        "project experience",
    ),
    "achievements": ("achievements", "selected achievements", "accomplishments"),
    "certifications": ("certifications", "certificates", "licenses"),
}
_BULLET_PATTERN = re.compile(r"^\s*(?P<marker>[-*•▪◦‣]|\d+[.)])\s+")
_EMAIL_PATTERN = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
_PHONE_PATTERN = re.compile(r"(?<!\d)(?:\+?\d[\d().\s-]{6,}\d)(?!\d)")
_PROFILE_PATTERN = re.compile(r"\b(?:linkedin\.com/in/|github\.com/)", re.I)
_MEASURE_UNITS = (
    r"%|percent|x|k|m|million|billion|users?|clients?|customers?|projects?|"
    r"employees?|people|staff|hours?|days?|weeks?|months?|years?|teams?|"
    r"locations?|records?|requests?|routes?|flights?|passengers?|patients?|"
    r"students?|accounts?|transactions?|audits?|incidents?|stores?|"
    r"departments?|units?|handoffs?"
)
_METRIC_PATTERN = re.compile(
    rf"(?:[$€£]\s?\d[\d,.]*|\b\d[\d,.]*(?:\s?(?:%|percent|x|k|m|million|billion)"
    rf"|[- ](?:[a-z-]+\s+)?(?:{_MEASURE_UNITS}))(?![a-z]))",
    re.I,
)
_SKILL_ITEM_SPLIT = re.compile(r"[,;/|•▪◦]+")
_ACTION_VERBS = {
    "achieved", "analyzed", "automated", "built", "created", "delivered",
    "designed", "developed", "drove", "implemented", "improved", "increased",
    "launched", "led", "managed", "optimized", "reduced", "resolved",
    "streamlined", "transformed", "coordinated", "conducted", "directed",
    "established", "evaluated", "facilitated", "maintained", "negotiated",
    "organized", "planned", "presented", "produced", "supervised", "trained",
    "administered", "advised", "assisted", "authored", "collaborated",
    "inspected", "instructed", "operated", "prepared", "provided", "served",
    "supported", "oversaw", "mentored", "contributed", "reviewed",
}
_OUTCOME_VERBS = {
    "accelerate", "accelerated", "accelerating", "achieve", "achieved",
    "achieving", "boost", "boosted", "boosting", "cut", "cuts", "cutting",
    "decrease", "decreased", "decreasing", "deliver", "delivered", "delivering",
    "double", "doubled", "doubling", "eliminate", "eliminated", "eliminating",
    "enhance", "enhanced", "enhancing", "expand", "expanded", "expanding",
    "generate", "generated", "generating", "grew", "grow", "growing",
    "improve", "improved", "improving", "increase", "increased", "increasing",
    "lower", "lowered", "lowering", "maintain", "maintained", "maintaining",
    "optimize", "optimized", "optimizing", "prevent", "prevented", "preventing",
    "raise", "raised", "raising", "reduce", "reduced", "reducing", "recover",
    "recovered", "recovering", "save", "saved", "saving", "scale", "scaled",
    "scaling", "secure", "secured", "securing", "shorten", "shortened",
    "shortening", "simplify", "simplified", "simplifying", "streamline",
    "streamlined", "streamlining", "strengthen", "strengthened", "strengthening",
    "transform", "transformed", "transforming",
}
_OUTCOME_VERB_PATTERN = re.compile(
    r"\b(?:" + "|".join(re.escape(verb) for verb in sorted(_OUTCOME_VERBS)) + r")\b",
    re.I,
)
_DISCLAIMER = (
    "This is a heuristic ATS-readiness score based only on extracted PDF text. "
    "It is not an official ATS score and does not guarantee parsing or recruiter outcomes. "
    "Unavailable category points are not redistributed; the total is the points awarded "
    "out of 100, and assessment coverage is shown separately."
)


def _section_name(line: str) -> str | None:
    normalized = re.sub(r"[^a-z ]", "", line.casefold()).strip()
    for section, aliases in _SECTION_ALIASES.items():
        if normalized in aliases:
            return section
    return None


def _extract_sections(text: str) -> tuple[dict[str, str], list[str]]:
    lines = text.splitlines()
    headings = [
        (index, section)
        for index, line in enumerate(lines)
        if (section := _section_name(line.strip()))
    ]
    sections: dict[str, str] = {}
    for heading_index, (start, section) in enumerate(headings):
        end = headings[heading_index + 1][0] if heading_index + 1 < len(headings) else len(lines)
        sections.setdefault(section, "\n".join(lines[start + 1 : end]).strip())
    return sections, [section for _, section in headings]


def _bullet_lines(text: str) -> list[tuple[str, str]]:
    bullets: list[tuple[str, str]] = []
    for line in text.splitlines():
        match = _BULLET_PATTERN.match(line)
        if match:
            bullets.append((match.group("marker"), line[match.end() :].strip()))
    return bullets


def _sectioned_bullets(text: str) -> list[tuple[str | None, str, str]]:
    bullets: list[tuple[str | None, str, str]] = []
    current_section: str | None = None
    for line in text.splitlines():
        section = _section_name(line.strip())
        if section:
            current_section = section
            continue
        match = _BULLET_PATTERN.match(line)
        if match:
            bullets.append(
                (current_section, match.group("marker"), line[match.end() :].strip())
            )
    return bullets


def _listed_skill_items(text: str) -> list[str]:
    items: dict[str, str] = {}
    for line in text.splitlines():
        line = _BULLET_PATTERN.sub("", line).strip()
        for candidate in _SKILL_ITEM_SPLIT.split(line):
            item = re.sub(r"\s+", " ", candidate.strip(" :-\t"))
            item = re.sub(
                r"^(?:proficient in|experienced in|familiar with|skilled in)\s+",
                "",
                item,
                flags=re.I,
            )
            word_count = len(re.findall(r"\b[\w+#.-]+\b", item))
            if 2 <= len(item) <= 80 and 1 <= word_count <= 6:
                items.setdefault(item.casefold(), item)
    return list(items.values())


def _starts_with_action_verb(text: str) -> bool:
    match = re.match(r"[A-Za-z]+", text)
    return match is not None and match.group().casefold() in _ACTION_VERBS


def _has_outcome_metric(text: str) -> bool:
    clauses = re.split(r"[.!?;]|\b(?:and|while|which)\b", text, flags=re.I)
    return any(
        _METRIC_PATTERN.search(clause) and _OUTCOME_VERB_PATTERN.search(clause)
        for clause in clauses
    )


def _repeated_phrases(bullets: list[tuple[str, str]]) -> list[str]:
    phrase_counts: Counter[str] = Counter()
    for _, bullet in bullets:
        words = re.findall(r"[a-z0-9]+", bullet.casefold())
        phrase_counts.update({
            " ".join(words[index : index + 4])
            for index in range(max(0, len(words) - 3))
        })
    return sorted(phrase for phrase, count in phrase_counts.items() if count > 1)


def _excerpt(text: str, limit: int = 160) -> str:
    normalized = re.sub(r"\s+", " ", text).strip()
    return normalized if len(normalized) <= limit else f"{normalized[:limit - 1].rstrip()}…"


def _score_band(score: float | None) -> str:
    if score is None:
        return "Not enough supported checks were available to calculate a score."
    if score >= 80:
        return "Strong heuristic readiness; continue to review the specific findings."
    if score >= 60:
        return "Developing heuristic readiness; address the listed improvements."
    return "Needs improvement based on the available text-level checks."


def analyze_ats_resume(
    filename: str | None,
    pdf_content: bytes,
    settings: Settings,
) -> ATSCheckResponse:
    parsed = parse_resume(pdf_content)
    return evaluate_ats_text(filename, parsed, settings)


def evaluate_ats_text(
    filename: str | None,
    parsed: ParsedResume,
    settings: Settings,
) -> ATSCheckResponse:
    del filename
    text = parsed.text
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    sections, headings = _extract_sections(text)
    all_bullets = _bullet_lines(text)
    sectioned_bullets = _sectioned_bullets(text)
    listed_skills = _listed_skill_items(sections.get("skills", ""))
    achievement_bullets = [
        bullet
        for section, _, bullet in sectioned_bullets
        if section in {"experience", "projects", "achievements"}
    ]
    if not achievement_bullets:
        achievement_bullets = [
            bullet
            for section, _, bullet in sectioned_bullets
            if section not in {"skills", "education", "certifications"}
        ]
    weights = settings.ats_scoring_weights

    categories: list[ATSCategoryScore] = []
    issues: list[ATSIssue] = []
    checks: list[ATSCheck] = []
    recommendations: list[str] = []

    def add_issue(
        issue_id: str,
        title: str,
        severity: Literal["high", "warning", "info"],
        explanation: str,
        suggestion: str,
        evidence: list[str] | None = None,
    ) -> None:
        issues.append(
            ATSIssue(
                id=issue_id,
                title=title,
                severity=severity,
                explanation=explanation,
                suggestion=suggestion,
                evidence=evidence or [],
            )
        )
        recommendations.append(suggestion)

    def add_category(
        key: str,
        label: str,
        ratio: float | None,
        explanation: str,
        evidence: list[str] | None = None,
        available_weight: float | None = None,
        missing_evidence: list[str] | None = None,
        deduction_reasons: list[str] | None = None,
        category_recommendations: list[str] | None = None,
    ) -> None:
        weight = weights[key]
        available = float(weight) if ratio is not None else 0.0
        if available_weight is not None:
            available = min(float(weight), max(0.0, available_weight))
        points = None if ratio is None else round(available * min(1.0, max(0.0, ratio)), 1)
        status = (
            "unavailable"
            if available == 0
            else "partial"
            if available < weight
            else "available"
        )
        categories.append(
            ATSCategoryScore(
                key=key,
                label=label,
                weight=weight,
                available_weight=available,
                points_awarded=points,
                status=status,
                explanation=explanation,
                evidence=evidence or [],
                missing_evidence=missing_evidence or [],
                deduction_reasons=deduction_reasons or [],
                recommendations=category_recommendations or [],
            )
        )
        recommendations.extend(category_recommendations or [])

    # Text volume, line structure, and line length are extraction signals only.
    word_count = len(re.findall(r"\b[\w'-]+\b", text))
    line_count = len(lines)
    long_lines = sum(1 for line in lines if len(line) > 180)
    volume_ratio = min(word_count / 150, 1.0)
    line_ratio = min(line_count / 18, 1.0)
    long_line_ratio = long_lines / line_count if line_count else 1.0
    line_integrity_ratio = 1 - min(long_line_ratio / 0.25, 1.0)
    parse_ratio = 0.45 * volume_ratio + 0.35 * line_ratio + 0.20 * line_integrity_ratio
    parse_evidence = [
        f"{parsed.page_count} PDF page(s)",
        f"{word_count} extracted word(s)",
        f"{len(text)} extracted characters",
        f"{line_count} non-empty text line(s)",
        f"{long_lines} line(s) longer than 180 characters",
    ]
    parse_missing: list[str] = []
    parse_deductions: list[str] = []
    parse_recommendations: list[str] = []
    if word_count < 150:
        parse_missing.append("More extractable resume detail")
        parse_deductions.append(
            f"{word_count} words were extracted; the volume component reaches its target at 150 words."
        )
        parse_recommendations.append(
            "Add relevant role, responsibility, and outcome details without padding the resume."
        )
    if line_count < 18:
        parse_missing.append("More distinct text lines for reading-order assessment")
        parse_deductions.append(
            f"{line_count} non-empty lines were extracted; the line-structure component reaches its target at 18."
        )
        parse_recommendations.append(
            "Use clear line breaks for headings, roles, and individual achievements."
        )
    if long_lines:
        parse_missing.append("Shorter extracted lines")
        parse_deductions.append(
            f"{long_lines} of {line_count} non-empty lines exceed 180 characters."
        )
        parse_recommendations.append(
            "Break long text into readable paragraphs or concise bullet points."
        )
    if len(text) < 600:
        add_issue(
            "short-extracted-text",
            "Very little resume text was extracted",
            "warning",
            f"Only {len(text)} characters were extracted; this can indicate sparse content or an incomplete text layer.",
            "Check that the PDF contains selectable text and enough detail about your experience.",
            [f"{word_count} extracted words", f"{len(text)} extracted characters"],
        )
    add_category(
        "ats_parsing_readability",
        "ATS Parsing and Readability",
        parse_ratio,
        "Scores measurable extracted word volume, line structure, and unusually long lines. It does not benchmark an ATS parser.",
        parse_evidence,
        missing_evidence=parse_missing,
        deduction_reasons=parse_deductions,
        category_recommendations=parse_recommendations,
    )
    checks.append(
        ATSCheck(
            key="ats_parse_rate",
            label="ATS Parse Rate",
            status="unavailable",
            value=None,
            explanation="No validated ATS parser benchmark is connected; PDF text extraction is not an ATS parse-rate measurement.",
            suggestions=["Use a real ATS parser preview when one is available."],
        )
    )

    present_sections = {
        section for section, content in sections.items() if content.strip()
    }
    employment_present = bool(
        present_sections & {"experience", "projects", "achievements"}
    )
    structure_components = (
        (employment_present, 6, "Experience or Projects"),
        ("education" in present_sections, 3, "Education"),
        ("skills" in present_sections, 4, "Skills"),
        ("summary" in present_sections, 2, "Summary"),
    )
    structure_points = sum(points for present, points, _ in structure_components if present)
    structure_ratio = structure_points / 15
    missing_sections = [
        label for present, _, label in structure_components if not present
    ]
    structure_deductions = [
        f"No non-empty {label} section was recognized."
        for present, _, label in structure_components
        if not present
    ]
    structure_recommendations = [
        f"Add a clearly labeled {label} section when relevant to your background."
        for present, _, label in structure_components
        if not present
    ]
    add_category(
        "resume_structure_sections",
        "Resume Structure and Sections",
        structure_ratio,
        "Awards 6 points for a non-empty Experience, Projects, or Achievements section; 3 for Education; 4 for Skills; and 2 for Summary. A summary is optional in many fields, so it is only a small component.",
        [
            f"Recognized non-empty sections: {', '.join(section.title() for section in sorted(present_sections)) or 'none'}",
            f"Missing recommended sections: {', '.join(missing_sections) or 'none'}",
        ],
        missing_evidence=missing_sections,
        deduction_reasons=structure_deductions,
        category_recommendations=structure_recommendations,
    )
    checks.append(
        ATSCheck(
            key="section_organization",
            label="Section Organization",
            status="available",
            value=", ".join(section.title() for section in headings) or "No common section headings detected",
            explanation="Reports common headings in document order; visual placement and column layout are not inspected.",
            suggestions=(
                ["Use clear headings and keep related information grouped under the appropriate section."]
                if len(headings) < 3
                else []
            ),
        )
    )
    checks.append(
        ATSCheck(
            key="missing_resume_sections",
            label="Missing Resume Sections",
            status="available",
            value=", ".join(missing_sections) if missing_sections else "None detected",
            explanation="Section names are matched against a fixed set of common heading aliases.",
            suggestions=(
                ["Add the relevant missing section headings and content."]
                if missing_sections
                else []
            ),
        )
    )

    skills_section_present = "skills" in present_sections
    skills_ratio = (0.30 if skills_section_present else 0.0) + (
        min(len(listed_skills) / 5, 1.0) * 0.70
    )
    skills_missing: list[str] = []
    skills_deductions: list[str] = []
    skills_recommendations: list[str] = []
    if not skills_section_present:
        skills_missing.append("A clearly labeled Skills section")
        skills_deductions.append("No non-empty Skills section was recognized.")
        skills_recommendations.append(
            "Add a clearly labeled Skills section with relevant capabilities."
        )
    if len(listed_skills) < 5:
        skills_missing.append("More distinct, explicitly listed skill items")
        skills_deductions.append(
            f"{len(listed_skills)} skill item(s) were listed; the breadth component reaches its target at 5."
        )
        skills_recommendations.append(
            "List relevant skills as concise, distinct items and support them elsewhere in the resume."
        )
    add_category(
        "skills_presentation",
        "Skills Presentation",
        skills_ratio,
        "Awards 30% for a non-empty Skills section and 70% for up to five distinct, explicitly listed skill items. It does not require a technical-skill taxonomy or verify proficiency.",
        [
            f"{len(listed_skills)} distinct skill item(s) detected in the Skills section",
            f"Skills section: {'present' if skills_section_present else 'not detected'}",
        ],
        missing_evidence=skills_missing,
        deduction_reasons=skills_deductions,
        category_recommendations=skills_recommendations,
    )
    checks.append(
        ATSCheck(
            key="skills_analysis",
            label="Skills Analysis",
            status="available",
            value=", ".join(listed_skills[:20]) if listed_skills else "No skill items listed under a common Skills heading",
            explanation="Reports skill phrases explicitly listed under a common Skills heading; mentions do not verify proficiency.",
            suggestions=(
                ["Add a clearly labeled Skills section with relevant, explicitly supported skills."]
                if not listed_skills
                else []
            ),
        )
    )
    if not listed_skills:
        add_issue(
            "skills-section-missing",
            "No skills are grouped in a Skills section",
            "warning",
            "No distinct skill items were detected under a common Skills heading.",
            "Add a clearly labeled Skills section and list only skills you can support with experience.",
        )

    outcome_bullets = [bullet for bullet in achievement_bullets if _has_outcome_metric(bullet)]
    metric_bullets = [
        bullet for bullet in achievement_bullets if _METRIC_PATTERN.search(bullet)
    ]
    scope_only_bullets = [
        bullet for bullet in metric_bullets if not _has_outcome_metric(bullet)
    ]
    quantified_ratio = (
        (len(outcome_bullets) + 0.35 * len(scope_only_bullets))
        / len(achievement_bullets)
        if achievement_bullets
        else 0.0
    )
    quantified_missing: list[str] = []
    quantified_deductions: list[str] = []
    quantified_recommendations: list[str] = []
    if not achievement_bullets:
        quantified_missing.append("Achievement-focused bullet points")
        quantified_deductions.append(
            "No achievement bullets were detected in Experience, Projects, or Achievements."
        )
        quantified_recommendations.append(
            "Add concise achievement bullets under relevant work, project, or service sections."
        )
    else:
        if len(outcome_bullets) < len(achievement_bullets):
            quantified_missing.append("Numeric outcomes linked to measurable change")
            quantified_deductions.append(
                f"{len(achievement_bullets) - len(outcome_bullets)} of {len(achievement_bullets)} achievement bullets lack an outcome verb paired with a metric."
            )
            quantified_recommendations.append(
                "Where accurate, connect an action to a measurable result such as time saved, growth, quality, cost, or safety."
            )
        if scope_only_bullets:
            quantified_deductions.append(
                f"{len(scope_only_bullets)} bullet(s) show numeric scope but no measurable outcome; these receive partial credit."
            )
    quantified_evidence = [
        f"{len(outcome_bullets)} of {len(achievement_bullets)} achievement bullet(s) contain an outcome verb and metric",
        f"{len(scope_only_bullets)} additional bullet(s) contain a scope metric without an outcome verb",
    ]
    quantified_evidence.extend(
        f"Outcome evidence: {_excerpt(bullet)}" for bullet in outcome_bullets[:3]
    )
    quantified_evidence.extend(
        f"Scope evidence: {_excerpt(bullet)}" for bullet in scope_only_bullets[:2]
    )
    add_category(
        "quantified_achievements",
        "Quantified Achievements",
        quantified_ratio,
        "Full credit requires a measurable outcome verb linked to a number, percentage, duration, scale, or amount. Numeric scope without an outcome receives 35% credit for that bullet. The figures are not independently verified.",
        quantified_evidence,
        missing_evidence=quantified_missing,
        deduction_reasons=quantified_deductions,
        category_recommendations=quantified_recommendations,
    )
    quantified_suggestions = (
        quantified_recommendations
        or ["Continue to keep measurable outcomes accurate and specific."]
    )
    checks.append(
        ATSCheck(
            key="quantified_impact",
            label="Quantified Impact",
            status="available",
            value=(
                f"{len(outcome_bullets)} outcome-linked metric(s), "
                f"{len(scope_only_bullets)} scope-only metric(s), "
                f"{len(achievement_bullets)} achievement bullet(s)"
            ),
            explanation="Outcome credit requires both a detected metric and measurable change language; numeric scope alone receives partial credit.",
            suggestions=quantified_suggestions,
        )
    )
    if quantified_ratio < 0.5:
        add_issue(
            "few-quantified-achievements",
            "Few achievement bullets show measurable outcomes",
            "warning",
            (
                f"{len(outcome_bullets)} of {len(achievement_bullets)} achievement bullets contain an outcome verb paired with a metric."
                if achievement_bullets
                else "No achievement bullets were detected in recognized experience, project, or achievement sections."
            ),
            "Where accurate, connect an action to a measurable result such as time saved, growth, quality, cost, or safety.",
            [f"Outcome evidence: {_excerpt(bullet)}" for bullet in outcome_bullets[:3]],
        )

    repeated_phrases = _repeated_phrases(all_bullets)
    if len(all_bullets) >= 2:
        checks.append(
            ATSCheck(
                key="repetition",
                label="Repetition",
                status="available",
                value=", ".join(repeated_phrases[:5]) if repeated_phrases else "No repeated four-word bullet phrases detected",
                explanation="Finds identical four-word sequences repeated across bullet points; it does not judge whether repetition is appropriate.",
                suggestions=(
                    ["Rewrite repeated bullet phrases to distinguish the work and outcomes."]
                    if repeated_phrases
                    else []
                ),
            )
        )
        if repeated_phrases:
            add_issue(
                "repeated-bullet-phrases",
                "Repeated phrases appear in multiple bullets",
                "info",
                "At least one identical four-word phrase occurs in more than one bullet point.",
                "Rewrite repeated bullet phrases to distinguish the work and outcomes.",
                repeated_phrases[:5],
            )
    else:
        checks.append(
            ATSCheck(
                key="repetition",
                label="Repetition",
                status="unavailable",
                explanation="At least two bullet points are needed to compare repeated phrases.",
            )
        )

    marker_counts = Counter(marker for marker, _ in all_bullets)
    bullet_style_consistent = len(marker_counts) <= 1
    heading_styles = {
        "uppercase" if line.isupper() else "title" if line.istitle() else "sentence"
        for line in lines
        if _section_name(line)
    }
    available_format_weight = (
        weights["formatting_consistency"] * (0.5 if len(all_bullets) >= 2 else 0)
        + weights["formatting_consistency"] * (0.5 if len(headings) >= 2 else 0)
    )
    format_ratio = (
        (
            (0.5 if len(all_bullets) >= 2 and bullet_style_consistent else 0)
            + (0.5 if len(headings) >= 2 and len(heading_styles) == 1 else 0)
        )
        / (available_format_weight / weights["formatting_consistency"])
        if available_format_weight
        else None
    )
    format_missing: list[str] = []
    format_deductions: list[str] = []
    format_recommendations: list[str] = []
    if len(all_bullets) < 2:
        format_missing.append("At least two bullet markers for comparison")
    elif not bullet_style_consistent:
        format_deductions.append(
            f"{len(set(marker_counts))} bullet marker styles were detected."
        )
        format_recommendations.append(
            "Use one bullet marker style throughout the resume."
        )
    if len(headings) < 2:
        format_missing.append("At least two recognized headings for comparison")
    elif len(heading_styles) != 1:
        format_deductions.append(
            f"{len(heading_styles)} heading capitalization styles were detected."
        )
        format_recommendations.append(
            "Use a consistent capitalization style for section headings."
        )
    add_category(
        "formatting_consistency",
        "Formatting Consistency",
        format_ratio,
        "Checks consistency of extracted bullet markers and recognized heading capitalization; visual layout, fonts, columns, and graphic elements are not evaluated.",
        [
            f"{len(all_bullets)} bullet(s); {len(set(marker_counts))} marker style(s)",
            f"{len(headings)} recognized headings; {len(heading_styles)} capitalization style(s)",
        ],
        available_weight=available_format_weight if format_ratio is not None else 0,
        missing_evidence=format_missing,
        deduction_reasons=format_deductions,
        category_recommendations=format_recommendations,
    )
    checks.append(
        ATSCheck(
            key="bullet_point_consistency",
            label="Bullet Point Consistency",
            status="available" if len(all_bullets) >= 2 else "unavailable",
            value=(
                "Consistent bullet markers"
                if len(all_bullets) >= 2 and bullet_style_consistent
                else "Mixed bullet markers"
                if len(all_bullets) >= 2
                else None
            ),
            explanation=(
                "Compares marker characters in extracted bullet lines."
                if len(all_bullets) >= 2
                else "At least two bullet points are needed to compare marker styles."
            ),
            suggestions=(
                ["Use one bullet marker style throughout the resume."]
                if len(all_bullets) >= 2 and not bullet_style_consistent
                else []
            ),
        )
    )
    checks.append(
        ATSCheck(
            key="formatting_compatibility",
            label="Formatting Compatibility",
            status="unavailable",
            explanation="Plain text extracted from a PDF cannot reliably reveal columns, tables, fonts, graphics, or actual ATS parsing behavior.",
            suggestions=["Prefer a simple, single-column document and verify its reading order in a text extraction preview."],
        )
    )
    if len(all_bullets) >= 2 and not bullet_style_consistent:
        add_issue(
            "mixed-bullet-markers",
            "Bullet markers are inconsistent",
            "info",
            f"{len(set(marker_counts))} different bullet marker styles were detected.",
            "Use one bullet marker style throughout the resume.",
        )

    email_found = bool(_EMAIL_PATTERN.search(text))
    phone_found = bool(_PHONE_PATTERN.search(text))
    profile_found = bool(_PROFILE_PATTERN.search(text))
    contact_points = (2 if email_found else 0) + (2 if phone_found else 0) + (1 if profile_found else 0)
    missing_contact = [
        name
        for name, found in (
            ("email", email_found),
            ("phone number", phone_found),
            ("LinkedIn or GitHub profile URL", profile_found),
        )
        if not found
    ]
    contact_recommendations = [
        f"Add a clearly visible {item}."
        for item in missing_contact
    ]
    add_category(
        "contact_information",
        "Contact Information",
        contact_points / weights["contact_information"] if weights["contact_information"] else 1,
        "Awards 2 points each for a recognizable email and phone number, and 1 point for a LinkedIn or GitHub profile URL. Presence is checked, not ownership or validity.",
        [
            f"Email: {'found' if email_found else 'not found'}",
            f"Phone: {'found' if phone_found else 'not found'}",
            f"Professional profile URL: {'found' if profile_found else 'not found'}",
        ],
        missing_evidence=missing_contact,
        deduction_reasons=[
            f"No recognizable {item} was found."
            for item in missing_contact
        ],
        category_recommendations=contact_recommendations,
    )
    checks.append(
        ATSCheck(
            key="contact_information",
            label="Contact Information",
            status="available",
            value=", ".join(name for name, found in (("email", email_found), ("phone", phone_found), ("profile URL", profile_found)) if found)
            or "No common contact details detected",
            explanation="Uses conservative patterns to detect contact details; it does not validate ownership or correctness.",
            suggestions=(
                [f"Add a clearly visible {', '.join(missing_contact)}."]
                if missing_contact
                else []
            ),
        )
    )
    if missing_contact:
        add_issue(
            "contact-details-missing",
            "Contact information may be incomplete",
            "warning",
            f"No recognizable {' or '.join(missing_contact)} was detected.",
            f"Add a clearly visible {', '.join(missing_contact)}.",
        )

    # Spelling and grammar are deliberately not scored because no validated
    # language-checking provider is configured in this application.
    add_category(
        "grammar_spelling",
        "Grammar and Spelling",
        None,
        "Unavailable because no spelling or grammar checker is configured; no language errors are inferred.",
        missing_evidence=["A validated spelling and grammar check"],
        category_recommendations=[
            "Review the resume with a trusted spelling and grammar tool."
        ],
    )
    checks.append(
        ATSCheck(
            key="spelling_grammar",
            label="Spelling and Grammar",
            status="unavailable",
            explanation="No validated spelling or grammar checker is configured, so this check was not performed.",
            suggestions=["Review the resume with a trusted spelling and grammar tool."],
        )
    )

    action_count = sum(_starts_with_action_verb(bullet) for bullet in achievement_bullets)
    detailed_bullet_count = sum(
        len(re.findall(r"\b[\w'-]+\b", bullet)) >= 8
        for bullet in achievement_bullets
    )
    summary_words = len(
        re.findall(r"\b[\w'-]+\b", sections.get("summary", ""))
    )
    summary_ratio = min(summary_words / 30, 1.0)
    if summary_words > 120:
        summary_ratio *= max(0.0, 1 - (summary_words - 120) / 120)
    verb_ratio = (
        action_count / len(achievement_bullets) if achievement_bullets else 0.0
    )
    detail_ratio = (
        detailed_bullet_count / len(achievement_bullets)
        if achievement_bullets
        else 0.0
    )
    action_ratio = 0.4 * verb_ratio + 0.3 * detail_ratio + 0.3 * summary_ratio
    action_missing: list[str] = []
    action_deductions: list[str] = []
    action_recommendations: list[str] = []
    if not achievement_bullets:
        action_missing.append("Achievement bullets with specific actions and details")
        action_deductions.append(
            "No achievement bullets were detected in Experience, Projects, or Achievements."
        )
        action_recommendations.append(
            "Add specific action-and-result bullets under relevant work or project sections."
        )
    elif action_count < len(achievement_bullets):
        action_missing.append("Action verbs at the start of achievement bullets")
        action_deductions.append(
            f"{len(achievement_bullets) - action_count} of {len(achievement_bullets)} achievement bullets do not start with a recognized action verb."
        )
        action_recommendations.append(
            "Start achievement bullets with clear verbs such as led, built, coordinated, or improved."
        )
    if detailed_bullet_count < len(achievement_bullets):
        action_missing.append("Specific detail in achievement bullets")
        action_deductions.append(
            f"{len(achievement_bullets) - detailed_bullet_count} of {len(achievement_bullets)} achievement bullets contain fewer than 8 words."
        )
        action_recommendations.append(
            "Add enough context to explain the action, scope, and result of each achievement."
        )
    if summary_ratio < 1:
        action_missing.append("A concise, informative Summary section")
        action_deductions.append(
            f"The Summary contains {summary_words} words; full credit uses a 30–120 word summary."
        )
        action_recommendations.append(
            "Add a focused 30–120 word summary when it helps explain your professional direction."
        )
    content_evidence = [
        f"{action_count} of {len(achievement_bullets)} achievement bullets start with a recognized action verb",
        f"{detailed_bullet_count} of {len(achievement_bullets)} achievement bullets contain at least 8 words",
        f"Summary section contains {summary_words} word(s)",
    ]
    content_evidence.extend(
        f"Achievement evidence: {_excerpt(bullet)}"
        for bullet in achievement_bullets[:3]
    )
    add_category(
        "action_verbs_content_quality",
        "Action Verbs and Content Quality",
        action_ratio,
        "Scores recognized action verbs (40%), detailed achievement bullets of at least 8 words (30%), and a 30–120 word Summary (30%, with a gradual deduction for longer summaries). It does not assess factual quality or grammar.",
        content_evidence,
        missing_evidence=action_missing,
        deduction_reasons=action_deductions,
        category_recommendations=action_recommendations,
    )
    checks.append(
        ATSCheck(
            key="resume_content_quality",
            label="Resume Content Quality",
            status="available",
            value=(
                f"{action_count}/{len(achievement_bullets)} action-led bullets; "
                f"{detailed_bullet_count}/{len(achievement_bullets)} detailed; "
                f"{summary_words}-word summary"
            ),
            explanation="A narrow text heuristic based on achievement-bullet verbs and detail plus summary length; it does not assess factual quality or grammar.",
            suggestions=action_recommendations,
        )
    )
    if action_ratio < 0.5:
        add_issue(
            "action-verbs-or-summary",
            "Achievement bullets or summary could be clearer",
            "info",
            "The available text shows limited action-led detail or a concise Summary.",
            action_recommendations[0]
            if action_recommendations
            else "Continue to use clear, specific achievement language.",
            content_evidence[:3],
        )

    available_weight = sum(category.available_weight for category in categories)
    earned_points = sum(category.points_awarded or 0 for category in categories)
    overall_score = round(earned_points, 1) if available_weight else None
    return ATSCheckResponse(
        overall_score=overall_score,
        interpretation=_score_band(overall_score),
        available_weight=available_weight,
        disclaimer=_DISCLAIMER,
        category_scores=categories,
        issues=issues,
        checks=checks,
        recommendations=list(dict.fromkeys(recommendations)),
    )
