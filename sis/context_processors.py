from .models import AcademicTerm, Announcement, AnnouncementRead, DepartmentSettings, StudentRequest


def portal_context(request):
    """Provide global Yale MBB SIS settings, active term, and unread badge counts."""
    ctx = {
        'dept_settings': None,
        'active_term': None,
        'unread_announcements_count': 0,
        'pending_requests_count': 0,
    }
    try:
        ctx['dept_settings'] = DepartmentSettings.get_solo()
        ctx['active_term'] = AcademicTerm.get_active()
        if request.user.is_authenticated:
            if request.user.is_portal_admin:
                ctx['pending_requests_count'] = StudentRequest.objects.filter(status='Pending').count()
            elif hasattr(request.user, 'student_profile'):
                profile = request.user.student_profile
                year_label = profile.get_year_level_display()
                visible = Announcement.objects.filter(target_audience__in=['All', year_label])
                read_ids = AnnouncementRead.objects.filter(student=profile).values_list(
                    'announcement_id', flat=True
                )
                ctx['unread_announcements_count'] = visible.exclude(id__in=read_ids).count()
    except Exception:
        # Tables may not exist yet during initial migrations
        pass
    return ctx
