
import os
import smtplib
import ssl

from email.message import EmailMessage
from flask import Flask, request, redirect, send_from_directory, abort
from pathlib import Path
from datetime import datetime


app = Flask(__name__, static_folder=None)

BASE_DIR = Path(__file__).resolve().parent

INQUIRIES_FILE = BASE_DIR / "inquiries.txt"
APPOINTMENTS_FILE = BASE_DIR / "appointment_requests.txt"
ACCOUNT_REQUESTS_FILE = BASE_DIR / "account_requests.txt"


# IIT Bombay SMTP configuration
SMTP_HOST = "smtp-auth.iitb.ac.in"
SMTP_PORT = 587

SMTP_USERNAME = "30006150"
SMTP_FROM = "30006150@iitb.ac.in"
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")

# Destination for website notifications
RECIPIENT_EMAIL = "office.ccm@iitb.ac.in"


# Only serve public website pages and assets.
ALLOWED_FILES = {
    "index.html",
    "about.html",
    "people.html",
    "research.html",
    "news-events.html",
    "programs.html",
    "careers.html",
    "contact.html",
    "student-proposals.html",

    # Event detail pages
    "inaugural-macro-finance-forum.html",
    "finnext-2026.html",
    "viral-acharya-masterclass.html",
    "phd-workshop-viral-acharya.html",
    "black-box-signal-hunt.html",
    "icfmcf-2027.html",
    "pensions-symposium-2027.html",
    "jquery-3.7.1.min.js",
}


def send_email(mail):
    """Send an email through IIT Bombay SMTP."""

    if not SMTP_PASSWORD:
        raise RuntimeError(
            "SMTP access token is not configured."
        )

    context = ssl.create_default_context()

    with smtplib.SMTP(
        SMTP_HOST, SMTP_PORT, timeout=20
    ) as server:

        server.ehlo()
        server.starttls(context=context)
        server.ehlo()

        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        server.send_message(mail)


def send_inquiry_email(
    full_name, email, phone, organization, message, submitted_at
):
    """Send general inquiry notification."""

    mail = EmailMessage()
    mail["Subject"] = "New Query Received - MOCCM Website"
    mail["From"] = SMTP_FROM
    mail["To"] = RECIPIENT_EMAIL
    mail["Reply-To"] = email

    mail.set_content(f"""
A new query has been submitted through the MOCCM website.

SUBMISSION DETAILS
------------------

Submitted At: {submitted_at}
Full Name: {full_name}
Email: {email}
Contact Number: {phone}
Organization: {organization}

QUERY DETAILS
-------------

{message}

------------------
MOCCM Website Notification
""")

    send_email(mail)


def send_appointment_email(
    full_name, email, phone, institution, program, project,
    faculty, meeting_mode, availability, discussion, submitted_at
):
    """Send a research appointment request notification."""

    mail = EmailMessage()
    mail["Subject"] = "New Research Appointment Request - MOCCM"
    mail["From"] = SMTP_FROM
    mail["To"] = RECIPIENT_EMAIL
    mail["Reply-To"] = email

    mail.set_content(f"""
A new research appointment request has been submitted through the MOCCM website.

REQUEST DETAILS
---------------

Submitted At: {submitted_at}
Full Name: {full_name}
Email: {email}
Contact Number: {phone or 'Not provided'}
Institution: {institution}
Degree / Year: {program}
Project or Research Area: {project}
Preferred Investigator: {faculty or 'Not specified'}
Meeting Preference: {meeting_mode}
Preferred Dates / Times: {availability}

DISCUSSION TOPIC
----------------

{discussion}

------------------
MOCCM Website Notification
""")

    send_email(mail)


def send_account_request_email(
    full_name, email, department, designation,
    purpose, submitted_at
):
    """Send account request notification."""

    mail = EmailMessage()

    mail["Subject"] = "New Faculty Account Request - MOCCM"
    mail["From"] = SMTP_FROM
    mail["To"] = RECIPIENT_EMAIL
    mail["Reply-To"] = email

    mail.set_content(f"""
A new account request has been submitted through
the MOCCM website.

ACCOUNT REQUEST DETAILS
-----------------------

Submitted At: {submitted_at}

Full Name: {full_name}
IIT Bombay Email: {email}
Department: {department}
Designation: {designation}

PURPOSE OF ACCOUNT REQUEST
--------------------------

{purpose}

--------------------------
MOCCM Website Notification
""")

    send_email(mail)


@app.route("/")
def home():
    return redirect("/index.html")


# --------------------------------------------------
# GENERAL CONTACT FORM
# --------------------------------------------------

@app.route("/contact.html", methods=["GET", "POST"])
def contact():

    if request.method == "GET":
        return send_from_directory(BASE_DIR, "contact.html")

    full_name = request.form.get(
        "full_name", ""
    ).strip()

    email = request.form.get(
        "email", ""
    ).strip()

    phone = request.form.get(
        "phone_number", ""
    ).strip()

    organization = request.form.get(
        "organization", ""
    ).strip()

    message = request.form.get(
        "message", ""
    ).strip()

    if not full_name or not email or not message:
        return redirect("/contact.html?error=1")

    submitted_at = datetime.now().astimezone().strftime(
        "%d-%m-%Y %I:%M:%S %p %Z"
    )

    # Save inquiry locally first.
    with open(
        INQUIRIES_FILE, "a", encoding="utf-8"
    ) as file:

        file.write("\n" + "=" * 65 + "\n")
        file.write(f"Submitted At: {submitted_at}\n")
        file.write(f"Full Name: {full_name}\n")
        file.write(f"Email: {email}\n")
        file.write(f"Contact Number: {phone}\n")
        file.write(f"Organization: {organization}\n")
        file.write("Inquiry Details:\n")
        file.write(message + "\n")
        file.write("=" * 65 + "\n")

    try:

        send_inquiry_email(
            full_name,
            email,
            phone,
            organization,
            message,
            submitted_at
        )

        return redirect("/contact.html?sent=1")

    except Exception:

        app.logger.exception(
            "Inquiry saved, but email notification failed."
        )

        return redirect("/contact.html?mail_error=1")


# --------------------------------------------------
# RESEARCH APPOINTMENT REQUEST FORM
# --------------------------------------------------

@app.route("/api/appointments", methods=["POST"])
def appointment_request():

    # Silently accept bot submissions caught by the hidden honeypot.
    if request.form.get("website", "").strip():
        return redirect("/student-proposals.html?sent=1")

    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    phone = request.form.get("phone_number", "").strip()
    institution = request.form.get("institution", "").strip()
    program = request.form.get("program", "").strip()
    project = request.form.get("project", "").strip()
    faculty = request.form.get("faculty", "").strip()
    meeting_mode = request.form.get("meeting_mode", "").strip()
    availability = request.form.get("availability", "").strip()
    discussion = request.form.get("discussion", "").strip()
    consent = request.form.get("consent", "")

    allowed_projects = {
        "open": "Independent research idea",
        "impact-investing": "Explainable impact investing",
        "agentic-ai": "Agentic AI for mutual funds",
    }
    allowed_meeting_modes = {
        "online": "Online",
        "in-person": "In person at IIT Bombay",
        "no-preference": "No preference",
    }

    if not all((
        full_name, email, institution, program, project,
        meeting_mode, availability, discussion,
    )) or consent != "yes":
        return redirect("/student-proposals.html?error=1")

    if (
        len(full_name) > 150
        or len(email) > 254
        or email.count("@") != 1
        or any(char.isspace() for char in email)
        or len(phone) > 30
        or len(institution) > 200
        or len(program) > 100
        or project not in allowed_projects
        or faculty and len(faculty) > 200
        or meeting_mode not in allowed_meeting_modes
        or len(availability) > 500
        or len(discussion) > 5000
    ):
        return redirect("/student-proposals.html?error=1")

    submitted_at = datetime.now().astimezone().strftime(
        "%d-%m-%Y %I:%M:%S %p %Z"
    )
    project_label = allowed_projects[project]
    meeting_label = allowed_meeting_modes[meeting_mode]

    with open(APPOINTMENTS_FILE, "a", encoding="utf-8") as file:
        file.write("\n" + "=" * 65 + "\n")
        file.write(f"Submitted At: {submitted_at}\n")
        file.write(f"Full Name: {full_name}\n")
        file.write(f"Email: {email}\n")
        file.write(f"Contact Number: {phone or 'Not provided'}\n")
        file.write(f"Institution: {institution}\n")
        file.write(f"Degree / Year: {program}\n")
        file.write(f"Project or Research Area: {project_label}\n")
        file.write(f"Preferred Investigator: {faculty or 'Not specified'}\n")
        file.write(f"Meeting Preference: {meeting_label}\n")
        file.write(f"Preferred Dates / Times: {availability}\n")
        file.write("Discussion Topic:\n")
        file.write(discussion + "\n")
        file.write("=" * 65 + "\n")

    try:
        send_appointment_email(
            full_name,
            email,
            phone,
            institution,
            program,
            project_label,
            faculty,
            meeting_label,
            availability,
            discussion,
            submitted_at,
        )
        return redirect("/student-proposals.html?sent=1")
    except Exception:
        app.logger.exception(
            "Appointment request saved, but email notification failed."
        )
        return redirect("/student-proposals.html?mail_error=1")


# --------------------------------------------------
# FACULTY ACCOUNT REQUEST FORM
# --------------------------------------------------

@app.route(
    "/account_request.html",
    methods=["GET", "POST"]
)
@app.route(
    "/account-request.html",
    methods=["GET", "POST"]
)
@app.route(
    "/account-request",
    methods=["GET", "POST"]
)
def account_request():

    if request.method == "GET":

        return send_from_directory(
            BASE_DIR,
            "account_request.html"
        )

    full_name = request.form.get(
        "full_name", ""
    ).strip()

    email = request.form.get(
        "email", ""
    ).strip().lower()

    department = request.form.get(
        "department", ""
    ).strip()

    designation = request.form.get(
        "designation", ""
    ).strip()

    purpose = request.form.get(
        "purpose", ""
    ).strip()

    # Validate required fields.
    if not all([
        full_name,
        email,
        department,
        designation,
        purpose
    ]):

        return redirect(
            "/account_request.html?error=1"
        )

    # Basic IIT Bombay email-domain check.
    if (
        not email.endswith("@iitb.ac.in")
        or email.count("@") != 1
        or len(email) > 254
    ):

        return redirect(
            "/account_request.html?error=1"
        )

    submitted_at = datetime.now().astimezone().strftime(
        "%d-%m-%Y %I:%M:%S %p %Z"
    )

    # Save account request separately.
    with open(
        ACCOUNT_REQUESTS_FILE,
        "a",
        encoding="utf-8"
    ) as file:

        file.write("\n" + "=" * 65 + "\n")
        file.write(f"Submitted At: {submitted_at}\n")
        file.write(f"Full Name: {full_name}\n")
        file.write(f"IIT Bombay Email: {email}\n")
        file.write(f"Department: {department}\n")
        file.write(f"Designation: {designation}\n")
        file.write("Purpose of Account Request:\n")
        file.write(purpose + "\n")
        file.write("=" * 65 + "\n")

    # Send account request notification.
    try:

        send_account_request_email(
            full_name,
            email,
            department,
            designation,
            purpose,
            submitted_at
        )

        return redirect(
            "/account_request.html?sent=1"
        )

    except Exception:

        app.logger.exception(
            "Account request saved, but email notification failed."
        )

        return redirect(
            "/account_request.html?mail_error=1"
        )


# --------------------------------------------------
# PUBLIC FILE SERVING
# --------------------------------------------------

@app.route("/<path:filename>")
def serve_public_files(filename):

    # Never expose private files such as:
    # app.py, inquiries.txt, account_requests.txt

    if filename in ALLOWED_FILES or filename.startswith(
        ("assets/", "motilal_images/")
    ):

        return send_from_directory(
            BASE_DIR,
            filename
        )

    abort(404)


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=3011,
        debug=False
    )
