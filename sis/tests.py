from decimal import Decimal
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from sis.models import (
    AcademicTerm,
    Announcement,
    EnrollmentGrade,
    StudentProfile,
    Subject,
    User,
)


class YaleMBBSISTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_sis')

    def test_auth_pages_render(self):
        for url in [reverse('login'), f"{reverse('login')}?role=admin", reverse('register')]:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200)

    def test_student_login_and_all_student_pages(self):
        resp = self.client.post(
            reverse('login'),
            {'login_role': 'student', 'username': '23000707', 'password': 'student123'},
        )
        self.assertRedirects(resp, reverse('student_dashboard'))

        for name in [
            'student_dashboard',
            'student_profile',
            'student_grades',
            'student_schedule',
            'student_announcements',
        ]:
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 200, f'Failed on {name}')

        # Student should not access admin dashboard
        r_admin = self.client.get(reverse('admin_dashboard'))
        self.assertRedirects(r_admin, reverse('student_dashboard'))

    def test_admin_login_and_all_admin_pages(self):
        resp = self.client.post(
            reverse('login'),
            {'login_role': 'admin', 'username': 'Elena_Vance', 'password': 'admin123'},
        )
        self.assertRedirects(resp, reverse('admin_dashboard'))

        for name in [
            'admin_dashboard',
            'admin_students',
            'admin_faculty',
            'admin_grades',
            'admin_schedule',
            'admin_announcements',
            'admin_reports',
            'admin_requests',
            'admin_settings',
        ]:
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 200, f'Failed on {name}')

    def test_grade_computation_and_gwa(self):
        student = StudentProfile.objects.get(student_id='23000707')
        term = AcademicTerm.get_active()
        gwa = student.compute_gwa(term)
        self.assertIsNotNone(gwa)
        self.assertTrue(Decimal('1.00') <= gwa <= Decimal('2.50'))

    def test_admin_can_post_announcement_and_export_csv(self):
        self.client.login(username='Elena_Vance', password='admin123')
        before = Announcement.objects.count()
        self.client.post(
            reverse('admin_announcements'),
            {
                'action': 'create',
                'title': 'Biophysics Lab Hours Extended',
                'category': 'Academic',
                'target_audience': 'All',
                'content': 'Bass Center lab will remain open until 8:00 PM.',
                'is_pinned': 'on',
            },
        )
        self.assertEqual(Announcement.objects.count(), before + 1)

        csv_resp = self.client.get(f"{reverse('admin_reports')}?export=gwa_csv")
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn('text/csv', csv_resp['Content-Type'])
