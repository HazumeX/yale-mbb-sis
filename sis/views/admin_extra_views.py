import csv
import json
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from sis.decorators import admin_required
from sis.forms import (
    AcademicTermForm,
    AnnouncementForm,
    DepartmentSettingsForm,
    RoomForm,
    SectionForm,
    SubjectForm,
)
from sis.models import (
    AcademicTerm,
    Announcement,
    AnnouncementRead,
    ClassSchedule,
    DepartmentSettings,
    EnrollmentGrade,
    Faculty,
    Room,
    Section,
    StudentProfile,
    StudentRequest,
    Subject,
)


@admin_required
def admin_announcements(request):
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create':
            form = AnnouncementForm(request.POST)
            if form.is_valid():
                ann = form.save(commit=False)
                ann.author = request.user
                ann.save()
                messages.success(request, f'Published announcement: "{ann.title}".')
            else:
                messages.error(request, 'Please fill in all required announcement fields.')
            return redirect('admin_announcements')

        elif action == 'edit':
            ann = get_object_or_404(Announcement, pk=request.POST.get('announcement_pk'))
            form = AnnouncementForm(request.POST, instance=ann)
            if form.is_valid():
                form.save()
                messages.success(request, f'Updated announcement: "{ann.title}".')
            return redirect('admin_announcements')

        elif action == 'toggle_pin':
            ann = get_object_or_404(Announcement, pk=request.POST.get('announcement_pk'))
            ann.is_pinned = not ann.is_pinned
            ann.save(update_fields=['is_pinned'])
            messages.info(request, f'{"Pinned" if ann.is_pinned else "Unpinned"} "{ann.title}".')
            return redirect('admin_announcements')

        elif action == 'delete':
            ann = get_object_or_404(Announcement, pk=request.POST.get('announcement_pk'))
            title = ann.title
            ann.delete()
            messages.warning(request, f'Deleted announcement: "{title}".')
            return redirect('admin_announcements')

    q = request.GET.get('q', '').strip()
    cat_filter = request.GET.get('category', '').strip()
    aud_filter = request.GET.get('audience', '').strip()

    all_ann = Announcement.objects.annotate(reads_count=Count('reads'))
    filtered = all_ann
    if q:
        filtered = filtered.filter(Q(title__icontains=q) | Q(content__icontains=q))
    if cat_filter:
        filtered = filtered.filter(category=cat_filter)
    if aud_filter:
        filtered = filtered.filter(target_audience=aud_filter)

    return render(
        request,
        'admin_portal/announcements.html',
        {
            'nav_active': 'announcements',
            'announcements': filtered,
            'total_count': all_ann.count(),
            'pinned_count': all_ann.filter(is_pinned=True).count(),
            'urgent_count': all_ann.filter(category='Urgent').count(),
            'total_reads': AnnouncementRead.objects.count(),
            'categories': [c[0] for c in Announcement.CATEGORY_CHOICES],
            'audiences': [a[0] for a in Announcement.AUDIENCE_CHOICES],
            'q': q,
            'cat_filter': cat_filter,
            'aud_filter': aud_filter,
            'form': AnnouncementForm(),
        },
    )


@admin_required
def admin_reports(request):
    active_term = AcademicTerm.get_active()
    term_id = request.GET.get('term_id')
    selected_term = (
        AcademicTerm.objects.filter(pk=term_id).first() if term_id else active_term
    ) or active_term

    export_type = request.GET.get('export')
    if export_type == 'gwa_csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="gwa_report_{selected_term.academic_year}.csv"'
        writer = csv.writer(response)
        writer.writerow(['Student ID', 'Full Name', 'Year Level', 'Section', 'GWA', 'Standing'])
        for sp in StudentProfile.objects.select_related('section').all():
            gwa = sp.compute_gwa(selected_term)
            standing = 'No Grades'
            if gwa is not None:
                if gwa <= Decimal('1.75'):
                    standing = "Dean's Honors List"
                elif gwa <= Decimal('3.00'):
                    standing = 'Good Standing'
                else:
                    standing = 'Academic Probation'
            writer.writerow([
                sp.student_id, sp.full_name, sp.get_year_level_display(),
                sp.section.code if sp.section else '', gwa or 'N/A', standing,
            ])
        return response

    elif export_type == 'enrollment_csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="enrollment_summary.csv"'
        writer = csv.writer(response)
        writer.writerow(['Section', 'Year Level', 'Capacity', 'Enrolled', 'Male', 'Female'])
        for sec in Section.objects.all():
            qs = sec.students.all()
            writer.writerow([
                sec.code, sec.get_year_level_display(), sec.capacity,
                qs.count(), qs.filter(gender='Male').count(), qs.filter(gender='Female').count(),
            ])
        return response

    # 1. Enrollment by Year Level & Gender (Grouped Bar Chart)
    year_labels = ['1st Year', '2nd Year', '3rd Year', '4th Year']
    male_by_year = [StudentProfile.objects.filter(year_level=y, gender='Male').count() for y in (1, 2, 3, 4)]
    female_by_year = [StudentProfile.objects.filter(year_level=y, gender='Female').count() for y in (1, 2, 3, 4)]

    # 2. GWA Standing & Honors List
    honors_list = []
    at_risk_list = []
    standing_counts = {'honors': 0, 'good': 0, 'probation': 0}
    for sp in StudentProfile.objects.select_related('section').all():
        gwa = sp.compute_gwa(selected_term)
        if gwa is None:
            continue
        has_fail = sp.grades.filter(academic_term=selected_term, remarks='Failed').exists()
        if has_fail or gwa > Decimal('3.00'):
            standing_counts['probation'] += 1
            at_risk_list.append({'student': sp, 'gwa': gwa})
        elif gwa <= Decimal('1.75'):
            standing_counts['honors'] += 1
            honors_list.append({'student': sp, 'gwa': gwa})
        else:
            standing_counts['good'] += 1

    honors_list.sort(key=lambda x: x['gwa'])

    # 3. Faculty Teaching Load Chart
    fac_labels = []
    fac_units = []
    fac_max = []
    for f in Faculty.objects.filter(status='Active'):
        scheds = ClassSchedule.objects.filter(faculty=f, academic_term=selected_term).select_related('subject')
        units = sum(s.subject.units for s in scheds)
        fac_labels.append(f.full_name)
        fac_units.append(units)
        fac_max.append(f.max_units)

    # 4. Section Capacity Overview
    section_rows = []
    sec_labels = []
    sec_counts = []
    for sec in Section.objects.all():
        cnt = sec.students.count()
        pct = min(100, int((cnt / sec.capacity) * 100)) if sec.capacity else 0
        section_rows.append({'section': sec, 'enrolled': cnt, 'pct': pct})
        sec_labels.append(sec.code)
        sec_counts.append(cnt)

    return render(
        request,
        'admin_portal/reports.html',
        {
            'nav_active': 'reports',
            'terms': AcademicTerm.objects.all(),
            'selected_term': selected_term,
            'total_students': StudentProfile.objects.count(),
            'honors_count': standing_counts['honors'],
            'at_risk_count': standing_counts['probation'],
            'active_faculty_count': Faculty.objects.filter(status='Active').count(),
            'honors_list': honors_list,
            'at_risk_list': at_risk_list,
            'section_rows': section_rows,
            'year_labels_json': json.dumps(year_labels),
            'male_by_year_json': json.dumps(male_by_year),
            'female_by_year_json': json.dumps(female_by_year),
            'standing_json': json.dumps([
                standing_counts['honors'],
                standing_counts['good'],
                standing_counts['probation'],
            ]),
            'fac_labels_json': json.dumps(fac_labels),
            'fac_units_json': json.dumps(fac_units),
            'fac_max_json': json.dumps(fac_max),
            'sec_labels_json': json.dumps(sec_labels),
            'sec_counts_json': json.dumps(sec_counts),
        },
    )


@admin_required
def admin_requests(request):
    if request.method == 'POST':
        req = get_object_or_404(StudentRequest, pk=request.POST.get('request_pk'))
        new_status = request.POST.get('status')
        remarks = request.POST.get('admin_remarks', '').strip()
        if new_status in ('Approved', 'Rejected', 'Pending'):
            req.status = new_status
            req.admin_remarks = remarks
            req.save()
            messages.success(request, f'Request from {req.student.full_name} marked as {new_status}.')
        return redirect('admin_requests')

    status_filter = request.GET.get('status', '').strip()
    qs = StudentRequest.objects.select_related('student', 'student__section').all()
    if status_filter:
        qs = qs.filter(status=status_filter)

    return render(
        request,
        'admin_portal/requests.html',
        {
            'nav_active': 'requests',
            'requests_list': qs,
            'status_filter': status_filter,
            'pending_count': StudentRequest.objects.filter(status='Pending').count(),
            'approved_count': StudentRequest.objects.filter(status='Approved').count(),
            'rejected_count': StudentRequest.objects.filter(status='Rejected').count(),
        },
    )


@admin_required
def admin_settings(request):
    cfg = DepartmentSettings.get_solo()

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'update_general':
            form = DepartmentSettingsForm(request.POST, instance=cfg)
            if form.is_valid():
                form.save()
                messages.success(request, 'Department & grading settings saved.')
            else:
                for field, errs in form.errors.items():
                    for e in errs:
                        messages.error(request, e)
            return redirect('admin_settings')

        elif action == 'add_term':
            tform = AcademicTermForm(request.POST)
            if tform.is_valid():
                term = tform.save()
                messages.success(request, f'Added academic term: {term}.')
            else:
                messages.error(request, 'Term already exists or invalid fields.')
            return redirect('admin_settings')

        elif action == 'activate_term':
            term = get_object_or_404(AcademicTerm, pk=request.POST.get('term_pk'))
            term.is_active = True
            term.save()
            messages.success(request, f'Switched active academic term to {term}.')
            return redirect('admin_settings')

        elif action == 'add_section':
            sform = SectionForm(request.POST)
            if sform.is_valid():
                s = sform.save()
                messages.success(request, f'Added section {s.code}.')
            else:
                messages.error(request, 'Section code already exists.')
            return redirect('admin_settings')

        elif action == 'add_subject':
            subform = SubjectForm(request.POST)
            if subform.is_valid():
                subj = subform.save()
                messages.success(request, f'Added subject {subj.code}.')
            else:
                messages.error(request, 'Subject code already exists.')
            return redirect('admin_settings')

        elif action == 'add_room':
            rform = RoomForm(request.POST)
            if rform.is_valid():
                room = rform.save()
                messages.success(request, f'Added room {room.code}.')
            else:
                messages.error(request, 'Room code already exists.')
            return redirect('admin_settings')

        elif action == 'update_admin_account':
            email = request.POST.get('email', '').strip()
            title = request.POST.get('display_title', '').strip()
            current_pw = request.POST.get('current_password', '')
            new_pw = request.POST.get('new_password', '')
            if email:
                request.user.email = email
            if title:
                request.user.display_title = title
            if new_pw:
                if not request.user.check_password(current_pw):
                    messages.error(request, 'Current password is incorrect.')
                    return redirect('admin_settings')
                if len(new_pw) < 6:
                    messages.error(request, 'New password must be at least 6 characters.')
                    return redirect('admin_settings')
                request.user.set_password(new_pw)
                request.user.save()
                update_session_auth_hash(request, request.user)
                messages.success(request, 'Admin profile and password updated.')
            else:
                request.user.save()
                messages.success(request, 'Admin account settings updated.')
            return redirect('admin_settings')

    return render(
        request,
        'admin_portal/settings.html',
        {
            'nav_active': 'settings',
            'general_form': DepartmentSettingsForm(instance=cfg),
            'term_form': AcademicTermForm(),
            'section_form': SectionForm(),
            'subject_form': SubjectForm(),
            'room_form': RoomForm(),
            'terms': AcademicTerm.objects.all(),
            'sections': Section.objects.all(),
            'subjects': Subject.objects.all(),
            'rooms': Room.objects.all(),
        },
    )
