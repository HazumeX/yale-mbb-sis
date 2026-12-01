from datetime import date, time
from decimal import Decimal
from django.core.management.base import BaseCommand
from sis.models import (
    AcademicTerm,
    Announcement,
    ClassSchedule,
    DepartmentSettings,
    EnrollmentGrade,
    Faculty,
    Room,
    Section,
    StudentProfile,
    StudentRequest,
    Subject,
    User,
)


class Command(BaseCommand):
    help = 'Seed the Yale MBB Student Information System database with realistic demo records.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Clear existing SIS data before seeding.',
        )

    def handle(self, *args, **options):
        if options['reset']:
            StudentRequest.objects.all().delete()
            Announcement.objects.all().delete()
            EnrollmentGrade.objects.all().delete()
            ClassSchedule.objects.all().delete()
            StudentProfile.objects.all().delete()
            Faculty.objects.all().delete()
            Subject.objects.all().delete()
            Room.objects.all().delete()
            Section.objects.all().delete()
            AcademicTerm.objects.all().delete()
            User.objects.all().delete()

        # 1. Department Settings
        settings_obj = DepartmentSettings.get_solo()
        settings_obj.save()

        # 2. Academic Terms
        term_prev_1, _ = AcademicTerm.objects.get_or_create(
            academic_year='2024 - 2025', semester='1st Semester', defaults={'is_active': False}
        )
        term_prev_2, _ = AcademicTerm.objects.get_or_create(
            academic_year='2024 - 2025', semester='2nd Semester', defaults={'is_active': False}
        )
        term_curr_1, _ = AcademicTerm.objects.get_or_create(
            academic_year='2025 - 2026', semester='1st Semester', defaults={'is_active': True}
        )
        term_curr_2, _ = AcademicTerm.objects.get_or_create(
            academic_year='2025 - 2026', semester='2nd Semester', defaults={'is_active': False}
        )
        term_curr_1.is_active = True
        term_curr_1.save()

        # 3. Admin Account (matches screenshot: Elena_Vance / Department Administrator)
        admin_user, created = User.objects.get_or_create(
            username='Elena_Vance',
            defaults={
                'email': 'elena.vance@yale.edu',
                'first_name': 'Elena',
                'last_name': 'Vance',
                'role': User.ROLE_ADMIN,
                'display_title': 'Department Administrator',
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()

        # 4. Sections
        section_specs = [
            ('BSMBB - 1A', 1, 35),
            ('BSMBB - 1B', 1, 35),
            ('BSMBB - 2A', 2, 35),
            ('BSMBB - 3A', 3, 35),
            ('BSMBB - 3B', 3, 35),
            ('BSMBB - 4A', 4, 30),
        ]
        sections = {}
        for code, yr, cap in section_specs:
            sec, _ = Section.objects.get_or_create(code=code, defaults={'year_level': yr, 'capacity': cap})
            sections[code] = sec

        # 5. Faculty
        faculty_specs = [
            ('FAC-2018-001', 'Dr. Marcus Sterling', 'm.sterling@yale.edu', 'Molecular Biophysics and Biochemistry', 'Professor', 'Active', 18),
            ('FAC-2019-004', 'Dr. Evelyn Chen', 'e.chen@yale.edu', 'Molecular Biophysics and Biochemistry', 'Associate Professor', 'Active', 18),
            ('FAC-2020-011', 'Dr. Julian Hawthorne', 'j.hawthorne@yale.edu', 'Molecular Biophysics and Biochemistry', 'Assistant Professor', 'Active', 15),
            ('FAC-2021-019', 'Dr. Sofia Alverez', 's.alverez@yale.edu', 'Structural Biology', 'Associate Professor', 'Active', 18),
            ('FAC-2022-025', 'Prof. Nathaniel Brooks', 'n.brooks@yale.edu', 'Biochemistry', 'Instructor', 'Active', 15),
            ('FAC-2016-002', 'Dr. Arthur Pendelton', 'a.pendelton@yale.edu', 'Molecular Biophysics and Biochemistry', 'Professor', 'Inactive', 12),
        ]
        faculty_map = {}
        for eid, name, email, dept, pos, status, max_u in faculty_specs:
            f, _ = Faculty.objects.get_or_create(
                employee_id=eid,
                defaults={
                    'full_name': name,
                    'email': email,
                    'department': dept,
                    'position': pos,
                    'status': status,
                    'max_units': max_u,
                },
            )
            faculty_map[eid] = f

        # 6. Rooms
        room_specs = [
            ('SHM C-201', 'Sterling Hall of Medicine', 'Lecture Hall', 45),
            ('BASS 305', 'Bass Center for Molecular Biology', 'Biochemistry Lab', 30),
            ('KBL 110', 'Kline Biology Tower', 'Biophysics Lab', 28),
            ('YSC 214', 'Yale Science Building', 'Seminar Room', 35),
            ('BASS 102', 'Bass Center for Molecular Biology', 'Computational Lab', 32),
        ]
        rooms = {}
        for code, bldg, rtype, cap in room_specs:
            r, _ = Room.objects.get_or_create(
                code=code, defaults={'building': bldg, 'room_type': rtype, 'capacity': cap}
            )
            rooms[code] = r

        # 7. Subjects
        subject_specs = [
            ('MBB 101', 'Introduction to Molecular Biophysics', 3, 1, '1st Semester'),
            ('BIO 101', 'General Biology', 3, 1, '1st Semester'),
            ('CHEM 101', 'General Chemistry', 4, 1, '1st Semester'),
            ('MATH 115', 'Calculus of Functions for Life Sciences', 3, 1, '1st Semester'),
            ('MBB 102', 'Foundations of Cell Biochemistry', 3, 1, '2nd Semester'),
            ('MBB 201', 'Biophysical Chemistry & Thermodynamics', 3, 2, '1st Semester'),
            ('MBB 204', 'Organic Mechanisms in Biology', 4, 2, '1st Semester'),
            ('MBB 210', 'Molecular Genetics Laboratory', 3, 2, '1st Semester'),
            ('MBB 301', 'Macromolecular Structure & Folding', 3, 3, '1st Semester'),
            ('MBB 305', 'Enzymology & Metabolic Regulation', 3, 3, '1st Semester'),
            ('MBB 310', 'Spectroscopy & Structural Methods Lab', 4, 3, '1st Semester'),
            ('MBB 315', 'Computational Structural Biology', 3, 3, '2nd Semester'),
            ('MBB 320', 'Nucleic Acid Biochemistry', 3, 3, '2nd Semester'),
            ('MBB 401', 'Senior Molecular Biophysics Seminar', 3, 4, '1st Semester'),
            ('MBB 405', 'Membrane Proteins & Signal Transduction', 3, 4, '1st Semester'),
        ]
        subjects = {}
        for code, desc, units, yr, sem in subject_specs:
            s, _ = Subject.objects.get_or_create(
                code=code,
                defaults={'description': desc, 'units': units, 'year_level': yr, 'semester': sem},
            )
            subjects[code] = s

        # 8. Students (including Lyza Mae M. Miñoza from the screenshots!)
        student_specs = [
            # (sid, full_name, gender, email, contact, address, year, sec, adv, status, schol, stype, is_new, reg_date)
            ('23000707', 'Lyza Mae M. Miñoza', 'Female', 'lyzaminoza@gmail.com', '+1 (203) 555-0148', '215 Prospect St, New Haven, CT', 3, 'BSMBB - 3A', 'FAC-2018-001', 'Active', 'Yale Science Merit Scholar', 'Regular', False, date(2023, 8, 22)),
            ('25001234', 'Lucas Gabriel Santos', 'Male', 'lucas.santos@yale.edu', '+1 (203) 555-0192', '120 York St, New Haven, CT', 3, 'BSMBB - 3A', 'FAC-2018-001', 'Active', 'Dean’s Honors List', 'Regular', False, date(2023, 8, 24)),
            ('23000812', 'Clara Beatrice Reyes', 'Female', 'clara.reyes@yale.edu', '+1 (203) 555-0134', '88 Whitney Ave, New Haven, CT', 3, 'BSMBB - 3A', 'FAC-2019-004', 'Active', 'MBB Research Fellow', 'Regular', False, date(2023, 8, 25)),
            ('23000905', 'Ethan Cole Mercer', 'Male', 'ethan.mercer@yale.edu', '+1 (203) 555-0177', '44 Elm St, New Haven, CT', 3, 'BSMBB - 3B', 'FAC-2019-004', 'Active', '', 'Regular', False, date(2023, 8, 26)),
            ('25002101', 'Hannah Linnea Park', 'Female', 'hannah.park@yale.edu', '+1 (203) 555-0115', '310 College St, New Haven, CT', 1, 'BSMBB - 1A', 'FAC-2020-011', 'Active', 'Bulldog Entrance Grant', 'Regular', True, date(2025, 8, 18)),
            ('25002104', 'Mateo Andres Cruz', 'Male', 'mateo.cruz@yale.edu', '+1 (203) 555-0162', '52 Grove St, New Haven, CT', 1, 'BSMBB - 1A', 'FAC-2020-011', 'Active', '', 'Regular', True, date(2025, 8, 19)),
            ('25002109', 'Amina Zahra Patel', 'Female', 'amina.patel@yale.edu', '+1 (203) 555-0183', '19 Hillhouse Ave, New Haven, CT', 1, 'BSMBB - 1A', 'FAC-2022-025', 'Active', 'STEM Excellence Scholar', 'Regular', True, date(2025, 8, 19)),
            ('25002115', 'Noah Benjamin Walsh', 'Male', 'noah.walsh@yale.edu', '+1 (203) 555-0141', '73 Sachem St, New Haven, CT', 1, 'BSMBB - 1B', 'FAC-2022-025', 'Active', '', 'Regular', True, date(2025, 8, 20)),
            ('24001510', 'Sophia Grace Navarro', 'Female', 'sophia.navarro@yale.edu', '+1 (203) 555-0128', '104 Chapel St, New Haven, CT', 2, 'BSMBB - 2A', 'FAC-2021-019', 'Active', 'Yale Science Merit Scholar', 'Regular', False, date(2024, 8, 20)),
            ('24001522', 'Daniel Jin-Woo Kim', 'Male', 'daniel.kim@yale.edu', '+1 (203) 555-0155', '65 Temple St, New Haven, CT', 2, 'BSMBB - 2A', 'FAC-2021-019', 'Active', '', 'Regular', False, date(2024, 8, 21)),
            ('24001538', 'Isabelle Marie Laurent', 'Female', 'isabelle.laurent@yale.edu', '+1 (203) 555-0169', '29 High St, New Haven, CT', 2, 'BSMBB - 2A', 'FAC-2021-019', 'Active', '', 'Irregular', False, date(2024, 8, 23)),
            ('22000401', 'Gabriel Owen Thorne', 'Male', 'gabriel.thorne@yale.edu', '+1 (203) 555-0107', '155 Edwards St, New Haven, CT', 4, 'BSMBB - 4A', 'FAC-2018-001', 'Active', 'Senior Thesis Fellowship', 'Regular', False, date(2022, 8, 24)),
            ('22000418', 'Maya Aliyah Okafor', 'Female', 'maya.okafor@yale.edu', '+1 (203) 555-0199', '92 Mansfield St, New Haven, CT', 4, 'BSMBB - 4A', 'FAC-2019-004', 'Active', 'Yale Science Merit Scholar', 'Regular', False, date(2022, 8, 25)),
            ('22000430', 'Liam Sebastian Frost', 'Male', 'liam.frost@yale.edu', '+1 (203) 555-0122', '14 Park St, New Haven, CT', 4, 'BSMBB - 4A', 'FAC-2018-001', 'Inactive', '', 'Irregular', False, date(2022, 8, 26)),
        ]

        students = {}
        for sid, name, gender, email, contact, addr, yr, sec_code, adv_id, status, schol, stype, is_new, reg_dt in student_specs:
            u, u_created = User.objects.get_or_create(
                username=sid,
                defaults={
                    'email': email,
                    'first_name': name.split()[0],
                    'last_name': name.split()[-1],
                    'role': User.ROLE_STUDENT,
                    'display_title': sec_code,
                },
            )
            if u_created:
                u.set_password('student123')
                u.save()
            sp, _ = StudentProfile.objects.get_or_create(
                student_id=sid,
                defaults={
                    'user': u,
                    'full_name': name,
                    'gender': gender,
                    'email': email,
                    'contact': contact,
                    'address': addr,
                    'year_level': yr,
                    'section': sections[sec_code],
                    'advisor': faculty_map[adv_id],
                    'status': status,
                    'scholarship': schol,
                    'student_type': stype,
                    'is_new_this_semester': is_new,
                    'date_registered': reg_dt,
                },
            )
            students[sid] = sp

        # 9. Class Schedules (active 1st Sem + 2nd Sem)
        schedule_specs = [
            # BSMBB - 3A (Lyza Mae's section - 1st Sem)
            ('MBB 301', 'BSMBB - 3A', 'FAC-2018-001', 'SHM C-201', term_curr_1, 'Monday', time(8, 0), time(9, 30), 'blue'),
            ('MBB 305', 'BSMBB - 3A', 'FAC-2019-004', 'YSC 214', term_curr_1, 'Tuesday', time(9, 0), time(10, 30), 'green'),
            ('MBB 310', 'BSMBB - 3A', 'FAC-2021-019', 'BASS 305', term_curr_1, 'Wednesday', time(10, 0), time(12, 0), 'purple'),
            ('MBB 101', 'BSMBB - 3A', 'FAC-2018-001', 'SHM C-201', term_curr_1, 'Thursday', time(11, 0), time(12, 30), 'amber'),
            ('BIO 101', 'BSMBB - 3A', 'FAC-2020-011', 'KBL 110', term_curr_1, 'Friday', time(8, 0), time(9, 30), 'teal'),
            ('CHEM 101', 'BSMBB - 3A', 'FAC-2022-025', 'BASS 305', term_curr_1, 'Thursday', time(14, 0), time(16, 0), 'rose'),
            # BSMBB - 3A (2nd Sem)
            ('MBB 315', 'BSMBB - 3A', 'FAC-2021-019', 'BASS 102', term_curr_2, 'Monday', time(9, 0), time(10, 30), 'blue'),
            ('MBB 320', 'BSMBB - 3A', 'FAC-2019-004', 'SHM C-201', term_curr_2, 'Wednesday', time(11, 0), time(12, 30), 'green'),
            # BSMBB - 1A (1st Sem)
            ('MBB 101', 'BSMBB - 1A', 'FAC-2020-011', 'SHM C-201', term_curr_1, 'Monday', time(10, 0), time(11, 30), 'blue'),
            ('BIO 101', 'BSMBB - 1A', 'FAC-2022-025', 'KBL 110', term_curr_1, 'Tuesday', time(8, 0), time(9, 30), 'green'),
            ('CHEM 101', 'BSMBB - 1A', 'FAC-2022-025', 'BASS 305', term_curr_1, 'Wednesday', time(13, 0), time(15, 0), 'purple'),
            ('MATH 115', 'BSMBB - 1A', 'FAC-2020-011', 'YSC 214', term_curr_1, 'Friday', time(10, 0), time(11, 30), 'amber'),
            # BSMBB - 2A (1st Sem)
            ('MBB 201', 'BSMBB - 2A', 'FAC-2019-004', 'YSC 214', term_curr_1, 'Monday', time(13, 0), time(14, 30), 'teal'),
            ('MBB 204', 'BSMBB - 2A', 'FAC-2021-019', 'BASS 305', term_curr_1, 'Tuesday', time(13, 0), time(15, 0), 'blue'),
            ('MBB 210', 'BSMBB - 2A', 'FAC-2021-019', 'KBL 110', term_curr_1, 'Thursday', time(9, 0), time(11, 0), 'purple'),
            # BSMBB - 4A (1st Sem)
            ('MBB 401', 'BSMBB - 4A', 'FAC-2018-001', 'YSC 214', term_curr_1, 'Tuesday', time(10, 0), time(11, 30), 'amber'),
            ('MBB 405', 'BSMBB - 4A', 'FAC-2019-004', 'SHM C-201', term_curr_1, 'Thursday', time(13, 0), time(14, 30), 'green'),
        ]
        for subj_c, sec_c, fac_id, room_c, term, day, st, et, col in schedule_specs:
            ClassSchedule.objects.get_or_create(
                subject=subjects[subj_c],
                section=sections[sec_c],
                academic_term=term,
                day_of_week=day,
                start_time=st,
                defaults={
                    'faculty': faculty_map[fac_id],
                    'room': rooms[room_c],
                    'end_time': et,
                    'color_tag': col,
                },
            )

        # 10. Enrollment Grades
        grade_specs = [
            # Lyza Mae M. Miñoza - 2025-2026 1st Sem (includes exact 3 subjects & grades from screenshot + 3rd yr MBB)
            ('23000707', 'MBB 101', term_curr_1, Decimal('92.00'), Decimal('93.00')),   # -> 92.7 -> 1.50
            ('23000707', 'BIO 101', term_curr_1, Decimal('89.00'), Decimal('90.00')),   # -> 89.7 -> 1.75
            ('23000707', 'CHEM 101', term_curr_1, Decimal('86.00'), Decimal('87.00')),  # -> 86.7 -> 2.00
            ('23000707', 'MBB 301', term_curr_1, Decimal('95.00'), Decimal('96.00')),   # -> 95.7 -> 1.25
            ('23000707', 'MBB 305', term_curr_1, Decimal('93.00'), Decimal('94.50')),   # -> 94.05 -> 1.25
            ('23000707', 'MBB 310', term_curr_1, Decimal('91.00'), Decimal('92.50')),   # -> 92.05 -> 1.50
            # Lyza Mae prior terms (for GWA progression chart!)
            ('23000707', 'MBB 201', term_prev_1, Decimal('89.00'), Decimal('90.00')),
            ('23000707', 'MBB 204', term_prev_1, Decimal('87.00'), Decimal('88.50')),
            ('23000707', 'MBB 210', term_prev_2, Decimal('92.00'), Decimal('94.00')),
            ('23000707', 'MBB 102', term_prev_2, Decimal('90.00'), Decimal('91.50')),
            # Other students for rich Grade Distribution & GWA Summary charts
            ('25001234', 'MBB 301', term_curr_1, Decimal('96.00'), Decimal('98.00')),   # 1.00
            ('25001234', 'MBB 305', term_curr_1, Decimal('94.00'), Decimal('95.00')),   # 1.25
            ('25001234', 'MBB 310', term_curr_1, Decimal('92.00'), Decimal('94.00')),   # 1.50
            ('23000812', 'MBB 301', term_curr_1, Decimal('94.00'), Decimal('95.00')),   # 1.25
            ('23000812', 'MBB 305', term_curr_1, Decimal('88.00'), Decimal('90.00')),   # 1.75
            ('23000812', 'MBB 310', term_curr_1, Decimal('90.00'), Decimal('91.00')),   # 1.75
            ('23000905', 'MBB 301', term_curr_1, Decimal('80.00'), Decimal('83.00')),   # 2.25
            ('23000905', 'MBB 305', term_curr_1, Decimal('77.00'), Decimal('79.00')),   # 2.75
            ('25002101', 'MBB 101', term_curr_1, Decimal('95.00'), Decimal('96.00')),   # 1.25
            ('25002101', 'BIO 101', term_curr_1, Decimal('93.00'), Decimal('95.00')),   # 1.25
            ('25002101', 'CHEM 101', term_curr_1, Decimal('91.00'), Decimal('92.00')),  # 1.50
            ('25002104', 'MBB 101', term_curr_1, Decimal('83.00'), Decimal('85.00')),   # 2.25
            ('25002104', 'BIO 101', term_curr_1, Decimal('81.00'), Decimal('82.00')),   # 2.50
            ('25002109', 'MBB 101', term_curr_1, Decimal('97.00'), Decimal('98.00')),   # 1.00
            ('25002109', 'CHEM 101', term_curr_1, Decimal('94.00'), Decimal('95.00')),  # 1.25
            ('25002115', 'MBB 101', term_curr_1, Decimal('72.00'), Decimal('71.00')),   # 5.00 Failed
            ('25002115', 'BIO 101', term_curr_1, Decimal('78.00'), Decimal('76.00')),   # 2.75
            ('24001510', 'MBB 201', term_curr_1, Decimal('93.00'), Decimal('94.50')),   # 1.25
            ('24001510', 'MBB 204', term_curr_1, Decimal('91.00'), Decimal('92.00')),   # 1.50
            ('24001522', 'MBB 201', term_curr_1, Decimal('85.00'), Decimal('87.00')),   # 2.00
            ('24001522', 'MBB 204', term_curr_1, Decimal('82.00'), Decimal('84.00')),   # 2.25
            ('24001538', 'MBB 201', term_curr_1, Decimal('76.00'), Decimal('77.00')),   # 2.75
            ('22000401', 'MBB 401', term_curr_1, Decimal('96.00'), Decimal('97.50')),   # 1.00
            ('22000401', 'MBB 405', term_curr_1, Decimal('94.00'), Decimal('95.00')),   # 1.25
            ('22000418', 'MBB 401', term_curr_1, Decimal('92.00'), Decimal('94.00')),   # 1.50
            ('22000418', 'MBB 405', term_curr_1, Decimal('90.00'), Decimal('91.50')),   # 1.50
        ]
        for sid, subj_c, term, mid, fin in grade_specs:
            eg, created_eg = EnrollmentGrade.objects.get_or_create(
                student=students[sid],
                subject=subjects[subj_c],
                academic_term=term,
                defaults={'midterm_score': mid, 'final_score': fin},
            )
            if not created_eg:
                eg.midterm_score = mid
                eg.final_score = fin
                eg.save()

        # 11. Announcements
        announcement_specs = [
            (
                '1st Semester Final Examination Schedule Released',
                'The official final examination timetable for Academic Year 2025 - 2026 (1st Semester) is now published. Please check your Class Schedule tab for assigned rooms and proctor notes.',
                'Academic',
                'All',
                True,
            ),
            (
                'Mandatory Biochemistry Lab Safety & Cryo-EM Orientation',
                'All 3rd Year BSMBB students enrolled in MBB 310 must complete the Bass Center safety briefing before accessing spectrometer instrumentation.',
                'Urgent',
                '3rd Year',
                True,
            ),
            (
                'Annual Yale MBB Undergraduate Research Symposium',
                'Submit your poster abstracts by Friday 5:00 PM at the Department Office. Top presentations qualify for summer research stipends.',
                'Event',
                'All',
                False,
            ),
            (
                'Advising Week & 2nd Semester Pre-Registration',
                'Schedule a 15-minute advising check-in with your assigned faculty advisor to finalize course loads for the upcoming semester.',
                'Schedule',
                'All',
                False,
            ),
            (
                'Welcome Orientation for Freshmen MBB Cohort',
                'First-year BSMBB students are invited to the Sterling Hall Atrium mixer with faculty mentors and peer tutors.',
                'General',
                '1st Year',
                False,
            ),
        ]
        for title, content, cat, audience, pinned in announcement_specs:
            Announcement.objects.get_or_create(
                title=title,
                defaults={
                    'content': content,
                    'category': cat,
                    'target_audience': audience,
                    'author': admin_user,
                    'is_pinned': pinned,
                },
            )

        # 12. Student Requests
        request_specs = [
            ('23000707', 'Enrollment Verification', 'Requesting an official certificate of enrollment for Yale Science Merit scholarship renewal.', 'Pending'),
            ('25002104', 'Advisor Change', 'Requesting transfer of academic advisor to Dr. Evelyn Chen to align with protein folding research interest.', 'Pending'),
            ('24001538', 'Grade Review', 'Requesting re-check of MBB 201 midterm lab score entry.', 'Pending'),
            ('22000401', 'Transcript Request', 'Official partial transcript for graduate school fellowship application.', 'Approved'),
        ]
        for sid, rtype, details, st in request_specs:
            StudentRequest.objects.get_or_create(
                student=students[sid],
                request_type=rtype,
                defaults={'details': details, 'status': st},
            )

        self.stdout.write(self.style.SUCCESS('Successfully seeded Yale MBB SIS database!'))
        self.stdout.write('  Admin login   -> Username: Elena_Vance | Password: admin123')
        self.stdout.write('  Student login -> Student ID: 23000707  | Password: student123')
