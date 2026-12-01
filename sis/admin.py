from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import (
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
    User,
)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'role', 'is_staff', 'is_active')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Portal Role', {'fields': ('role', 'display_title')}),
    )


admin.site.register(DepartmentSettings)
admin.site.register(AcademicTerm)
admin.site.register(Section)
admin.site.register(Faculty)
admin.site.register(StudentProfile)
admin.site.register(Subject)
admin.site.register(Room)
admin.site.register(ClassSchedule)
admin.site.register(EnrollmentGrade)
admin.site.register(Announcement)
admin.site.register(AnnouncementRead)
admin.site.register(StudentRequest)
