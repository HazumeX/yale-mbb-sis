import json
from django.contrib import messages
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from sis.decorators import student_required
from sis.forms import StudentRequestForm, StudentSelfProfileForm
from sis.models import (
    AcademicTerm,
    Announcement,
    AnnouncementRead,
    ClassSchedule,
    EnrollmentGrade,
    StudentRequest,
)


SCHEDULE_HOURS = [
    (7, '7:00 AM'),
    (8, '8:00 AM'),
    (9, '9:00 AM'),
    (10, '10:00 AM'),
    (11, '11:00 AM'),
    (12, '12:00 PM'),
    (13, '1:00 PM'),
    (14, '2:00 PM'),
    (15, '3:00 PM'),
    (16, '4:00 PM'),
]

WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']


@student_required
def student_dashboard(request):
    profile = request.user.student_profile
    active_term = AcademicTerm.get_active()

    term_grades = EnrollmentGrade.objects.filter(
        student=profile, academic_term=active_term
    ).select_related('subject')
    enrolled_subjects_count = term_grades.count()
    total_units = term_grades.aggregate(total=Sum('subject__units'))['total'] or 0
    current_gwa = profile.compute_gwa(active_term)

    year_label = profile.get_year_level_display()
    announcements = Announcement.objects.filter(target_audience__in=['All', year_label])[:4]
    read_ids = set(
        AnnouncementRead.objects.filter(student=profile).values_list('announcement_id', flat=True)
    )
    unread_count = (
        Announcement.objects.filter(target_audience__in=['All', year_label])
        .exclude(id__in=read_ids)
        .count()
    )

    today_name = timezone.localdate().strftime('%A')
    todays_schedule = []
    if profile.section:
        todays_schedule = ClassSchedule.objects.filter(
            section=profile.section,
            academic_term=active_term,
            day_of_week=today_name,
        ).select_related('subject', 'room', 'faculty')

    # GWA Progression chart across terms
    terms_ordered = AcademicTerm.objects.all().order_by('academic_year', 'semester')
    gwa_labels = []
    gwa_values = []
    for t in terms_ordered:
        gwa = profile.compute_gwa(t)
        if gwa is not None:
            gwa_labels.append(f"{t.academic_year} ({t.semester[:3]})")
            gwa_values.append(float(gwa))

    # Current subject numeric performance chart
    subj_labels = [g.subject.code for g in term_grades if g.final_numeric is not None]
    subj_scores = [float(g.final_numeric) for g in term_grades if g.final_numeric is not None]

    return render(
        request,
        'student/dashboard.html',
        {
            'nav_active': 'dashboard',
            'profile': profile,
            'enrolled_subjects_count': enrolled_subjects_count,
            'total_units': total_units,
            'current_gwa': current_gwa,
            'unread_count': unread_count,
            'announcements': announcements,
            'read_ids': read_ids,
            'todays_schedule': todays_schedule,
            'today_name': today_name,
            'gwa_labels_json': json.dumps(gwa_labels),
            'gwa_values_json': json.dumps(gwa_values),
            'subj_labels_json': json.dumps(subj_labels),
            'subj_scores_json': json.dumps(subj_scores),
        },
    )


@student_required
def student_profile(request):
    profile = request.user.student_profile
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'update_contact':
            form = StudentSelfProfileForm(request.POST, instance=profile)
            if form.is_valid():
                form.save()
                request.user.email = profile.email
                request.user.save(update_fields=['email'])
                messages.success(request, 'Your contact information has been updated.')
            else:
                messages.error(request, 'Please check the entered email or contact fields.')
            return redirect('student_profile')
        elif action == 'submit_request':
            req_form = StudentRequestForm(request.POST)
            if req_form.is_valid():
                sr = req_form.save(commit=False)
                sr.student = profile
                sr.save()
                messages.success(request, 'Your request has been submitted to the department office.')
            return redirect('student_profile')

    contact_form = StudentSelfProfileForm(instance=profile)
    request_form = StudentRequestForm()
    my_requests = StudentRequest.objects.filter(student=profile)[:5]

    return render(
        request,
        'student/profile.html',
        {
            'nav_active': 'profile',
            'profile': profile,
            'contact_form': contact_form,
            'request_form': request_form,
            'my_requests': my_requests,
        },
    )


@student_required
def student_grades(request):
    profile = request.user.student_profile
    active_term = AcademicTerm.get_active()

    academic_years = list(
        AcademicTerm.objects.values_list('academic_year', flat=True).distinct().order_by('-academic_year')
    )
    semesters = ['1st Semester', '2nd Semester', 'Summer']

    selected_year = request.GET.get('academic_year') or active_term.academic_year
    selected_semester = request.GET.get('semester') or active_term.semester

    term = AcademicTerm.objects.filter(
        academic_year=selected_year, semester=selected_semester
    ).first()

    grades = []
    total_units = 0
    gwa = None
    if term:
        grades = list(
            EnrollmentGrade.objects.filter(student=profile, academic_term=term).select_related('subject')
        )
        total_units = sum(g.subject.units for g in grades)
        gwa = profile.compute_gwa(term)

    chart_labels = [g.subject.code for g in grades if g.grade_point is not None]
    chart_points = [float(g.grade_point) for g in grades if g.grade_point is not None]

    return render(
        request,
        'student/grades.html',
        {
            'nav_active': 'grades',
            'profile': profile,
            'academic_years': academic_years,
            'semesters': semesters,
            'selected_year': selected_year,
            'selected_semester': selected_semester,
            'grades': grades,
            'total_units': total_units,
            'gwa': gwa,
            'chart_labels_json': json.dumps(chart_labels),
            'chart_points_json': json.dumps(chart_points),
        },
    )


@student_required
def student_schedule(request):
    profile = request.user.student_profile
    active_term = AcademicTerm.get_active()
    selected_semester = request.GET.get('semester') or active_term.semester

    term = AcademicTerm.objects.filter(
        academic_year=active_term.academic_year, semester=selected_semester
    ).first()

    schedules = []
    if profile.section and term:
        schedules = list(
            ClassSchedule.objects.filter(section=profile.section, academic_term=term).select_related(
                'subject', 'room', 'faculty'
            )
        )

    # Organize grid: hour -> day -> [schedules]
    grid = {hour: {day: [] for day in WEEKDAYS} for hour, _ in SCHEDULE_HOURS}
    unique_subjects = {}
    days_with_classes = set()
    for sc in schedules:
        h = sc.start_hour
        if h in grid and sc.day_of_week in grid[h]:
            grid[h][sc.day_of_week].append(sc)
        unique_subjects[sc.subject.code] = sc.subject.units
        days_with_classes.add(sc.day_of_week)

    return render(
        request,
        'student/schedule.html',
        {
            'nav_active': 'schedule',
            'profile': profile,
            'selected_semester': selected_semester,
            'semesters': ['1st Semester', '2nd Semester'],
            'schedule_hours': SCHEDULE_HOURS,
            'weekdays': WEEKDAYS,
            'grid': grid,
            'subjects_count': len(unique_subjects),
            'total_units': sum(unique_subjects.values()),
            'class_days_label': 'Mon–Fri' if days_with_classes else 'None',
        },
    )


@student_required
def student_announcements(request):
    profile = request.user.student_profile
    year_label = profile.get_year_level_display()
    announcements = Announcement.objects.filter(target_audience__in=['All', year_label])

    if request.method == 'POST':
        ann_id = request.POST.get('mark_read_id')
        if ann_id == 'all':
            for a in announcements:
                AnnouncementRead.objects.get_or_create(announcement=a, student=profile)
            messages.success(request, 'All announcements marked as read.')
        elif ann_id:
            ann = get_object_or_404(Announcement, pk=ann_id)
            AnnouncementRead.objects.get_or_create(announcement=ann, student=profile)
        return redirect('student_announcements')

    read_ids = set(
        AnnouncementRead.objects.filter(student=profile).values_list('announcement_id', flat=True)
    )
    return render(
        request,
        'student/announcements.html',
        {
            'nav_active': 'announcements',
            'profile': profile,
            'announcements': announcements,
            'read_ids': read_ids,
        },
    )
