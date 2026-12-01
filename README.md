# Yale University — MBB Student Information System (Django)

A full-stack Django Student Information System built for the **Department of Molecular Biophysics and Biochemistry (BSMBB)** featuring role-separated Student & Administrator portals, SQLite database models, interactive Chart.js analytics diagrams, Lucide vector icons, and CSV reporting.

## Quick Start

```powershell
cd C:\Users\MacMac\.gemini\antigravity\scratch\yale-mbb-sis
python manage.py migrate
python manage.py seed_sis
python manage.py runserver
```

Open **http://127.0.0.1:8000/** in your browser.

## Demo Credentials

| Role | Username / Student ID | Password |
| :--- | :--- | :--- |
| **Administrator** | `Elena_Vance` | `admin123` |
| **Student** | `23000707` (Lyza Mae M. Miñoza) | `student123` |

## Modules Included

- **Authentication:** Split-screen Student & Administrator login, Student self-registration, role-protected views.
- **Student Portal:** Dashboard (KPIs, Today's Schedule, GWA Trend & Subject Score charts), Student Profile (with contact editing & department request submission), Academic Grades (with GWA calculation & comparison chart), Weekly Class Schedule, Department Announcements (with unread tracking).
- **Admin Portal:** Dashboard (KPIs, Student Distribution by Year Level chart, Enrollment Updates, Quick Actions), Student Management (CRUD + CSV export), Faculty Management (CRUD + Department Teaching Load + CSV export), Grades (Single & Bulk Encode, Grade Distribution donut chart, GWA Summary, CSV export), Schedule (Weekly grid, Room Management, Faculty Availability, CSV export), **Announcements** (CRUD + pinning + read tracking), **Reports & Analytics** (4 interactive Chart.js graphs, Dean's Honors List, Section Capacity, CSV exports & Print), **Pending Requests** (Approve/Reject workflow), and **Settings** (Department & Grading weights, Academic Term switching, Sections, Subjects, and Admin Account/Password security).
