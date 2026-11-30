import io
import zipfile
from pathlib import Path

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from scanner.models import ScanSession
from scanner.services import detect_magic_format, is_restricted_system_path, scan_backup_archive


class SecurityAndAuthTests(TestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(username='alice', password='StrongPassword123!')
        self.user_b = User.objects.create_user(username='bob', password='StrongPassword123!')

    def test_dashboard_requires_login(self):
        resp = self.client.get(reverse('dashboard:home'))
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/accounts/login/', resp.url)

    def test_user_isolation_on_scan_progress_api(self):
        scan_a = ScanSession.objects.create(user=self.user_a, source_type='upload', status='completed')
        self.client.login(username='bob', password='StrongPassword123!')
        resp = self.client.get(reverse('scanner:progress_api', args=[scan_a.id]))
        self.assertEqual(resp.status_code, 404)

    def test_restricted_system_paths_blocked(self):
        self.assertTrue(is_restricted_system_path(Path('C:\\Windows\\System32')))
        self.assertFalse(is_restricted_system_path(Path('C:\\Users\\mahad\\Pictures')))

    def test_magic_format_detection(self):
        self.assertEqual(detect_magic_format(b'\xff\xd8\xff\xe0\x00\x10JFIF'), ('image', 'JPEG'))
        self.assertEqual(detect_magic_format(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR'), ('image', 'PNG'))
        self.assertEqual(detect_magic_format(b'\x00\x00\x00\x18ftypmp42'), ('video', 'MP4'))

    def test_zip_slip_blocked(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w') as zf:
            zf.writestr('../../evil.jpg', b'\xff\xd8\xff\xe0fake')
        buf.seek(0)
        uploaded = SimpleUploadedFile('evil.zip', buf.read(), content_type='application/zip')
        session = scan_backup_archive(self.user_a, uploaded)
        self.assertEqual(session.status, 'failed')
        self.assertIn('Unsafe archive path', session.error_message)
