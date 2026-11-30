import io
from PIL import Image
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from ai_engine.services import evaluate_recovery_feasibility
from duplicate_detector.models import DuplicateGroup
from reports.services import generate_pdf_report
from scanner.services import process_uploaded_files


def _make_png_bytes(color=(30, 120, 220)) -> bytes:
    buf = io.BytesIO()
    img = Image.new('RGB', (120, 90), color=color)
    img.save(buf, format='PNG')
    return buf.getvalue()


class AnalysisAndFeasibilityTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='student', password='StrongPassword123!')

    def test_valid_and_corrupted_image_upload_pipeline(self):
        valid_png = SimpleUploadedFile('photo1.png', _make_png_bytes(), content_type='image/png')
        duplicate_png = SimpleUploadedFile('photo1_copy.png', _make_png_bytes(), content_type='image/png')
        corrupted_jpg = SimpleUploadedFile('broken.jpg', b'\xff\xd8\xff\xe0corrupted-bytes', content_type='image/jpeg')

        session = process_uploaded_files(self.user, [valid_png, duplicate_png, corrupted_jpg])
        self.assertEqual(session.status, 'completed')
        self.assertEqual(session.photos_found, 3)
        self.assertEqual(session.valid_files, 2)
        self.assertEqual(session.corrupted_files, 1)
        self.assertTrue(DuplicateGroup.objects.filter(user=self.user, group_type='exact_sha256').exists())

        report = generate_pdf_report(self.user, scan_session=session)
        self.assertTrue(report.pdf_file.name.endswith('.pdf'))
        self.assertEqual(report.total_files, 3)

    def test_recovery_feasibility_categories(self):
        cat_ok, _ = evaluate_recovery_feasibility('sd_card', '', False, True, True, False)
        self.assertEqual(cat_ok, 'accessible_file')

        cat_backup, _ = evaluate_recovery_feasibility('android_internal', '14', True, False, False, False)
        self.assertEqual(cat_backup, 'backup_available')

        cat_unlikely, _ = evaluate_recovery_feasibility('android_internal', '14', False, False, False, False)
        self.assertEqual(cat_unlikely, 'unlikely_unsupported')
