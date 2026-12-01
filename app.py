
from flask import Flask, render_template, request, render_template_string
import sqlite3
import os
import smtplib
from email.message import EmailMessage

app = Flask(__name__)

# DATABASE SETUP
os.makedirs("instance", exist_ok=True)

DATABASE = os.path.join("instance", "enrollments.db")


# CREATE DATABASE TABLES
def create_database():

    connection = sqlite3.connect(DATABASE)

    # Regular course enrollment table
    connection.execute("""
        CREATE TABLE IF NOT EXISTS enrollments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT NOT NULL,
            course TEXT NOT NULL,
            contact_number TEXT NOT NULL,
            email TEXT NOT NULL,
            country TEXT NOT NULL
        )
    """)

    # Free trial booking table
    connection.execute("""
        CREATE TABLE IF NOT EXISTS trial_bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT NOT NULL,
            email TEXT NOT NULL,
            contact_number TEXT NOT NULL,
            country TEXT NOT NULL,
            course TEXT NOT NULL,
            preferred_date TEXT NOT NULL,
            preferred_time TEXT NOT NULL
        )
    """)

    connection.commit()
    connection.close()


# Create tables automatically
create_database()


# HOME PAGE
@app.route("/")
def home():
    return render_template("index.html")


# ABOUT PAGE
@app.route("/about")
def about():
    return render_template("about.html")


# COURSES PAGE
@app.route("/courses")
def courses():
    return render_template("courses.html")


# PRICING PAGE
@app.route("/pricing")
def pricing():
    return render_template("pricing.html")


# CONTACT PAGE
@app.route("/contact")
def contact():
    return render_template("contact.html")


# REGULAR ENROLLMENT
@app.route("/enroll", methods=["GET", "POST"])
def enroll():

    if request.method == "POST":

        student_name = request.form.get("student_name", "").strip()
        course = request.form.get("course", "").strip()
        contact_number = request.form.get("contact_number", "").strip()
        email = request.form.get("email", "").strip()
        country = request.form.get("country", "").strip()

        if not all([
            student_name,
            course,
            contact_number,
            email,
            country
        ]):
            return "Please fill in all enrollment fields.", 400

        connection = sqlite3.connect(DATABASE)

        connection.execute("""
            INSERT INTO enrollments
            (student_name, course, contact_number, email, country)
            VALUES (?, ?, ?, ?, ?)
        """, (
            student_name,
            course,
            contact_number,
            email,
            country
        ))

        connection.commit()
        connection.close()

        return render_template(
            "enroll.html",
            selected_course=course,
            success=True
        )

    selected_course = request.args.get("course", "")

    return render_template(
        "enroll.html",
        selected_course=selected_course,
        success=False
    )


# FREE TRIAL BOOKING
@app.route("/trial", methods=["GET", "POST"])
def trial():

    if request.method == "POST":

        student_name = request.form.get("student_name", "").strip()
        email = request.form.get("email", "").strip()
        contact_number = request.form.get("contact_number", "").strip()
        country = request.form.get("country", "").strip()
        course = request.form.get("course", "").strip()
        preferred_date = request.form.get("preferred_date", "").strip()
        preferred_time = request.form.get("preferred_time", "").strip()

        if not all([
            student_name,
            email,
            contact_number,
            country,
            course,
            preferred_date,
            preferred_time
        ]):
            return "Please fill in all trial booking fields.", 400

        # Save trial booking in database
        connection = sqlite3.connect(DATABASE)

        connection.execute("""
            INSERT INTO trial_bookings
            (student_name, email, contact_number, country,
             course, preferred_date, preferred_time)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            student_name,
            email,
            contact_number,
            country,
            course,
            preferred_date,
            preferred_time
        ))

        connection.commit()
        connection.close()

        # Send email notification
        email_sent = send_trial_email(
            student_name,
            email,
            contact_number,
            country,
            course,
            preferred_date,
            preferred_time
        )

        return render_template(
            "trial.html",
            success=True,
            email_sent=email_sent,
            selected_course=course
        )

    selected_course = request.args.get("course", "")

    return render_template(
        "trial.html",
        success=False,
        email_sent=False,
        selected_course=selected_course
    )


# SEND TRIAL EMAIL TO ADMIN

# SEND TRIAL EMAIL TO ADMIN
def send_trial_email(
    student_name,
    student_email,
    contact_number,
    country,
    course,
    preferred_date,
    preferred_time
):
    admin_email = os.environ.get("ADMIN_EMAIL")
    smtp_email = os.environ.get("SMTP_EMAIL")
    smtp_password = os.environ.get("SMTP_PASSWORD")

    # Check email settings
    if not admin_email or not smtp_email or not smtp_password:
        print("EMAIL SETTINGS MISSING!")
        print("ADMIN_EMAIL:", bool(admin_email))
        print("SMTP_EMAIL:", bool(smtp_email))
        print("SMTP_PASSWORD:", bool(smtp_password))
        return False

    # Create email
    message = EmailMessage()
    message["Subject"] = "New Free Trial Booking - Quranic Session"
    message["From"] = smtp_email
    message["To"] = admin_email

    message.set_content(f"""
A new free trial class has been booked.

Student Name: {student_name}
Student Email: {student_email}
WhatsApp Number: {contact_number}
Country: {country}
Course: {course}
Preferred Date: {preferred_date}
Preferred Time: {preferred_time}

Please contact the student to confirm the trial class.

Quranic Session Online Quran and Arabic Academy
""")

    try:
        print("Connecting to Gmail SMTP server...")

        with smtplib.SMTP("smtp.gmail.com", 587, timeout=20) as server:
            server.starttls()
            server.login(smtp_email, smtp_password)
            server.send_message(message)

        print("TRIAL EMAIL SENT SUCCESSFULLY!")
        print("Admin email:", admin_email)
        return True

    except Exception as error:
        print("TRIAL EMAIL ERROR:", repr(error))
        return False


# ADMIN: VIEW REGULAR ENROLLMENTS
@app.route("/admin/enrollments")
def admin_enrollments():

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    students = connection.execute("""
        SELECT * FROM enrollments
        ORDER BY id DESC
    """).fetchall()

    connection.close()

    return render_template_string("""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <title>Student Enrollments</title>

            <style>
                body {
                    font-family: Arial, sans-serif;
                    background: #f5f9f6;
                    padding: 30px;
                }

                h1 {
                    color: #075438;
                    text-align: center;
                }

                table {
                    width: 100%;
                    border-collapse: collapse;
                    background: white;
                    margin-top: 25px;
                }

                th {
                    background: #075438;
                    color: white;
                }

                th, td {
                    padding: 12px;
                    border: 1px solid #ddd;
                    text-align: left;
                }

                tr:nth-child(even) {
                    background: #f0f7f2;
                }
            </style>
        </head>

        <body>
            <h1>Quranic Session - Student Enrollments</h1>

            <table>
                <tr>
                    <th>ID</th>
                    <th>Student Name</th>
                    <th>Course</th>
                    <th>WhatsApp</th>
                    <th>Email</th>
                    <th>Country</th>
                </tr>

                {% for student in students %}
                <tr>
                    <td>{{ student["id"] }}</td>
                    <td>{{ student["student_name"] }}</td>
                    <td>{{ student["course"] }}</td>
                    <td>{{ student["contact_number"] }}</td>
                    <td>{{ student["email"] }}</td>
                    <td>{{ student["country"] }}</td>
                </tr>
                {% endfor %}
            </table>

            {% if not students %}
                <p>No enrollments received yet.</p>
            {% endif %}
        </body>
        </html>
    """, students=students)


# ADMIN: VIEW TRIAL BOOKINGS
@app.route("/admin/trials")
def admin_trials():

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    bookings = connection.execute("""
        SELECT * FROM trial_bookings
        ORDER BY id DESC
    """).fetchall()

    connection.close()

    return render_template_string("""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <title>Trial Bookings | Quranic Session</title>

            <style>
                body {
                    font-family: Arial, sans-serif;
                    background: #f5f9f6;
                    padding: 30px;
                }

                h1 {
                    color: #075438;
                    text-align: center;
                }

                table {
                    width: 100%;
                    border-collapse: collapse;
                    background: white;
                    margin-top: 25px;
                }

                th {
                    background: #075438;
                    color: white;
                }

                th, td {
                    padding: 12px;
                    border: 1px solid #ddd;
                    text-align: left;
                }

                tr:nth-child(even) {
                    background: #f0f7f2;
                }
            </style>
        </head>

        <body>
            <h1>Quranic Session - Trial Bookings</h1>

            <table>
                <tr>
                    <th>ID</th>
                    <th>Student</th>
                    <th>Email</th>
                    <th>WhatsApp</th>
                    <th>Country</th>
                    <th>Course</th>
                    <th>Date</th>
                    <th>Time</th>
                </tr>

                {% for booking in bookings %}
                <tr>
                    <td>{{ booking["id"] }}</td>
                    <td>{{ booking["student_name"] }}</td>
                    <td>{{ booking["email"] }}</td>
                    <td>{{ booking["contact_number"] }}</td>
                    <td>{{ booking["country"] }}</td>
                    <td>{{ booking["course"] }}</td>
                    <td>{{ booking["preferred_date"] }}</td>
                    <td>{{ booking["preferred_time"] }}</td>
                </tr>
                {% endfor %}
            </table>

            {% if not bookings %}
                <p>No trial bookings received yet.</p>
            {% endif %}
        </body>
        </html>
    """, bookings=bookings)


# RUN WEBSITE
if __name__ == "__main__":
    app.run(debug=True)
