"""Small offline checks for the ResumeIQ analysis engine.
Run with: python -m unittest test_core.py
"""
import tempfile
import unittest
from types import ModuleType, SimpleNamespace
from pathlib import Path
from unittest.mock import patch

from resume_core import Document, fitz, gemini_review, local_resume_analysis, read_resume_file


class ResumeCoreTests(unittest.TestCase):
    def setUp(self):
        self.sample = read_resume_file(str(Path(__file__).with_name("sample_resume.txt")))

    def test_sample_resume_extracts_core_fields(self):
        result = local_resume_analysis(self.sample, "Junior Python Developer", "")
        self.assertTrue(result["email_found"])
        self.assertTrue(result["phone_found"])
        self.assertIn("Education", result["sections"])
        self.assertIn("Projects", result["sections"])
        self.assertIn("python", result["skills_found"])

    def test_score_is_within_expected_range(self):
        result = local_resume_analysis(self.sample, "Junior Python Developer", "")
        self.assertGreaterEqual(result["score"], 0)
        self.assertLessEqual(result["score"], 100)

    def test_job_description_changes_keyword_comparison(self):
        job_description = "Python SQL Flask Django Git REST API debugging"
        result = local_resume_analysis(self.sample, "Junior Python Developer", job_description)
        self.assertIn("python", result["matched_keywords"])
        self.assertIn("flask", result["missing_keywords"])

    def test_blank_resume_produces_helpful_feedback(self):
        result = local_resume_analysis("", "Web Developer", "")
        self.assertEqual(result["word_count"], 0)
        self.assertGreater(len(result["improvements"]), 0)

    def test_blank_target_does_not_fall_back_to_python_keywords(self):
        result = local_resume_analysis(self.sample, "", "")
        self.assertFalse(result["keyword_match_available"])
        self.assertEqual(result["matched_keywords"], [])
        self.assertIsNone(result["score_breakdown"]["Job keywords"]["max"])

    def test_generic_developer_role_does_not_assume_python(self):
        result = local_resume_analysis(self.sample, "Developer", "")
        self.assertNotIn("python", result["matched_keywords"])
        self.assertNotIn("python", result["missing_keywords"])

    def test_phone_numbers_and_dates_do_not_count_as_impact(self):
        resume = "JANE DOE\nEmail: jane@example.com | +1 555 123 4567\nExperience\n2022 - 2025"
        result = local_resume_analysis(resume, "", "")
        self.assertFalse(result["has_measurable_impact"])
        self.assertEqual(result["score_breakdown"]["Impact evidence"]["score"], 0)

    def test_measurable_bullet_is_counted_as_impact(self):
        result = local_resume_analysis("JANE DOE\nProjects\n- Reduced processing time by 20%.", "", "")
        self.assertTrue(result["has_measurable_impact"])

    def test_section_words_in_paragraphs_are_not_detected_as_headings(self):
        result = local_resume_analysis("I gained experience in projects and education technology.", "", "")
        self.assertEqual(result["sections"], [])

    def test_score_breakdown_excludes_unavailable_keyword_points(self):
        result = local_resume_analysis(self.sample, "", "")
        scored = [item for item in result["score_breakdown"].values() if item["max"] is not None]
        available = sum(item["max"] for item in scored)
        earned = sum(item["score"] for item in scored)
        self.assertEqual(result["score"], round(earned * 100 / available))

    def test_gemini_call_is_stateless_and_validates_response(self):
        fake_genai = ModuleType("google.genai")
        call_args = {}

        class FakeClient:
            def __init__(self, api_key):
                self.api_key = api_key
                self.interactions = SimpleNamespace(create=self.create)

            def create(self, **kwargs):
                call_args.update(kwargs)
                return SimpleNamespace(output_text='{"summary":"Review","strengths":["Clear projects"],"improvements":[],"keyword_suggestions":[],"bullet_rewrites":[]}')

        fake_genai.Client = FakeClient
        fake_google = ModuleType("google")
        fake_google.genai = fake_genai
        with patch.dict("sys.modules", {"google": fake_google, "google.genai": fake_genai}), patch.dict(
            "os.environ", {"RESUMEIQ_GEMINI_MODEL": "test-model"}
        ):
            result = gemini_review("test-key", "resume", "role", "job description")

        self.assertEqual(call_args["model"], "test-model")
        self.assertIs(call_args["store"], False)
        self.assertEqual(result["summary"], "Review")
        self.assertEqual(result["strengths"], ["Clear projects"])

    @unittest.skipIf(fitz is None, "PyMuPDF is not installed")
    def test_pdf_text_extraction(self):
        with tempfile.TemporaryDirectory() as folder:
            file_path = Path(folder) / "resume.pdf"
            pdf = fitz.open()
            page = pdf.new_page()
            page.insert_text((72, 72), "PDF RESUME SAMPLE - Python developer")
            pdf.save(file_path)
            pdf.close()
            extracted = read_resume_file(str(file_path))
            self.assertIn("Python developer", extracted)

    @unittest.skipIf(Document is None, "python-docx is not installed")
    def test_docx_text_extraction(self):
        with tempfile.TemporaryDirectory() as folder:
            file_path = Path(folder) / "resume.docx"
            document = Document()
            document.add_paragraph("DOCX RESUME SAMPLE - Data analyst")
            document.save(file_path)
            extracted = read_resume_file(str(file_path))
            self.assertIn("Data analyst", extracted)


if __name__ == "__main__":
    unittest.main(verbosity=2)
