from functools import wraps
from django.contrib import messages
from django.shortcuts import redirect


def admin_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if not request.user.is_portal_admin:
            messages.warning(request, 'Administrator access is required for that page.')
            return redirect('student_dashboard')
        return view_func(request, *args, **kwargs)
    return _wrapped


def student_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if request.user.is_portal_admin:
            return redirect('admin_dashboard')
        if not hasattr(request.user, 'student_profile'):
            messages.error(request, 'No student profile linked to your account.')
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return _wrapped
