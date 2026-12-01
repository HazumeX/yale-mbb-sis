from decimal import Decimal, ROUND_HALF_UP
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


YEAR_LEVEL_CHOICES = [
    (1, '1st Year'),
    (2, '2nd Year'),
    (3, '3rd Year'),
    (4, '4th Year'),
]

YEAR_LEVEL_WORD = {
    1: 'First Year',
    2: 'Second Year',
    3: 'Third Year',
    4: 'Fourth Year',
}

SEMESTER_CHOICES = [
    ('1st Semester', '1st Semester'),
    ('2nd Semester', '2nd Semester'),
    ('Summer', 'Summer'),
]

DAY_CHOICES = [
    ('Monday', 'Monday'),
    ('Tuesday', 'Tuesday'),
    ('Wednesday', 'Wednesday'),
    ('Thursday', 'Thursday'),
    ('Friday', 'Friday'),
    ('Saturday', 'Saturday'),
]


def numeric_to_grade_point(score: Decimal) -> Decimal:
    """Map 0-100 weighted percentage to 1.00-5.00 academic grade point scale."""
    s = float(score)
    if s >= 97:
        return Decimal('1.00')
    if s >= 94:
        return Decimal('1.25')
    if s >= 91:
        return Decimal('1.50')
    if s >= 88:
        return Decimal('1.75')
    if s >= 85:
        return Decimal('2.00')
    if s >= 82:
        return Decimal('2.25')
    if s >= 79:
        return Decimal('2.50')
    if s >= 76:
        return Decimal('2.75')
    if s >= 75:
        return Decimal('3.00')
    return Decimal('5.00')


class User(AbstractUser):
    ROLE_ADMIN = 'ADMIN'
    ROLE_STUDENT = 'STUDENT'
    ROLE_CHOICES = [
        (ROLE_ADMIN, 'Department Administrator'),
        (ROLE_STUDENT, 'Student'),
    ]

    role = models.CharField(max_length=15, choices=ROLE_CHOICES, default=ROLE_STUDENT)
    display_title = models.CharField(max_length=100, default='Department Administrator', blank=True)

    @property
    def is_portal_admin(self) -> bool:
        return self.role == self.ROLE_ADMIN or self.is_superuser

    @property
    def is_student(self) -> bool:
        return self.role == self.ROLE_STUDENT and not self.is_superuser

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"


class DepartmentSettings(models.Model):
    institution_name = models.CharField(max_length=120, default='Yale University')
    department_name = models.CharField(
        max_length=180, default='Department of Molecular Biophysics and Biochemistry'
    )
    program_name = models.CharField(
        max_length=180, default='Bachelor of Science in Molecular Biophysics and Biochemistry'
    )
    program_short = models.CharField(max_length=60, default='BS in MBB')
    major_name = models.CharField(max_length=120, default='Biophysics and Biochemistry')
    midterm_weight = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal('0.30'))
    final_weight = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal('0.70'))
    passing_grade_point = models.DecimalField(max_digits=3, decimal_places=2, default=Decimal('3.00'))
    allow_student_registration = models.BooleanField(default=True)
    require_registration_approval = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Department Settings'
        verbose_name_plural = 'Department Settings'

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    @property
    def midterm_percent(self):
        return int(self.midterm_weight * 100)

    @property
    def final_percent(self):
        return int(self.final_weight * 100)

    def __str__(self):
        return f"{self.institution_name} - {self.department_name}"


class AcademicTerm(models.Model):
    academic_year = models.CharField(max_length=25, help_text='e.g. 2025 - 2026')
    semester = models.CharField(max_length=25, choices=SEMESTER_CHOICES, default='1st Semester')
    is_active = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('academic_year', 'semester')
        ordering = ['-academic_year', 'semester']

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.is_active:
            AcademicTerm.objects.exclude(pk=self.pk).filter(is_active=True).update(is_active=False)

    @classmethod
    def get_active(cls):
        active = cls.objects.filter(is_active=True).first()
        if active:
            return active
        first = cls.objects.first()
        if first:
            first.is_active = True
            first.save()
            return first
        return cls.objects.create(academic_year='2025 - 2026', semester='1st Semester', is_active=True)

    def __str__(self):
        return f"{self.academic_year} ({self.semester})"


class Section(models.Model):
    code = models.CharField(max_length=30, unique=True, help_text='e.g. BSMBB - 3A')
    year_level = models.PositiveSmallIntegerField(choices=YEAR_LEVEL_CHOICES, default=1)
    capacity = models.PositiveIntegerField(default=40)

    class Meta:
        ordering = ['year_level', 'code']

    def __str__(self):
        return self.code


class Faculty(models.Model):
    STATUS_CHOICES = [
        ('Active', 'Active'),
        ('Inactive', 'Inactive'),
    ]
    POSITION_CHOICES = [
        ('Professor', 'Professor'),
        ('Associate Professor', 'Associate Professor'),
        ('Assistant Professor', 'Assistant Professor'),
        ('Instructor', 'Instructor'),
        ('Lab Coordinator', 'Lab Coordinator'),
    ]

    employee_id = models.CharField(max_length=30, unique=True)
    full_name = models.CharField(max_length=140)
    email = models.EmailField(blank=True)
    department = models.CharField(max_length=140, default='Molecular Biophysics and Biochemistry')
    position = models.CharField(max_length=60, choices=POSITION_CHOICES, default='Assistant Professor')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Active')
    max_units = models.PositiveSmallIntegerField(default=18)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Faculty'
        ordering = ['full_name']

    def __str__(self):
        return f"{self.full_name} ({self.employee_id})"


class StudentProfile(models.Model):
    GENDER_CHOICES = [
        ('Female', 'Female'),
        ('Male', 'Male'),
        ('Other', 'Other'),
    ]
    STATUS_CHOICES = [
        ('Active', 'Active'),
        ('Inactive', 'Inactive'),
        ('On Leave', 'On Leave'),
        ('Graduated', 'Graduated'),
    ]
    STUDENT_TYPE_CHOICES = [
        ('Regular', 'Regular'),
        ('Irregular', 'Irregular'),
        ('Transferee', 'Transferee'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile')
    student_id = models.CharField(max_length=30, unique=True)
    full_name = models.CharField(max_length=150)
    gender = models.CharField(max_length=15, choices=GENDER_CHOICES, default='Female')
    email = models.EmailField()
    contact = models.CharField(max_length=40, blank=True)
    address = models.CharField(max_length=255, blank=True)
    course = models.CharField(max_length=150, default='BS in Molecular Biophysics and Biochemistry')
    program = models.CharField(max_length=80, default='BS in MBB')
    major = models.CharField(max_length=120, default='Biophysics and Biochemistry')
    year_level = models.PositiveSmallIntegerField(choices=YEAR_LEVEL_CHOICES, default=1)
    section = models.ForeignKey(Section, on_delete=models.SET_NULL, null=True, blank=True, related_name='students')
    advisor = models.ForeignKey(Faculty, on_delete=models.SET_NULL, null=True, blank=True, related_name='advisees')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Active')
    scholarship = models.CharField(max_length=120, blank=True)
    student_type = models.CharField(max_length=30, choices=STUDENT_TYPE_CHOICES, default='Regular')
    is_new_this_semester = models.BooleanField(default=False)
    date_registered = models.DateField(default=timezone.localdate)

    class Meta:
        ordering = ['student_id']

    @property
    def year_level_word(self):
        return YEAR_LEVEL_WORD.get(self.year_level, f'Year {self.year_level}')

    def compute_gwa(self, term=None):
        qs = self.grades.select_related('subject').filter(grade_point__isnull=False)
        if term is not None:
            qs = qs.filter(academic_term=term)
        total_units = 0
        weighted_sum = Decimal('0.00')
        for g in qs:
            units = g.subject.units
            total_units += units
            weighted_sum += g.grade_point * Decimal(units)
        if total_units == 0:
            return None
        return (weighted_sum / Decimal(total_units)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    def __str__(self):
        return f"{self.student_id} - {self.full_name}"


class Subject(models.Model):
    code = models.CharField(max_length=25, unique=True)
    description = models.CharField(max_length=180)
    units = models.PositiveSmallIntegerField(default=3)
    year_level = models.PositiveSmallIntegerField(choices=YEAR_LEVEL_CHOICES, default=1)
    semester = models.CharField(max_length=25, choices=SEMESTER_CHOICES, default='1st Semester')

    class Meta:
        ordering = ['year_level', 'code']

    def __str__(self):
        return f"{self.code} - {self.description}"


class Room(models.Model):
    ROOM_TYPE_CHOICES = [
        ('Lecture Hall', 'Lecture Hall'),
        ('Biochemistry Lab', 'Biochemistry Lab'),
        ('Biophysics Lab', 'Biophysics Lab'),
        ('Seminar Room', 'Seminar Room'),
        ('Computational Lab', 'Computational Lab'),
    ]

    code = models.CharField(max_length=30, unique=True)
    building = models.CharField(max_length=120, default='Sterling Hall of Medicine')
    room_type = models.CharField(max_length=40, choices=ROOM_TYPE_CHOICES, default='Lecture Hall')
    capacity = models.PositiveIntegerField(default=35)

    class Meta:
        ordering = ['code']

    def __str__(self):
        return f"{self.code} ({self.building})"


class ClassSchedule(models.Model):
    COLOR_CHOICES = [
        ('blue', 'Yale Blue'),
        ('green', 'Emerald'),
        ('purple', 'Violet'),
        ('amber', 'Amber'),
        ('rose', 'Rose'),
        ('teal', 'Teal'),
    ]

    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='schedules')
    section = models.ForeignKey(Section, on_delete=models.CASCADE, related_name='schedules')
    faculty = models.ForeignKey(Faculty, on_delete=models.SET_NULL, null=True, blank=True, related_name='schedules')
    room = models.ForeignKey(Room, on_delete=models.SET_NULL, null=True, blank=True, related_name='schedules')
    academic_term = models.ForeignKey(AcademicTerm, on_delete=models.CASCADE, related_name='schedules')
    day_of_week = models.CharField(max_length=15, choices=DAY_CHOICES)
    start_time = models.TimeField()
    end_time = models.TimeField()
    color_tag = models.CharField(max_length=15, choices=COLOR_CHOICES, default='blue')

    class Meta:
        ordering = ['start_time', 'day_of_week']

    @property
    def time_range_label(self):
        return f"{self.start_time.strftime('%I:%M %p').lstrip('0')} - {self.end_time.strftime('%I:%M %p').lstrip('0')}"

    @property
    def start_hour(self):
        return self.start_time.hour

    def __str__(self):
        return f"{self.subject.code} ({self.section.code}) {self.day_of_week} {self.time_range_label}"


class EnrollmentGrade(models.Model):
    REMARKS_CHOICES = [
        ('Passed', 'Passed'),
        ('Failed', 'Failed'),
        ('INC', 'Incomplete'),
        ('In Progress', 'In Progress'),
    ]

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='grades')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='grades')
    academic_term = models.ForeignKey(AcademicTerm, on_delete=models.CASCADE, related_name='grades')
    midterm_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    final_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    final_numeric = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    grade_point = models.DecimalField(max_digits=3, decimal_places=2, null=True, blank=True)
    remarks = models.CharField(max_length=20, choices=REMARKS_CHOICES, default='In Progress')
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('student', 'subject', 'academic_term')
        ordering = ['subject__code']

    def recalculate(self, settings_obj=None):
        cfg = settings_obj or DepartmentSettings.get_solo()
        if self.midterm_score is not None and self.final_score is not None:
            weighted = (self.midterm_score * cfg.midterm_weight) + (self.final_score * cfg.final_weight)
            self.final_numeric = weighted.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            self.grade_point = numeric_to_grade_point(self.final_numeric)
            self.remarks = 'Passed' if self.grade_point <= cfg.passing_grade_point else 'Failed'
        elif self.grade_point is not None:
            self.remarks = 'Passed' if self.grade_point <= cfg.passing_grade_point else 'Failed'
        else:
            self.remarks = 'In Progress'

    def save(self, *args, **kwargs):
        if self.midterm_score is not None and self.final_score is not None:
            self.recalculate()
        elif self.grade_point is not None and self.remarks == 'In Progress':
            cfg = DepartmentSettings.get_solo()
            self.remarks = 'Passed' if self.grade_point <= cfg.passing_grade_point else 'Failed'
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student.student_id} - {self.subject.code} ({self.grade_point or 'N/A'})"


class Announcement(models.Model):
    CATEGORY_CHOICES = [
        ('Academic', 'Academic'),
        ('General', 'General'),
        ('Schedule', 'Schedule'),
        ('Event', 'Event'),
        ('Urgent', 'Urgent'),
    ]
    AUDIENCE_CHOICES = [
        ('All', 'All Students'),
        ('1st Year', '1st Year Students'),
        ('2nd Year', '2nd Year Students'),
        ('3rd Year', '3rd Year Students'),
        ('4th Year', '4th Year Students'),
    ]

    title = models.CharField(max_length=180)
    content = models.TextField()
    category = models.CharField(max_length=25, choices=CATEGORY_CHOICES, default='Academic')
    target_audience = models.CharField(max_length=30, choices=AUDIENCE_CHOICES, default='All')
    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='announcements')
    is_pinned = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_pinned', '-created_at']

    def __str__(self):
        return self.title


class AnnouncementRead(models.Model):
    announcement = models.ForeignKey(Announcement, on_delete=models.CASCADE, related_name='reads')
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='read_announcements')
    read_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('announcement', 'student')


class StudentRequest(models.Model):
    TYPE_CHOICES = [
        ('Enrollment Verification', 'Enrollment Verification'),
        ('Grade Review', 'Grade Review'),
        ('Profile Update', 'Profile Update'),
        ('Transcript Request', 'Transcript Request'),
        ('Advisor Change', 'Advisor Change'),
    ]
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='requests')
    request_type = models.CharField(max_length=40, choices=TYPE_CHOICES)
    details = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    admin_remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.student.student_id} - {self.request_type} ({self.status})"
