# ResumeIQ — AI Resume Analyzer

ResumeIQ is a Python desktop app for reviewing a resume against a target role. It combines an offline checklist scan with optional Gemini writing feedback. The score is a transparent project estimate; it is not an employer ATS score or a prediction of getting hired.

## Features

- Read text from PDF, DOCX, and TXT resumes.
- Detect contact details, common resume sections, and skills.
- Compare resume terms with a target role or pasted job description.
- Show matched and missing terms, practical suggestions, and a score breakdown.
- Display live scan status and progress, with keyboard shortcuts for common actions.
- Use eased scrolling and short metric animations throughout the dashboard.
- Optionally request Gemini feedback and example bullet rewrites.
- Export a review as a TXT report.
- Use the included fictional sample resume for a repeatable demo.

## Requirements

- Windows 10 or 11 (the included setup scripts are for Windows)
- Python 3.10 or newer
- Internet access for first-time dependency installation
- Optional: a Google Gemini API key for AI feedback

## Install and run

1. Download or clone this repository and open its folder.
2. Install Python 3.10 or newer from [python.org](https://www.python.org/downloads/) if needed. Enable **Add Python to PATH** during installation.
3. Double-click `setup.bat`. It creates a local `.venv` and installs `requirements.txt`.
4. Double-click `run.bat` to start the app.

From Command Prompt in the project folder, the same steps are:

```bat
setup.bat
run.bat
```

The local scan works offline after installation. Gemini feedback needs an internet connection and an API key.

## Try the sample

1. Start ResumeIQ and click **Use sample**.
2. The sample resume, target role, and example job description are filled in.
3. Leave **Add deeper AI feedback** switched off and click **Analyze resume**.
4. Review the checklist score, score breakdown, word count, matched terms, missing terms, strengths, and suggested improvements.
5. Click **Export review as TXT** to save the report.

Keyboard shortcuts: **Ctrl+O** opens the resume picker; **Ctrl+Enter** starts a scan.

The sample resume is fictional. It lets you demonstrate the project without using anyone's personal information.

## Score and keyword matching

The local score is calculated from contact details, recognised sections, impact evidence, resume length, and (when a target role or job description is supplied) detected job keywords. The dashboard shows the available points for each category. If no target is supplied, keyword points are left out of the score denominator and the keyword match is shown as unavailable.

ResumeIQ uses a small, editable keyword library and text rules. It does not parse employer-specific ATS systems, assess visual layout, or verify resume claims. A missing term is a suggestion to consider only when it truthfully describes the applicant's experience.

## Optional Gemini feedback

Gemini is optional; the offline scan remains available without a key. When enabled, ResumeIQ sends the extracted resume text and job description to Google's Gemini service. The key is held in app memory and is not written to a project file. The request opts out of Interactions API server-side conversation storage, but the resume text is still transmitted to Google and handled under the provider's terms. Use a sample or anonymised resume for demonstrations, and do not submit someone else's information without permission.

The default model is `gemini-3.8-flash`. You can select another compatible model by setting the `RESUMEIQ_GEMINI_MODEL` environment variable before launching the app. Model availability, account eligibility, quotas, data terms, and pricing can change; check [Google's current model information](https://ai.google.dev/gemini-api/docs/models) and [pricing](https://ai.google.dev/gemini-api/docs/pricing) before using a key. Never commit API keys to GitHub.

If the Gemini request fails, ResumeIQ still displays and exports the local scan. You can turn off AI feedback and continue offline.

## Supported documents and limitations

- **PDF:** text-based PDFs are supported. Scanned image-only PDFs need OCR, which is not included.
- **DOCX:** paragraphs and simple tables are read; complex layouts may not extract in reading order.
- **TXT:** UTF-8 text is supported.
- The app analyses extracted text and does not verify the truth of claims or represent every employer's screening system.

## Run checks

From the project folder:

```bat
python -m unittest -v test_core.py
```

The tests cover local scoring, keyword matching, regression cases for empty targets and impact evidence, PDF/DOCX extraction when their libraries are installed, and the stateless Gemini request through a mocked SDK response. They do not make a live Gemini API call.

## Project layout

```text
AI_Resume_Analyzer/
├── app.py                      # CustomTkinter desktop app
├── resume_core.py              # Extraction, local analysis, Gemini client
├── test_core.py                # Offline and mocked checks
├── requirements.txt            # Python dependencies
├── setup.bat                   # Windows environment setup
├── run.bat                     # Windows app launcher
├── sample_resume.txt           # Fictional sample resume
├── sample_job_description.txt  # Sample target role
├── PRESENTATION_GUIDE.md       # Demo script and viva notes
└── README.md                   # Setup, use, and limitations
```

## Common problems

**Python was not found or is too old** — Install Python 3.10 or newer, enable **Add Python to PATH**, then reopen the terminal and run `setup.bat` again.

**PDF shows no text** — It may be an image-only scan. Try a text-based PDF, DOCX, or TXT file.

**Gemini review fails** — Check the API key, selected model, account eligibility, internet access, and current quota/pricing. Turn off Gemini review to use the local scan.

**The app closes with an error** — Run `run.bat` from Command Prompt so the error remains visible.
