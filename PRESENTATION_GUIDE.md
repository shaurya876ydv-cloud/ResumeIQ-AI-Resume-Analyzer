# ResumeIQ — Practical Presentation Guide

## Project introduction (about 30 seconds)

“Good morning. My project is ResumeIQ, an AI Resume Analyzer built as a Python desktop application. It helps students and job seekers review a resume before applying for an opportunity. It extracts resume text, checks important sections and role-related keywords, and provides strengths and improvement suggestions. It also has an optional Gemini-powered review for deeper writing feedback.”

## Live demo (about 2 minutes)

1. Open the app and explain the dashboard: “This is the main desktop interface. The user can upload a PDF, Word document, or text resume.”
2. Click **Use sample**: “I have included a fictional sample resume, so the demonstration does not need anyone's personal details.”
3. Point to **Target role**: “The user can enter a target job title and paste a job description. The scanner uses these to check relevant keywords.”
4. Leave Gemini switched off for a reliable first demo, then click **Analyze resume**.
5. Explain the three cards:
   - “The readiness estimate is a transparent checklist based on contact details, sections, role keywords when supplied, impact evidence, and resume length. It is not an employer ATS score.”
   - “The score breakdown shows each category's points. Without a target role or job description, keyword points are excluded from the total.”
   - “Role keyword details show which detected terms are present and which are missing. A missing term is only a suggestion if it accurately describes the applicant.”
   - “Word count gives a quick idea of resume length.”
6. Read one strength and one improvement from the results panels.
7. Click **Export review as TXT** and show the generated report.
8. Explain that Gemini review is optional. When enabled, resume text is sent to Google's service; the request opts out of Interactions API conversation storage. Do not use private resumes for demos.

## How it works (simple technical explanation)

1. **Frontend:** CustomTkinter creates the desktop window, sidebar, cards, fields, and buttons.
2. **File handling:** PyMuPDF reads text from PDF files; python-docx reads Word documents; Python's built-in file tools read TXT files.
3. **Local analysis:** Python regular expressions and keyword matching find contact details, sections, skills, action verbs, numbers, and role terms.
4. **AI feature:** When enabled with an API key, the Google Gen AI SDK sends extracted text to Gemini for writing suggestions. The app uses a stateless Interactions API request and validates the returned fields; if the request fails, the local scan is still shown.
5. **Export:** Python writes the review into a text report.

## Viva questions and easy answers

**1. What is Artificial Intelligence?**  
Artificial Intelligence is a field of computing that aims to make computer systems perform tasks that normally require human-like intelligence, such as understanding language or identifying patterns.

**2. What is the purpose of your project?**  
It helps users identify missing resume sections, check role-related keywords, and improve the clarity of their resume.

**3. Which programming language did you use?**  
Python, because it is beginner-friendly and has libraries for desktop interfaces, document reading, and AI integration.

**4. What is CustomTkinter?**  
CustomTkinter is a Python library used to create modern-looking desktop interfaces using Tkinter concepts.

**5. What is an API?**  
An API is a way for two software applications to communicate and exchange information.

**6. What is Gemini doing in this project?**  
Gemini provides optional natural-language feedback, such as strengths, improvements, keyword suggestions, and examples of clearer resume bullet points. The resume text is sent to Google's service only when the feature is enabled.

**7. Does the project work without the internet?**  
After setup, the local resume scan works without the internet. Gemini review requires an internet connection.

**8. What is ATS?**  
ATS stands for Applicant Tracking System. Employers may use such systems to organise applications and search resume information.

**9. Is the score a guarantee of selection?**  
No. It is only a checklist-based estimate created for this project. It cannot predict an employer's decision or represent every ATS.

**10. What are the limitations?**  
Scanned image-only PDFs may not provide readable text. The tool cannot verify whether resume claims are true, and its keyword list is limited.

**11. How can this project be improved?**  
Future work could add OCR for scanned PDFs, broader keyword coverage, a resume preview, and more detailed document-layout checks.

## Important presentation tip

Use the included fictional sample resume for the practical. It makes the demo repeatable and avoids exposing private contact information. Do not describe the score as a guaranteed ATS score or job-selection prediction.
