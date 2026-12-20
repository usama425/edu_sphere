<div align="center">

<img src="edu_sphere/public/images/edusphere-logo.svg" width="72" alt="EduSphere logo">

# EduSphere

**School and academy management for Frappe**

Online Admissions · Classes & Sections · Timetables with Clash Checking · Attendance · Exams & Report Cards · Fees · Parent Portal

![Frappe](https://img.shields.io/badge/Frappe-v14%20%7C%20v15%20%7C%20v16-0089FF?logo=frappe&logoColor=white)
![ERPNext](https://img.shields.io/badge/ERPNext-not%20required-lightgrey)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow)

</div>

---

EduSphere runs the day-to-day of a school on plain Frappe:
- families apply online, and admissions staff review applications through an approval workflow
- teachers mark attendance and enter marks for the classes they teach
- the timetable refuses to double-book a teacher or a room
- report cards are calculated, ranked and published as bulk PDFs
- the accounts office bills fees in one click and takes payments against the oldest dues first
- parents follow everything in a **parent portal**

## Table of contents

- [Features](#features)
- [How admissions flow](#how-admissions-flow)
- [From marks to report cards](#from-marks-to-report-cards)
- [Modules and DocTypes](#modules-and-doctypes)
- [Installation](#installation)
- [Getting started](#getting-started)
- [Roles and permissions](#roles-and-permissions)
- [Parent and student portal](#parent-and-student-portal)
- [Reports and dashboard](#reports-and-dashboard)
- [Automation](#automation)
- [Business rules](#business-rules)
- [API](#api)
- [Running tests](#running-tests)
- [Project structure](#project-structure)
- [Technical highlights](#technical-highlights)
- [Roadmap](#roadmap)
- [License](#license)

## Features

### Admissions
- **Public online application form** at `/apply`:
  - applicant and guardian details, plus optional document upload
  - protected by a rate limit and a honeypot field against spam bots
- **Application tracker** at `/admission-status`: families check progress with the application number and their email.
- **Approval workflow** (Frappe Workflow, created on install): Draft → Submitted → Under Review → Interview Scheduled → Approved / Rejected → Enrolled.
- **One-click enrolment**: the **Enroll** action creates the Student and the Guardian (reused if the email already exists), links them, and assigns the section.
- The guardian is **emailed at each step** and can be sent an **Admission Letter** print format.

### Students and classes
- **Classes** with their subjects, weekly periods and default marks, and **sections** for each academic year, with a capacity limit and a class teacher.
- **Students**:
  - roll numbers are assigned automatically per section
  - one or more guardians, one of them primary
  - fee concession (scholarship) percentage, medical notes, leaving details
- **End-of-year promotion**: move a whole section to the next class's section in one step.
- **Teachers**: subjects taught, weekly load limit, and a one-click desk login.

### Timetable
- **Build Week Grid** fills every working day × period from the school's bell schedule in one click.
- **Clash checker** blocks saving when:
  - a class has two lessons at once
  - a **teacher** is in two places at the same time, across every section's active timetable for the term
  - a **room** is double-booked
- **Warnings** for:
  - a teacher teaching a subject they are not listed for
  - a teacher over their weekly load
  - a subject scheduled for more or fewer periods than the class plan
- **Visual week grid** on the form, with clashes highlighted and subject colours.
- **School Timetable** desk page: the week of any teacher, section or room. It is printable.

### Attendance
- **Attendance register** per section per day:
  - **Get Students** fills it in roll order
  - students on approved leave are pre-marked **Leave**
  - one-click **Mark All Present**
- **Status per student**: Present, Absent, Late, Half Day or Leave. Leave is excluded from the percentage, a half day counts as half, and whether Late counts as present is configurable.
- **Guardians are emailed** when their child is absent, sent in the background after submission.
- **Leave requests from the parent portal**: the class teacher approves or rejects them, and the guardian is notified.
- **Teachers can only mark their own classes**, and only up to N days back.

### Examinations and report cards
- **Exams** with a paper schedule per class: date, time, max marks and pass marks. Two papers for the same class at the same time are blocked.
- **Create Marks Entries** makes one draft per section and paper. Teachers then fill in marks; values above the maximum are rejected, absences are recorded, and grades appear instantly.
- **Progress matrix** on the exam: section × subject, showing draft or submitted, with the class average.
- **Generate Report Cards**:
  - totals, percentage, grade, GPA and pass/fail per student
  - the class highest per subject
  - term attendance
  - **rank in section**, standard (1, 2, 2, 4) or dense (1, 2, 2, 3)
- **Publish Results** submits every report card, and they appear in the parent portal.
- **Bulk PDF**: download a whole section's report cards as **one PDF**, or **email** each card to the guardians as a PDF attachment in a background job.
- **Configurable grading scales**, per class or school-wide. The default is A+ to F with grade points.

### Fees
- **Fee structures** per class and year, with components such as tuition, transport and lab, billed monthly, quarterly, termly, annually or one-time.
- **Generate Invoices** for a whole class in one click:
  - the period label (e.g. *Apr 2026*) is built automatically
  - **student concessions** apply only to eligible fee categories
  - re-running never bills a student twice
- **Fee payments**:
  - **Allocate Oldest First** spreads a payment across the oldest dues
  - partial payments are supported, and any overpayment is kept as an advance
  - invoice status updates live: Unpaid → Partly Paid → Paid / Overdue
- **Late fees** are added automatically once after a grace period, as a separate invoice.
- **Reminders** are sent 3 days before the due date, on the due date, then weekly while overdue.
- **Printable invoices and receipts**, with the amount in words.

## How admissions flow

```mermaid
stateDiagram-v2
    [*] --> Draft: walk-in (staff)
    [*] --> Submitted: online form /apply
    Draft --> Submitted: Submit
    Submitted --> UnderReview: Start Review
    UnderReview --> InterviewScheduled: Schedule Interview
    UnderReview --> Approved: Approve (Principal)
    InterviewScheduled --> Approved: Approve (Principal)
    UnderReview --> Rejected: Reject (Principal)
    InterviewScheduled --> Rejected: Reject (Principal)
    Approved --> Enrolled: Enroll (creates Student + Guardian)
    Submitted --> Withdrawn
    UnderReview --> Withdrawn
    Approved --> Withdrawn
    Enrolled --> [*]
```

## From marks to report cards

```mermaid
flowchart LR
    E[Exam + paper schedule] -->|Create Marks Entries| M[Marks Entry per section and subject]
    T[Teacher] -->|enters marks, submits| M
    M -->|Generate Report Cards| G[Grade Cards: totals, grade, GPA, rank, attendance]
    G -->|Publish Results| P[Parent portal]
    G -->|Download| PDF[One PDF per section]
    G -->|Email| Mail[PDF to each guardian]
```

## Modules and DocTypes

| Module | DocTypes |
|---|---|
| **School Setup** | School Settings *(single)*, School Period *(child)*, Academic Year, Academic Term, Subject, School Class, Class Subject *(child)*, Class Section, Teacher, Teacher Subject *(child)*, Grading Scale, Grading Scale Interval *(child)* |
| **Admissions** | Admission Application *(workflow)*, Guardian, Student, Student Guardian *(child)*, Student Leave Application |
| **Academics** | Timetable, Timetable Slot *(child)*, Attendance Register *(submittable)*, Attendance Register Entry *(child)* |
| **Examinations** | Exam, Exam Schedule Item *(child)*, Marks Entry *(submittable)*, Marks Entry Row *(child)*, Grade Card *(submittable)*, Grade Card Subject *(child)* |
| **School Fees** | Fee Category, Fee Structure, Fee Structure Component *(child)*, Fee Invoice *(submittable)*, Fee Invoice Item *(child)*, Fee Payment *(submittable)*, Fee Payment Allocation *(child)* |

That is 34 DocTypes, plus:
- 7 portal pages
- 1 desk page
- 7 script reports
- 8 number cards and 4 dashboard charts
- 4 print formats
- an approval workflow and a workspace

> EduSphere is a standalone alternative to the Frappe *Education* app. Several DocType names overlap (Student, Guardian, Fee Structure…), so install one or the other on a site, not both.

## Installation

Use the branch that matches your bench:

| Branch | Frappe | Python |
|---|---|---|
| [`version-16`](https://github.com/usama425/edu_sphere/tree/version-16) | v16 | 3.14 |
| [`version-15`](https://github.com/usama425/edu_sphere/tree/version-15) | v15 | 3.10 or newer |
| [`version-14`](https://github.com/usama425/edu_sphere/tree/version-14) | v14 | 3.10 or newer |

```bash
cd ~/frappe-bench

# get the app (the branch must match your Frappe version)
bench get-app https://github.com/usama425/edu_sphere --branch version-16

# install on any site (ERPNext is not needed)
bench --site your-site.local install-app edu_sphere
bench --site your-site.local migrate
```

Requirements: Frappe v14, v15 or v16.

On install, EduSphere creates:
- **Roles**: School Admin, Principal, Admissions Officer, Teacher, School Accountant, plus Guardian and Student (portal only)
- **Subjects**: English, Mathematics, Science, Social Studies, Computer Science, Art and Physical Education
- **Fee categories**: tuition, admission, transport, examination, library, lab and late fee
- **Grading scale**: *Standard (A+ to F)*, with grade points
- **Bell schedule**: 7 periods and a break, Monday to Friday
- **The Admission Approval workflow**

## Getting started

1. Open **EduSphere** from the apps screen (the sidebar on v14), or go to `/desk/edusphere`.
2. Create an **Academic Year** and its **Terms**, then choose them as current in **School Settings**. Add the school name, logo and principal signature for printouts while you are there.
3. Create **School Classes** with their subjects, then a **Class Section** for each class (e.g. *Grade 5-A*).
4. Add **Teachers** and click **Create User** so they can log in.
5. Build each section's **Timetable**:
   1. click **Tools → Build Week Grid**
   2. fill in subjects, teachers and rooms
   3. click **Check Clashes**
6. Add students directly, or let families apply at `/apply` and enrol them through the workflow.
7. Create a **Fee Structure** per class and click **Generate Invoices**.
8. Invite guardians with **Invite to Parent Portal**. They will see attendance, results and fees at `/parent`.

## Roles and permissions

| Role | Access |
|---|---|
| **School Admin** | Everything, including settings, and every workflow state |
| **Principal** | Approves admissions, publishes results, manages exams and timetables |
| **Admissions Officer** | Applications, students, guardians, enrolment |
| **Teacher** | Attendance and marks **only for the sections and subjects they teach**, leave approval, timetables (read) |
| **School Accountant** | Fee structures, invoices, payments |
| **Guardian** | Website user. Only their own children's attendance, published report cards, issued invoices, payments and leave |
| **Student** | Website user. Only their own records |

Rows are restricted with `permission_query_conditions` and `has_permission` hooks, so the restrictions also apply through `/api/resource`:
- a teacher's Marks Entry list only shows papers they teach
- families never see draft report cards or unissued invoices

## Parent and student portal

| Page | What it shows |
|---|---|
| `/parent` | One card per child: term attendance, fees due (and overdue count), latest result with rank, pending leave |
| `/student-attendance` | Month calendar coloured by status, monthly and term percentage, absences and late arrivals |
| `/student-results` | Every published exam: subject marks against the class highest, grade, GPA, rank, **report card PDF download** |
| `/student-fees` | Invoices with status and outstanding amount, payments, **invoice and receipt PDFs** |
| `/leave-request` | Request leave (goes to the class teacher) and see past decisions |
| `/apply`, `/admission-status` | Public admission form and application tracker |

Guardians with several children switch between them with chips at the top of each page.

## Reports and dashboard

| Report | Shows |
|---|---|
| **Student Attendance Summary** | Per-student days by status and attendance %, optionally only those below the minimum, with a distribution chart |
| **Daily Class Attendance** | For one day: which sections were marked, present, absent and leave counts, school-wide attendance |
| **Teacher Workload** | Periods per week against each teacher's limit, plus sections, subjects and days |
| **Exam Result Analysis** | Per subject: appeared, absent, average, highest, lowest, pass %. Or per student: rank, %, grade, GPA, result |
| **Admission Funnel** | Applications per class through each stage, conversion % and online share |
| **School Fee Collection** | Receipts by date and mode, with daily totals |
| **School Fee Defaulters** | Outstanding dues per student, aged 0-30 / 31-60 / 61-90 / 90+ days, with the guardian's mobile |

The **EduSphere workspace** has:
- **8 number cards**: active students, pending applications, active teachers, active sections, fees outstanding, overdue invoices, open leave requests, unpublished report cards
- **4 charts**: students by class, applications by status, fee collection trend, students present per day
- shortcuts to daily tasks

**Print formats**: Report Card (with grading key and signatures), Fee Invoice, Fee Receipt (amount in words), Admission Letter.

## Automation

| Schedule | Job |
|---|---|
| On attendance submit | Email guardians of absent students (background job) |
| Daily | Mark unpaid invoices past their due date as Overdue |
| Daily | Add a one-time late fee invoice after the grace period (if a late fee is set) |
| Daily | On the configured day of the month, generate monthly invoices for every active fee structure (optional) |
| Daily | Fee reminders: 3 days before due, on the due date, weekly while overdue |
| Weekly | Tell each class teacher which students are below the minimum attendance this term |

Each record is processed and committed separately, so one failure never stops a run. Emails are only sent when an outgoing email account exists. Everything else works without email.

## Business rules

- **Attendance %**: (Present + Late + ½ Half Day) ÷ working days. Approved leave is not a working day. If the school does not count Late as present, it counts as half.
- **Grades**: the grade whose starting percentage is the highest one at or below the score. A subject fails if the score is below the paper's pass marks or the grade is marked as a fail grade.
- **Overall result**: Fail if any subject is failed or missed, or the overall percentage is below the school's pass percentage.
- **Rank**: by overall percentage within the section; ties share a rank.
- **Fees**: concessions only apply to fee categories marked *concession applicable*, such as tuition, so a scholarship never discounts transport. Payments always go against the invoice's current outstanding amount, so two cashiers cannot settle the same due twice.
- **Capacity**: a section cannot take more active students than its capacity.

## API

| Endpoint | Access | Purpose |
|---|---|---|
| `edu_sphere.api.get_admission_options` | Guest | Open years and classes for the form |
| `edu_sphere.api.submit_application` | Guest, POST, rate limited | Submit an online application |
| `edu_sphere.api.get_application_status` | Guest, rate limited | Track by application number + email |
| `edu_sphere.api.submit_leave_request` | Guardian, POST | Leave request for one of their children |
| `edu_sphere.api.get_my_students` | Guardian / Student | Children linked to the login |

Example:

```bash
curl -X POST https://your-site/api/method/edu_sphere.api.submit_application \
  -H "Content-Type: application/json" \
  -d '{"academic_year": "2026-27", "applying_for": "Grade 5", "first_name": "Zara", "date_of_birth": "2017-03-14",
       "gender": "Female", "guardian_name": "Imran Khan", "guardian_email": "imran@example.com", "guardian_mobile": "03001234567"}'
```

## Running tests

```bash
bench --site your-site.local set-config allow_tests true
bench --site your-site.local run-tests --app edu_sphere
```

The suite covers:
- **`tests/test_calculations.py`**: grading boundaries, GPA, standard and dense ranking, attendance %, time overlaps and clash detection, billing periods, concessions, oldest-first allocation, invoice status, late fee grace, age. These are pure functions, with no database needed.
- **Timetable**: class double-booking, teacher and room clashes across sections, back-to-back periods.
- **Attendance Register**: roll fill with leave pre-marked, one register per day, attendance %, future dates.
- **Exam**: marks entries through to ranked report cards (standard ranking, absent paper, class highest) and publishing, plus the marks limit.
- **Fees**: invoice generation with concession and no duplicates, oldest-first allocation, status changes on payment and cancellation, and the cancel guard.
- **Admission Application**: the workflow through to enrolment (student, guardian and primary contact), online submission, and section validation.

## Project structure

```
edu_sphere/
├── edu_sphere/
│   ├── hooks.py                  # portal, permissions, scheduler
│   ├── install.py                # roles, starter data, bell schedule, admission workflow
│   ├── api.py                    # public admission + parent portal endpoints
│   ├── tasks.py                  # scheduled jobs
│   ├── utils/
│   │   ├── calculations.py       # pure rules: grading, ranking, attendance, clashes, fees (unit tested)
│   │   ├── timetable.py          # clash checker
│   │   ├── results.py            # marks → report cards, ranks
│   │   ├── fees.py               # bulk invoicing, payment bookkeeping
│   │   ├── attendance.py         # attendance counts and %
│   │   ├── teaching.py           # "does this teacher teach this class?"
│   │   ├── permissions.py        # guardian / student / teacher row-level security
│   │   └── portal.py             # portal user invites and page context
│   ├── school_setup/             # settings, years, terms, classes, sections, teachers, grading, workspace
│   ├── admissions/               # applications, students, guardians, leave
│   ├── academics/                # timetable (+ School Timetable page), attendance
│   ├── examinations/             # exams, marks, report cards
│   ├── school_fees/              # structures, invoices, payments
│   ├── www/                      # /apply, /admission-status, /parent, /student-*, /leave-request
│   ├── templates/emails/         # admission, absence, leave, report card, fee reminder
│   └── tests/
├── pyproject.toml
└── README.md
```

## Technical highlights

- **A real Frappe Workflow, installed by code**. States, roles, transition conditions (e.g. *Enroll* only once a section is assigned) and enrolment side effects run in `on_update`.
- **A clash detector across documents**. It checks every slot against all other sections' active timetables in the same term, treats times as half-open intervals, and normalises room names.
- **Bulk PDFs** use Frappe's `download_multi_pdf` (one file per section), and report cards are emailed with `frappe.attach_print` in a background job.
- **Defence in depth for portal users**: read-only DocType permissions, query conditions, `has_permission` hooks, and explicit ownership checks in every portal API. Families never see drafts.
- **Safe public endpoints**: guest POST endpoints with rate limits and a honeypot. Uploads are accepted only from the same visitor.
- **Works on first install**:
  - no ERPNext
  - email is optional
  - starter data and settings are filled in
  - every scheduled job runs per record and commits per record
- **Clean domain logic**: rules live in pure functions with unit tests, and the controllers stay thin.

## Roadmap

- [ ] Online fee payment (payment gateway integration)
- [ ] Automatic timetable generation from class plans and teacher availability
- [ ] Homework / assignments with portal submission
- [ ] Transport routes and student pickup tracking
- [ ] Optional ERPNext integration (fees as Sales Invoices)

## Screenshots

_Add screenshots of the timetable week grid, the exam progress matrix, a report card PDF and the parent portal here._

## Contributing

Bug reports, ideas and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for the development setup, code style and how to run the tests, and use the [issue forms](https://github.com/usama425/edu_sphere/issues/new/choose) to report a bug or request a feature.

Security problems should be reported privately as described in [SECURITY.md](SECURITY.md).

## License

MIT. See [license.txt](license.txt).
