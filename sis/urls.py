from django.urls import path
from . import views

urlpatterns = [
    path('', views.home_redirect, name='home_redirect'),
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),

    # Student Portal
    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('student/profile/', views.student_profile, name='student_profile'),
    path('student/grades/', views.student_grades, name='student_grades'),
    path('student/schedule/', views.student_schedule, name='student_schedule'),
    path('student/announcements/', views.student_announcements, name='student_announcements'),

    # Admin Portal
    path('admin-portal/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-portal/students/', views.admin_students, name='admin_students'),
    path('admin-portal/faculty/', views.admin_faculty, name='admin_faculty'),
    path('admin-portal/grades/', views.admin_grades, name='admin_grades'),
    path('admin-portal/schedule/', views.admin_schedule, name='admin_schedule'),
    path('admin-portal/announcements/', views.admin_announcements, name='admin_announcements'),
    path('admin-portal/reports/', views.admin_reports, name='admin_reports'),
    path('admin-portal/requests/', views.admin_requests, name='admin_requests'),
    path('admin-portal/settings/', views.admin_settings, name='admin_settings'),
]
