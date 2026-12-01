from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import redirect, render
from sis.forms import StudentRegistrationForm
from sis.models import DepartmentSettings, StudentProfile, User


def home_redirect(request):
    if not request.user.is_authenticated:
        return redirect('login')
    if request.user.is_portal_admin:
        return redirect('admin_dashboard')
    return redirect('student_dashboard')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home_redirect')

    selected_role = request.GET.get('role', 'student')
    if selected_role not in ('student', 'admin'):
        selected_role = 'student'

    username_value = ''
    if request.method == 'POST':
        selected_role = request.POST.get('login_role', 'student')
        username_value = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        remember_me = request.POST.get('remember_me')

        user = authenticate(request, username=username_value, password=password)
        if user is None:
            messages.error(request, 'Invalid credentials. Please check your ID/username and password.')
        elif selected_role == 'admin' and not user.is_portal_admin:
            messages.error(request, 'This account does not have Administrator privileges. Switch to Student login.')
        elif selected_role == 'student' and user.is_portal_admin:
            messages.error(request, 'Administrator accounts must sign in using the Administrator tab.')
        else:
            login(request, user)
            if not remember_me:
                request.session.set_expiry(0)
            if user.is_portal_admin:
                return redirect('admin_dashboard')
            return redirect('student_dashboard')

    return render(
        request,
        'auth/login.html',
        {'selected_role': selected_role, 'username_value': username_value},
    )


def register_view(request):
    if request.user.is_authenticated:
        return redirect('home_redirect')

    cfg = DepartmentSettings.get_solo()
    if not cfg.allow_student_registration:
        messages.warning(request, 'Student self-registration is currently closed by the administrator.')
        return redirect('login')

    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            parts = cd['full_name'].split()
            user = User.objects.create_user(
                username=cd['student_id'],
                email=cd['email'],
                password=cd['password'],
                first_name=parts[0] if parts else cd['full_name'],
                last_name=parts[-1] if len(parts) > 1 else '',
                role=User.ROLE_STUDENT,
                display_title=cd['section'].code if cd['section'] else 'Student',
            )
            StudentProfile.objects.create(
                user=user,
                student_id=cd['student_id'],
                full_name=cd['full_name'],
                gender=cd['gender'],
                email=cd['email'],
                year_level=int(cd['year_level']),
                section=cd['section'],
                course=cfg.program_name,
                program=cfg.program_short,
                major=cfg.major_name,
                status='Inactive' if cfg.require_registration_approval else 'Active',
                is_new_this_semester=True,
            )
            messages.success(request, 'Student account created successfully! You may now sign in.')
            return redirect('login')
    else:
        form = StudentRegistrationForm()

    return render(request, 'auth/register.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, 'You have been signed out.')
    return redirect('login')
