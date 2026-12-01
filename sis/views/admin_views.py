import csv
import json
from decimal import Decimal, InvalidOperation
from django.contrib import messages
from django.db.models import Count, Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from sis.decorators import admin_required
from sis.forms import (
    ClassScheduleForm,
    FacultyForm,
    GradeEncodeForm,
    RoomForm,
    StudentProfileAdminForm,
)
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
    YEAR_LEVEL_CHOICES,
)

ADMIN_SCHEDULE_HOURS = [
    (7, '7:00 AM - 8:00 AM'),
    (8, '8:00 AM - 9:00 AM'),
    (9, '9:00 AM - 10:00 AM'),
    (10, '10:00 AM - 11:00 AM'),
    (11, '11:00 AM - 12:00 PM'),
    (12, '12:00 PM - 1:00 PM'),
    (13, '1:00 PM - 2:00 PM'),
    (14, '2:00 PM - 3:00 PM'),
    (15, '3:00 PM - 4:00 PM'),
    (16, '4:00 PM - 5:00 PM'),
]

ADMIN_WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']


@admin_required
def admin_dashboard(request):
    active_term = AcademicTerm.get_active()
    current_students = StudentProfile.objects.filter(status='Active').count()
    new_students_sem = StudentProfile.objects.filter(is_new_this_semester=True).count()
    faculty_count = Faculty.objects.filter(status='Active').count()
    active_classes = ClassSchedule.objects.filter(academic_term=active_term).count()
    pending_requests = StudentRequest.objects.filter(status='Pending').count()

    # Student distribution by year level
    yr_counts = {1: 0, 2: 0, 3: 0, 4: 0}
    for row in StudentProfile.objects.values('year_level').annotate(c=Count('id')):
        if row['year_level'] in yr_counts:
            yr_counts[row['year_level']] = row['c']

    year_labels = ['1st Year', '2nd Year', '3rd Year', '4th Year']
    year_values = [yr_counts[1], yr_counts[2], yr_counts[3], yr_counts[4]]

    recent_enrollments = StudentProfile.objects.select_related('section').order_by('-date_registered', '-id')[:6]
    recent_announcements = Announcement.objects.all()[:4]

    # Quick action forms for modals
    assign_students = StudentProfile.objects.select_related('advisor', 'section').all()
    active_faculty = Faculty.objects.filter(status='Active')

    if request.method == 'POST' and request.POST.get('action') == 'assign_advisor':
        sid = request.POST.get('student_pk')
        fid = request.POST.get('faculty_pk')
        sp = get_object_or_404(StudentProfile, pk=sid)
        fac = get_object_or_404(Faculty, pk=fid) if fid else None
        sp.advisor = fac
        sp.save(update_fields=['advisor'])
        messages.success(request, f'Assigned {fac.full_name if fac else "None"} as advisor for {sp.full_name}.')
        return redirect('admin_dashboard')

    return render(
        request,
        'admin_portal/dashboard.html',
        {
            'nav_active': 'dashboard',
            'current_students': current_students,
            'new_students_sem': new_students_sem,
            'faculty_count': faculty_count,
            'active_classes': active_classes,
            'pending_requests': pending_requests,
            'year_labels_json': json.dumps(year_labels),
            'year_values_json': json.dumps(year_values),
            'recent_enrollments': recent_enrollments,
            'recent_announcements': recent_announcements,
            'assign_students': assign_students,
            'active_faculty': active_faculty,
        },
    )


@admin_required
def admin_students(request):
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create':
            form = StudentProfileAdminForm(request.POST)
            if form.is_valid():
                sp = form.save(commit=False)
                cfg = DepartmentSettings.get_solo()
                raw_pw = form.cleaned_data.get('password') or 'student123'
                parts = sp.full_name.split()
                if User.objects.filter(username=sp.student_id).exists():
                    messages.error(request, f'User with ID {sp.student_id} already exists.')
                else:
                    u = User.objects.create_user(
                        username=sp.student_id,
                        email=sp.email,
                        password=raw_pw,
                        first_name=parts[0] if parts else sp.full_name,
                        last_name=parts[-1] if len(parts) > 1 else '',
                        role=User.ROLE_STUDENT,
                        display_title=sp.section.code if sp.section else 'Student',
                    )
                    sp.user = u
                    sp.course = cfg.program_name
                    sp.program = cfg.program_short
                    sp.major = cfg.major_name
                    sp.save()
                    messages.success(request, f'Student {sp.full_name} ({sp.student_id}) created.')
            else:
                for field, errs in form.errors.items():
                    for e in errs:
                        messages.error(request, f'{field}: {e}')
            return redirect('admin_students')

        elif action == 'edit':
            pk = request.POST.get('student_pk')
            sp = get_object_or_404(StudentProfile, pk=pk)
            form = StudentProfileAdminForm(request.POST, instance=sp)
            if form.is_valid():
                sp = form.save()
                sp.user.email = sp.email
                sp.user.username = sp.student_id
                sp.user.display_title = sp.section.code if sp.section else 'Student'
                if form.cleaned_data.get('password'):
                    sp.user.set_password(form.cleaned_data['password'])
                sp.user.save()
                messages.success(request, f'Updated student record for {sp.full_name}.')
            else:
                messages.error(request, 'Could not update student record. Please check the fields.')
            return redirect('admin_students')

        elif action == 'delete':
            pk = request.POST.get('student_pk')
            sp = get_object_or_404(StudentProfile, pk=pk)
            name = sp.full_name
            user = sp.user
            sp.delete()
            user.delete()
            messages.warning(request, f'Deleted student record: {name}.')
            return redirect('admin_students')

    q = request.GET.get('q', '').strip()
    year_filter = request.GET.get('year_level', '').strip()
    section_filter = request.GET.get('section', '').strip()

    all_students = StudentProfile.objects.select_related('section', 'advisor')
    filtered = all_students
    if q:
        filtered = filtered.filter(Q(student_id__icontains=q) | Q(full_name__icontains=q) | Q(email__icontains=q))
    if year_filter:
        filtered = filtered.filter(year_level=int(year_filter))
    if section_filter:
        filtered = filtered.filter(section_id=int(section_filter))

    # Export CSV if requested
    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="yale_mbb_students.csv"'
        writer = csv.writer(response)
        writer.writerow(['Student ID', 'Full Name', 'Gender', 'Email', 'Year Level', 'Section', 'Advisor', 'Status', 'Date Registered'])
        for s in filtered:
            writer.writerow([
                s.student_id, s.full_name, s.gender, s.email,
                s.get_year_level_display(), s.section.code if s.section else '',
                s.advisor.full_name if s.advisor else '', s.status, s.date_registered,
            ])
        return response

    stats = {
        'total': all_students.count(),
        'male': all_students.filter(gender='Male').count(),
        'female': all_students.filter(gender='Female').count(),
        'new_sem': all_students.filter(is_new_this_semester=True).count(),
        'inactive': all_students.exclude(status='Active').count(),
    }

    return render(
        request,
        'admin_portal/students.html',
        {
            'nav_active': 'students',
            'students': filtered,
            'stats': stats,
            'sections': Section.objects.all(),
            'faculty_list': Faculty.objects.filter(status='Active'),
            'year_choices': YEAR_LEVEL_CHOICES,
            'q': q,
            'year_filter': year_filter,
            'section_filter': section_filter,
            'create_form': StudentProfileAdminForm(),
        },
    )


@admin_required
def admin_faculty(request):
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create':
            form = FacultyForm(request.POST)
            if form.is_valid():
                fac = form.save()
                messages.success(request, f'Added faculty member: {fac.full_name}.')
            else:
                messages.error(request, 'Error adding faculty. Ensure Employee ID is unique.')
            return redirect('admin_faculty')
        elif action == 'edit':
            fac = get_object_or_404(Faculty, pk=request.POST.get('faculty_pk'))
            form = FacultyForm(request.POST, instance=fac)
            if form.is_valid():
                form.save()
                messages.success(request, f'Updated faculty member: {fac.full_name}.')
            return redirect('admin_faculty')
        elif action == 'delete':
            fac = get_object_or_404(Faculty, pk=request.POST.get('faculty_pk'))
            name = fac.full_name
            fac.delete()
            messages.warning(request, f'Removed faculty member: {name}.')
            return redirect('admin_faculty')

    q = request.GET.get('q', '').strip()
    dept_filter = request.GET.get('department', '').strip()
    status_filter = request.GET.get('status', '').strip()

    all_faculty = Faculty.objects.all()
    filtered = all_faculty
    if q:
        filtered = filtered.filter(
            Q(full_name__icontains=q) | Q(employee_id__icontains=q) | Q(department__icontains=q)
        )
    if dept_filter:
        filtered = filtered.filter(department=dept_filter)
    if status_filter:
        filtered = filtered.filter(status=status_filter)

    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="yale_mbb_faculty.csv"'
        writer = csv.writer(response)
        writer.writerow(['Employee ID', 'Full Name', 'Email', 'Department', 'Position', 'Status', 'Max Units'])
        for f in filtered:
            writer.writerow([f.employee_id, f.full_name, f.email, f.department, f.position, f.status, f.max_units])
        return response

    active_term = AcademicTerm.get_active()
    load_rows = []
    for f in all_faculty.filter(status='Active'):
        scheds = ClassSchedule.objects.filter(faculty=f, academic_term=active_term).select_related('subject')
        units = sum(s.subject.units for s in scheds)
        load_rows.append({
            'faculty': f,
            'classes_count': scheds.count(),
            'units': units,
            'advisees_count': f.advisees.count(),
            'utilization': min(100, int((units / f.max_units) * 100)) if f.max_units else 0,
        })

    departments = list(Faculty.objects.values_list('department', flat=True).distinct().order_by('department'))

    return render(
        request,
        'admin_portal/faculty.html',
        {
            'nav_active': 'faculty',
            'faculty_list': filtered,
            'total_faculty': all_faculty.count(),
            'active_faculty': all_faculty.filter(status='Active').count(),
            'inactive_faculty': all_faculty.exclude(status='Active').count(),
            'departments': departments,
            'q': q,
            'dept_filter': dept_filter,
            'status_filter': status_filter,
            'form': FacultyForm(),
            'load_rows': load_rows,
        },
    )


@admin_required
def admin_grades(request):
    active_term = AcademicTerm.get_active()

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'encode_single':
            student = get_object_or_404(StudentProfile, pk=request.POST.get('student'))
            subject = get_object_or_404(Subject, pk=request.POST.get('subject'))
            term = get_object_or_404(AcademicTerm, pk=request.POST.get('academic_term'))

            if subject.year_level != student.year_level:
                messages.error(
                    request,
                    f'Cannot encode {subject.code} ({subject.get_year_level_display()}) for '
                    f'{student.full_name} ({student.get_year_level_display()}). '
                    f'Only {student.get_year_level_display()} subjects are allowed.',
                )
                return redirect(
                    f"{request.path}?academic_year={term.academic_year}&semester={term.semester}&student_id={student.student_id}"
                )

            try:
                mid = Decimal(request.POST.get('midterm_score')) if request.POST.get('midterm_score') else None
                fin = Decimal(request.POST.get('final_score')) if request.POST.get('final_score') else None
            except InvalidOperation:
                messages.error(request, 'Please enter valid numeric scores (0 - 100).')
                return redirect('admin_grades')

            eg, _ = EnrollmentGrade.objects.get_or_create(
                student=student, subject=subject, academic_term=term
            )
            eg.midterm_score = mid
            eg.final_score = fin
            eg.recalculate()
            eg.save()
            messages.success(request, f'Saved grade for {student.full_name} in {subject.code} (GP: {eg.grade_point}).')
            return redirect(
                f"{request.path}?academic_year={term.academic_year}&semester={term.semester}&student_id={student.student_id}"
            )

        elif action == 'bulk_encode':
            subject = get_object_or_404(Subject, pk=request.POST.get('bulk_subject'))
            term = get_object_or_404(AcademicTerm, pk=request.POST.get('bulk_term'))
            section = get_object_or_404(Section, pk=request.POST.get('bulk_section'))

            if subject.year_level != section.year_level:
                messages.error(
                    request,
                    f'Cannot bulk encode {subject.code} ({subject.get_year_level_display()}) for '
                    f'{section.code} ({section.get_year_level_display()}). '
                    f'Select a {section.get_year_level_display()} subject.',
                )
                return redirect('admin_grades')

            updated = 0
            for stu in StudentProfile.objects.filter(section=section):
                m_val = request.POST.get(f'mid_{stu.id}', '').strip()
                f_val = request.POST.get(f'fin_{stu.id}', '').strip()
                if m_val and f_val:
                    try:
                        eg, _ = EnrollmentGrade.objects.get_or_create(
                            student=stu, subject=subject, academic_term=term
                        )
                        eg.midterm_score = Decimal(m_val)
                        eg.final_score = Decimal(f_val)
                        eg.recalculate()
                        eg.save()
                        updated += 1
                    except InvalidOperation:
                        continue
            messages.success(request, f'Bulk encoded {updated} grade record(s) for {section.code} — {subject.code}.')
            return redirect('admin_grades')

        elif action == 'delete_grade':
            eg = get_object_or_404(EnrollmentGrade, pk=request.POST.get('grade_pk'))
            eg.delete()
            messages.warning(request, 'Grade record deleted.')
            return redirect('admin_grades')

    academic_years = list(
        AcademicTerm.objects.values_list('academic_year', flat=True).distinct().order_by('-academic_year')
    )
    semesters = ['1st Semester', '2nd Semester', 'Summer']
    selected_year = request.GET.get('academic_year') or active_term.academic_year
    selected_semester = request.GET.get('semester') or active_term.semester
    year_level_filter = request.GET.get('year_level', '').strip()
    section_filter = request.GET.get('section', '').strip()
    student_id_filter = request.GET.get('student_id', '').strip()

    term = AcademicTerm.objects.filter(academic_year=selected_year, semester=selected_semester).first() or active_term

    students_qs = StudentProfile.objects.select_related('section').all()
    if year_level_filter:
        students_qs = students_qs.filter(year_level=int(year_level_filter))
    if section_filter:
        students_qs = students_qs.filter(section_id=int(section_filter))

    selected_student = None
    if student_id_filter:
        selected_student = students_qs.filter(student_id=student_id_filter).first()
    if selected_student is None:
        selected_student = students_qs.first()

    # Export CSV
    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="grades_{term.academic_year}_{term.semester}.csv"'
        writer = csv.writer(response)
        writer.writerow(['Student ID', 'Student Name', 'Section', 'Subject Code', 'Units', 'Midterm', 'Final', 'Final Grade', 'Grade Point', 'Remarks'])
        export_grades = EnrollmentGrade.objects.filter(academic_term=term).select_related('student', 'student__section', 'subject')
        if selected_student and request.GET.get('scope') == 'student':
            export_grades = export_grades.filter(student=selected_student)
        for g in export_grades:
            writer.writerow([
                g.student.student_id, g.student.full_name,
                g.student.section.code if g.student.section else '',
                g.subject.code, g.subject.units,
                g.midterm_score, g.final_score, g.final_numeric, g.grade_point, g.remarks,
            ])
        return response

    student_grades = []
    units_enrolled = 0
    units_earned = 0
    student_gwa = None
    if selected_student:
        student_grades = list(
            EnrollmentGrade.objects.filter(student=selected_student, academic_term=term).select_related('subject')
        )
        units_enrolled = sum(g.subject.units for g in student_grades)
        units_earned = sum(g.subject.units for g in student_grades if g.remarks == 'Passed')
        student_gwa = selected_student.compute_gwa(term)

    # All-student grade distribution & GWA summary for the selected term
    term_grades = EnrollmentGrade.objects.filter(academic_term=term, grade_point__isnull=False)
    dist = [
        term_grades.filter(grade_point__lte=Decimal('1.25')).count(),
        term_grades.filter(grade_point__gt=Decimal('1.25'), grade_point__lte=Decimal('1.75')).count(),
        term_grades.filter(grade_point__gt=Decimal('1.75'), grade_point__lte=Decimal('2.25')).count(),
        term_grades.filter(grade_point__gt=Decimal('2.25'), grade_point__lte=Decimal('3.00')).count(),
        term_grades.filter(grade_point__gt=Decimal('3.00')).count(),
    ]

    gwas = []
    passed_students = 0
    failed_students = 0
    for sp in StudentProfile.objects.all():
        gwa = sp.compute_gwa(term)
        if gwa is not None:
            gwas.append(gwa)
            has_fail = sp.grades.filter(academic_term=term, remarks='Failed').exists()
            if has_fail:
                failed_students += 1
            else:
                passed_students += 1

    gwa_summary = {
        'highest': min(gwas) if gwas else None,   # 1.00 is best
        'lowest': max(gwas) if gwas else None,
        'average': round(sum(gwas) / len(gwas), 2) if gwas else None,
        'passed': passed_students,
        'failed': failed_students,
    }

    subjects_qs = Subject.objects.all()
    subjects_json = json.dumps([
        {
            'id': s.pk,
            'code': s.code,
            'description': s.description,
            'units': s.units,
            'year_level': s.year_level,
            'year_label': s.get_year_level_display(),
            'semester': s.semester,
        }
        for s in subjects_qs
    ])

    return render(
        request,
        'admin_portal/grades.html',
        {
            'nav_active': 'grades',
            'academic_years': academic_years,
            'semesters': semesters,
            'selected_year': selected_year,
            'selected_semester': selected_semester,
            'selected_term': term,
            'year_choices': YEAR_LEVEL_CHOICES,
            'sections': Section.objects.all(),
            'subjects': subjects_qs,
            'subjects_json': subjects_json,
            'terms': AcademicTerm.objects.all(),
            'year_level_filter': year_level_filter,
            'section_filter': section_filter,
            'students_dropdown': students_qs,
            'selected_student': selected_student,
            'student_grades': student_grades,
            'units_enrolled': units_enrolled,
            'units_earned': units_earned,
            'student_gwa': student_gwa,
            'dist_json': json.dumps(dist),
            'gwa_summary': gwa_summary,
            'all_students': StudentProfile.objects.select_related('section').all(),
        },
    )


@admin_required
def admin_schedule(request):
    active_term = AcademicTerm.get_active()

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'add_schedule':
            form = ClassScheduleForm(request.POST)
            if form.is_valid():
                sc = form.save(commit=False)
                if sc.subject.year_level != sc.section.year_level:
                    messages.error(
                        request,
                        f'Cannot schedule {sc.subject.code} ({sc.subject.get_year_level_display()}) '
                        f'for {sc.section.code} ({sc.section.get_year_level_display()}).',
                    )
                    return redirect('admin_schedule')
                sc.save()
                messages.success(request, f'Scheduled {sc.subject.code} for {sc.section.code} on {sc.day_of_week}.')
            else:
                for field, errs in form.errors.items():
                    for e in errs:
                        messages.error(request, f'{field}: {e}')
            return redirect('admin_schedule')
        elif action == 'delete_schedule':
            sc = get_object_or_404(ClassSchedule, pk=request.POST.get('schedule_pk'))
            sc.delete()
            messages.warning(request, 'Class schedule removed.')
            return redirect('admin_schedule')
        elif action == 'add_room':
            rform = RoomForm(request.POST)
            if rform.is_valid():
                room = rform.save()
                messages.success(request, f'Added room {room.code}.')
            else:
                messages.error(request, 'Could not add room. Check if room code already exists.')
            return redirect('admin_schedule')

    year_filter = request.GET.get('year_level', '3')
    semester_filter = request.GET.get('semester') or active_term.semester
    section_filter = request.GET.get('section', '').strip()

    term = AcademicTerm.objects.filter(
        academic_year=active_term.academic_year, semester=semester_filter
    ).first() or active_term

    scheds = ClassSchedule.objects.filter(academic_term=term).select_related(
        'subject', 'section', 'faculty', 'room'
    )
    if section_filter:
        scheds = scheds.filter(section_id=int(section_filter))
    elif year_filter and year_filter != 'all':
        scheds = scheds.filter(section__year_level=int(year_filter))

    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="yale_mbb_schedule.csv"'
        writer = csv.writer(response)
        writer.writerow(['Day', 'Time', 'Subject Code', 'Description', 'Section', 'Instructor', 'Room'])
        for sc in scheds:
            writer.writerow([
                sc.day_of_week, sc.time_range_label, sc.subject.code, sc.subject.description,
                sc.section.code, sc.faculty.full_name if sc.faculty else 'TBA',
                sc.room.code if sc.room else 'TBA',
            ])
        return response

    grid = {hour: {day: [] for day in ADMIN_WEEKDAYS} for hour, _ in ADMIN_SCHEDULE_HOURS}
    for sc in scheds:
        h = sc.start_hour
        if h in grid and sc.day_of_week in grid[h]:
            grid[h][sc.day_of_week].append(sc)

    today_name = timezone.localdate().strftime('%A')
    todays_schedules = ClassSchedule.objects.filter(
        academic_term=term, day_of_week=today_name
    ).select_related('subject', 'section', 'room', 'faculty')

    faculty_availability = []
    for fac in Faculty.objects.filter(status='Active'):
        f_scheds = ClassSchedule.objects.filter(faculty=fac, academic_term=term)
        busy_days = sorted({s.day_of_week[:3] for s in f_scheds})
        faculty_availability.append({
            'faculty': fac,
            'classes': f_scheds.count(),
            'busy_days': ', '.join(busy_days) if busy_days else 'Fully Available',
        })

    all_sections = Section.objects.all()
    sched_subjects_json = json.dumps([
        {
            'id': s.pk,
            'label': f'{s.code} - {s.description}',
            'year_level': s.year_level,
        }
        for s in Subject.objects.all()
    ])
    sections_year_json = json.dumps({str(sec.pk): sec.year_level for sec in all_sections})

    return render(
        request,
        'admin_portal/schedule.html',
        {
            'nav_active': 'schedule',
            'schedule_hours': ADMIN_SCHEDULE_HOURS,
            'weekdays': ADMIN_WEEKDAYS,
            'grid': grid,
            'year_choices': YEAR_LEVEL_CHOICES,
            'year_filter': year_filter,
            'semester_filter': semester_filter,
            'section_filter': section_filter,
            'semesters': ['1st Semester', '2nd Semester', 'Summer'],
            'sections': all_sections,
            'rooms': Room.objects.all(),
            'todays_schedules': todays_schedules,
            'today_name': today_name,
            'schedule_form': ClassScheduleForm(initial={'academic_term': term}),
            'room_form': RoomForm(),
            'faculty_availability': faculty_availability,
            'sched_subjects_json': sched_subjects_json,
            'sections_year_json': sections_year_json,
        },
    )
