# ResumeIQ for Agensi

This folder contains an agent-native ResumeIQ resume-review skill prepared for Agensi's text-based skill marketplace. It is separate from the existing Python desktop application.

## Package contents

- `SKILL.md` — agent instructions and workflow.
- `references/scoring-rubric.md` — transparent checklist scoring method aligned with ResumeIQ's existing local analysis categories.
- `templates/review-report.md` — consistent report structure.

## Important distinction

The desktop application (`app.py` and `resume_core.py`) is not bundled as an executable or hosted service. Agensi delivers skill instructions and text files to a buyer's agent; the agent uses its own available document-reading capabilities to review a resume. If it cannot read a file, it must ask for extracted text.

## Local validation

Before submitting, verify the ZIP has exactly one `SKILL.md` for a single-skill listing, valid YAML frontmatter, no secrets, no virtual environment, no executable files, and no unnecessary personal data. Test the skill with sample or anonymised content.
