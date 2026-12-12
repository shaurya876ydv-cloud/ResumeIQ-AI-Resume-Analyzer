"""Resume reading and analysis functions used by the ResumeIQ desktop app."""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

try:
    import pymupdf as fitz  # Current PyMuPDF import name
except ImportError:
    try:
        import fitz  # Backwards compatibility with older PyMuPDF installs
    except ImportError:
        fitz = None

try:
    from docx import Document
except ImportError:
    Document = None

SKILL_LIBRARY = [
    "python", "java", "c++", "javascript", "typescript", "html", "css",
    "react", "node.js", "sql", "mysql", "postgresql", "mongodb", "git", "github",
    "linux", "aws", "azure", "docker", "machine learning", "deep learning",
    "artificial intelligence", "data analysis", "pandas", "numpy", "scikit-learn",
    "tensorflow", "pytorch", "power bi", "excel", "communication", "leadership",
    "teamwork", "problem solving", "project management", "figma", "ui design",
    "rest api", "flask", "django", "fastapi", "opencv", "computer vision",
    "debugging", "testing", "data structures", "algorithms", "statistics", "visualization", "responsive design",
]

ROLE_KEYWORDS = {
    "python developer": ["python", "sql", "git", "rest api", "flask", "django", "debugging", "problem solving"],
    "web developer": ["html", "css", "javascript", "react", "git", "rest api", "responsive design"],
    "frontend developer": ["html", "css", "javascript", "react", "responsive design", "ui design", "git"],
    "data analyst": ["sql", "excel", "python", "pandas", "data analysis", "power bi", "visualization"],
    "machine learning": ["python", "machine learning", "pandas", "numpy", "scikit-learn", "statistics", "deep learning"],
    "ai/ml engineer": ["python", "machine learning", "deep learning", "numpy", "pandas", "tensorflow", "pytorch"],
    "software engineer": ["python", "java", "c++", "data structures", "algorithms", "sql", "git", "problem solving"],
}

SECTION_ALIASES = {
    "Education": {"education", "academic background", "qualifications", "education and training"},
    "Experience": {"experience", "work experience", "professional experience", "employment", "internships", "work history"},
    "Projects": {"projects", "personal projects", "academic projects", "selected projects"},
    "Skills": {"skills", "technical skills", "core skills", "technologies", "technical proficiencies"},
}

ACTION_VERBS = {
    "built", "created", "developed", "designed", "implemented", "improved", "analysed",
    "analyzed", "automated", "managed", "led", "launched", "optimised", "optimized",
    "delivered", "tested", "maintained", "coordinated", "reduced", "increased", "organized",
}

IMPACT_NUMBER_PATTERN = re.compile(
    r"\b\d+(?:\.\d+)?\s*(?:%|percent|users?|clients?|customers?|students?|records?|"
    r"projects?|features?|hours?|days?|weeks?|months?|years?|requests?|tickets?|"
    r"applications?|apis?|people|items|files|teams?|members?)\b",
    re.IGNORECASE,
)


def _normalize_heading(line: str) -> str:
    """Normalize a possible section heading for exact alias matching."""
    return re.sub(r"[^a-z0-9+#]+", " ", line.lower()).strip()


def _section_names(text: str) -> list[str]:
    headings = {_normalize_heading(line.rstrip(": ")) for line in text.splitlines() if line.strip()}
    return [
        section for section, aliases in SECTION_ALIASES.items()
        if headings.intersection(aliases)
    ]


def _has_measurable_bullet(bullet_lines: list[str]) -> bool:
    """Look for a number tied to a unit or an outcome inside a bullet."""
    outcome_pattern = re.compile(
        r"\b(?:increased|grew|reduced|saved|improved|processed|served|supported|"
        r"managed|delivered|cut|raised|lowered)\b.{0,70}\b\d+(?:\.\d+)?\b",
        re.IGNORECASE,
    )
    return any(IMPACT_NUMBER_PATTERN.search(line) or outcome_pattern.search(line) for line in bullet_lines)


def read_resume_file(file_path: str) -> str:
    """Extract text from TXT, PDF, or DOCX files."""
    path = Path(file_path)
    suffix = path.suffix.lower()
    if suffix == ".txt":
        return path.read_text(encoding="utf-8", errors="ignore")
    if suffix == ".pdf":
        if fitz is None:
            raise RuntimeError("PDF support is missing. Run setup.bat or install PyMuPDF.")
        with fitz.open(file_path) as pdf:
            return "\n".join(page.get_text("text") for page in pdf)
    if suffix == ".docx":
        if Document is None:
            raise RuntimeError("DOCX support is missing. Run setup.bat or install python-docx.")
        document = Document(file_path)
        parts = [paragraph.text for paragraph in document.paragraphs]
        for table in document.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text for cell in row.cells))
        return "\n".join(parts)
    raise ValueError("Please choose a PDF, DOCX, or TXT file.")


def unique(items: list[str]) -> list[str]:
    result: list[str] = []
    for item in items:
        if item and item not in result:
            result.append(item)
    return result


def contains_term(text: str, term: str) -> bool:
    """Match a keyword as a term rather than as an accidental substring."""
    clean_term = term.lower()
    suffix = "s?" if clean_term.endswith("api") else ""
    pattern = rf"(?<![a-z0-9]){re.escape(clean_term)}{suffix}(?![a-z0-9])"
    return bool(re.search(pattern, text.lower()))


def local_resume_analysis(resume_text: str, target_role: str, job_description: str) -> dict[str, Any]:
    """Run a transparent checklist scan; this is not a hiring prediction."""
    text = resume_text.strip()
    lower = text.lower()
    words = re.findall(r"\b[\w+#.\-]+\b", text)
    word_count = len(words)

    email_found = bool(re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text))
    phone_found = bool(re.search(r"(?:\+?\d[\d\s().-]{7,}\d)", text))
    first_line = next((line.strip() for line in text.splitlines() if line.strip()), "")
    first_line_words = re.findall(r"[A-Za-z][A-Za-z.'-]*", first_line)
    name_found = (
        2 <= len(first_line_words) <= 4
        and not re.search(r"@|\d", first_line)
        and _normalize_heading(first_line) not in {"resume", "curriculum vitae", "cv"}
    )

    sections = _section_names(text)
    skills_found = [skill for skill in SKILL_LIBRARY if contains_term(lower, skill)]

    jd_tokens: list[str] = []
    if job_description.strip():
        # Compare recognised skills/terms, not every ordinary word in the ad.
        jd_tokens = [skill for skill in SKILL_LIBRARY if contains_term(job_description, skill)]
        jd_tokens = unique(jd_tokens)

    # Fall back to the role title if the job description contains no known terms.
    if not jd_tokens:
        role_key = target_role.strip().lower()
        if role_key:
            for role, keywords in ROLE_KEYWORDS.items():
                if role in role_key:
                    jd_tokens = keywords[:]
                    break
        if not jd_tokens and role_key:
            jd_tokens = [w.lower() for w in re.findall(r"[a-zA-Z]{4,}", target_role) if w.lower() not in {"junior", "senior", "intern", "entry"}]

    matched_keywords = [keyword for keyword in jd_tokens if contains_term(lower, keyword)]
    missing_keywords = [keyword for keyword in jd_tokens if not contains_term(lower, keyword)]
    keyword_match = round((len(matched_keywords) / len(jd_tokens)) * 100) if jd_tokens else None

    bullet_lines = [
        re.sub(r"^\s*[•●▪\-*]\s*", "", line).strip()
        for line in text.splitlines()
        if re.match(r"^\s*[•●▪\-*]\s+", line)
    ]
    has_bullets = bool(bullet_lines)
    action_count = sum(
        1 for line in bullet_lines
        if re.match(rf"^(?:{'|'.join(sorted(map(re.escape, ACTION_VERBS), key=len, reverse=True))})\b", line, re.IGNORECASE)
    )
    has_measurable_impact = _has_measurable_bullet(bullet_lines)

    contact_score = (6 if email_found else 0) + (5 if phone_found else 0) + (4 if name_found else 0)
    section_score = min(30, len(sections) * 7 + (2 if "Education" in sections else 0))
    keyword_score = round(keyword_match * 0.25) if keyword_match is not None else None
    impact_score = min(15, (min(action_count, 4) * 2) + (5 if has_measurable_impact else 0) + (2 if has_bullets else 0))
    length_score = 15 if 250 <= word_count <= 900 else (10 if 150 <= word_count <= 1100 else 5)
    score_breakdown = {
        "Contact details": {"score": contact_score, "max": 15},
        "Core sections": {"score": section_score, "max": 30},
        "Job keywords": {"score": keyword_score, "max": 25 if keyword_score is not None else None},
        "Impact evidence": {"score": impact_score, "max": 15},
        "Resume length": {"score": length_score, "max": 15},
    }
    scored_items = [item for item in score_breakdown.values() if item["max"] is not None]
    available_points = sum(item["max"] for item in scored_items)
    earned_points = sum(item["score"] for item in scored_items)
    score = round(earned_points * 100 / available_points) if available_points else 0

    strengths: list[str] = []
    improvements: list[str] = []
    if email_found:
        strengths.append("A professional email address is present.")
    else:
        improvements.append("Add a professional email address near the top of the resume.")
    if phone_found:
        strengths.append("A phone number is included in the contact section.")
    else:
        improvements.append("Add a reachable phone number with the correct country code.")
    if "Projects" in sections:
        strengths.append("A projects section gives reviewers practical work to explore.")
    else:
        improvements.append("Add 2–3 relevant projects and describe your contribution and tools.")
    if "Education" in sections:
        strengths.append("Education details are included.")
    else:
        improvements.append("Add an Education section with institution, qualification, and dates.")
    if skills_found:
        strengths.append(f"The scan found relevant skills such as {', '.join(skills_found[:5])}.")
    else:
        improvements.append("Add a clearly labelled Skills section with tools you can genuinely use.")
    if has_measurable_impact:
        strengths.append("At least one project or experience bullet includes a measurable result.")
    else:
        improvements.append("Add truthful, measurable results to project or experience bullets where possible; contact details and dates do not count as impact evidence.")
    if action_count >= 2:
        strengths.append("Several bullet points use action-oriented language.")
    else:
        improvements.append("Start experience and project bullets with action verbs such as built, designed, tested, or improved.")
    if has_bullets:
        strengths.append("Bullet points make the information easier to scan.")
    else:
        improvements.append("Use concise bullet points instead of long paragraphs for experience and projects.")
    if word_count < 150:
        improvements.append("The resume looks very short; add relevant project, coursework, and experience details.")
    elif word_count > 1100:
        improvements.append("Consider trimming repeated details so the most relevant information is easy to find.")
    if missing_keywords:
        improvements.append("Consider adding these role-related terms only where they accurately describe your experience: " + ", ".join(missing_keywords[:8]) + ".")

    if not strengths:
        strengths = ["The file was read successfully. Add clear section headings and details to make the scan more useful."]
    if not improvements:
        improvements = ["Keep formatting consistent and tailor the resume to each opportunity."]

    return {
        "score": score,
        "word_count": word_count,
        "email_found": email_found,
        "phone_found": phone_found,
        "sections": sections,
        "skills_found": skills_found,
        "matched_keywords": matched_keywords,
        "missing_keywords": missing_keywords,
        "keyword_match": keyword_match if keyword_match is not None else 0,
        "keyword_match_available": keyword_match is not None,
        "score_breakdown": score_breakdown,
        "has_measurable_impact": has_measurable_impact,
        "strengths": strengths,
        "improvements": improvements,
        "summary": (
            f"The resume contains {word_count} words, {len(sections)} recognised core sections, and {len(skills_found)} detected skills. "
            + (f"The local scan found a {keyword_match}% match against the supplied role keywords." if keyword_match is not None else "Add a target role or job description to calculate a role keyword match.")
        ),
        "source": "Local smart scan",
    }


def gemini_review(api_key: str, resume_text: str, target_role: str, job_description: str) -> dict[str, Any]:
    """Optional Gemini review using Google's Gen AI SDK and Interactions API."""
    try:
        from google import genai
    except ImportError as exc:
        raise RuntimeError("Gemini support is not installed. Run setup.bat again.") from exc

    client = genai.Client(api_key=api_key)
    prompt = f"""You are a careful resume-writing coach. Review the resume for a student or early-career applicant.
Target role: {target_role or 'Not specified'}
Job description: {job_description[:5000] or 'Not provided'}

Resume text:
{resume_text[:14000]}

Return valid JSON only, with exactly these keys:
{{
  "summary": "2-3 sentence practical review",
  "strengths": ["specific strength"],
  "improvements": ["specific, prioritised improvement"],
  "keyword_suggestions": ["relevant keyword or skill"],
  "bullet_rewrites": ["one example of a stronger, truthful bullet; do not invent achievements"]
}}
Do not invent qualifications, work experience, metrics, or achievements. Make suggestions suitable for a beginner when appropriate. Explain that keyword suggestions should only be used if truthful."""

    model = os.environ.get("RESUMEIQ_GEMINI_MODEL", "gemini-3.8-flash").strip() or "gemini-3.8-flash"
    interaction = client.interactions.create(model=model, input=prompt, store=False)
    output = getattr(interaction, "output_text", "") or ""
    if not output.strip():
        raise RuntimeError("Gemini returned an empty response. Try again or use the local scan.")
    cleaned = output.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.IGNORECASE)
    import json
    try:
        result = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Gemini returned feedback in an unexpected format. The local scan is still available.") from exc
    if not isinstance(result, dict):
        raise RuntimeError("Gemini returned feedback in an unexpected format. The local scan is still available.")

    def clean_string(value: Any) -> str:
        return value.strip()[:2000] if isinstance(value, str) else ""

    def clean_list(value: Any) -> list[str]:
        if not isinstance(value, list):
            return []
        return [item.strip()[:1000] for item in value if isinstance(item, str) and item.strip()][:10]

    return {
        "summary": clean_string(result.get("summary")),
        "strengths": clean_list(result.get("strengths")),
        "improvements": clean_list(result.get("improvements")),
        "keyword_suggestions": clean_list(result.get("keyword_suggestions")),
        "bullet_rewrites": clean_list(result.get("bullet_rewrites")),
    }
