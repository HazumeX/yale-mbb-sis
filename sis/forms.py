from decimal import Decimal
from django import forms
from .models import (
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


class StudentRegistrationForm(forms.Form):
    student_id = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={'placeholder': 'Enter your Student ID (e.g. 25001045)'}),
    )
    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'placeholder': 'Enter your Full Name'}),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'placeholder': 'Enter your Email Address'}),
    )
    gender = forms.ChoiceField(choices=StudentProfile.GENDER_CHOICES)
    section = forms.ModelChoiceField(
        queryset=Section.objects.all(),
        empty_label='Select your section',
    )
    year_level = forms.ChoiceField(choices=[('', 'Select your year level')] + list(YEAR_LEVEL_CHOICES))
    password = forms.CharField(
        min_length=6,
        widget=forms.PasswordInput(attrs={'placeholder': 'Create a Password'}),
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Confirm your Password'}),
    )

    def clean_student_id(self):
        sid = self.cleaned_data['student_id'].strip()
        if User.objects.filter(username=sid).exists() or StudentProfile.objects.filter(student_id=sid).exists():
            raise forms.ValidationError('A student with this Student ID already exists.')
        return sid

    def clean(self):
        cleaned = super().clean()
        pw = cleaned.get('password')
        cpw = cleaned.get('confirm_password')
        if pw and cpw and pw != cpw:
            self.add_error('confirm_password', 'Passwords do not match.')
        return cleaned


class StudentProfileAdminForm(forms.ModelForm):
    password = forms.CharField(
        required=False,
        min_length=6,
        widget=forms.PasswordInput(attrs={'placeholder': 'Default: student123 (leave blank to keep)'}),
        help_text='Optional initial password when creating a new student.',
    )

    class Meta:
        model = StudentProfile
        fields = [
            'student_id', 'full_name', 'gender', 'email', 'contact', 'address',
            'year_level', 'section', 'advisor', 'status', 'scholarship',
            'student_type', 'is_new_this_semester',
        ]


class StudentSelfProfileForm(forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = ['email', 'contact', 'address']


class FacultyForm(forms.ModelForm):
    class Meta:
        model = Faculty
        fields = ['employee_id', 'full_name', 'email', 'department', 'position', 'status', 'max_units']


class GradeEncodeForm(forms.ModelForm):
    class Meta:
        model = EnrollmentGrade
        fields = ['student', 'subject', 'academic_term', 'midterm_score', 'final_score', 'remarks']


class ClassScheduleForm(forms.ModelForm):
    class Meta:
        model = ClassSchedule
        fields = [
            'subject', 'section', 'faculty', 'room', 'academic_term',
            'day_of_week', 'start_time', 'end_time', 'color_tag',
        ]
        widgets = {
            'start_time': forms.TimeInput(attrs={'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'type': 'time'}),
        }

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get('start_time')
        end = cleaned.get('end_time')
        if start and end and end <= start:
            self.add_error('end_time', 'End time must be after start time.')
        return cleaned


class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = ['title', 'category', 'target_audience', 'content', 'is_pinned']
        widgets = {
            'content': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Write announcement details...'}),
        }


class StudentRequestForm(forms.ModelForm):
    class Meta:
        model = StudentRequest
        fields = ['request_type', 'details']
        widgets = {
            'details': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Provide details for your request...'}),
        }


class DepartmentSettingsForm(forms.ModelForm):
    class Meta:
        model = DepartmentSettings
        fields = [
            'institution_name', 'department_name', 'program_name', 'program_short',
            'major_name', 'midterm_weight', 'final_weight', 'passing_grade_point',
            'allow_student_registration', 'require_registration_approval',
        ]

    def clean(self):
        cleaned = super().clean()
        mw = cleaned.get('midterm_weight') or Decimal('0')
        fw = cleaned.get('final_weight') or Decimal('0')
        if (mw + fw) != Decimal('1.00'):
            raise forms.ValidationError('Midterm weight and Final weight must add up to 1.00 (100%).')
        return cleaned


class AcademicTermForm(forms.ModelForm):
    class Meta:
        model = AcademicTerm
        fields = ['academic_year', 'semester', 'is_active']


class SectionForm(forms.ModelForm):
    class Meta:
        model = Section
        fields = ['code', 'year_level', 'capacity']


class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = ['code', 'description', 'units', 'year_level', 'semester']


class RoomForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = ['code', 'building', 'room_type', 'capacity']
