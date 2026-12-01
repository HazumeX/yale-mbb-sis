from .auth_views import home_redirect, login_view, logout_view, register_view
from .student_views import (
    student_announcements,
    student_dashboard,
    student_grades,
    student_profile,
    student_schedule,
)
from .admin_views import (
    admin_dashboard,
    admin_faculty,
    admin_grades,
    admin_schedule,
    admin_students,
)
from .admin_extra_views import (
    admin_announcements,
    admin_reports,
    admin_requests,
    admin_settings,
)
