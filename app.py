from flask import Flask, render_template, request, redirect, url_for
import os
import random
import qrcode

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

app = Flask(__name__)

# -------------------- DATA STORE --------------------
# Empty at start – students create their own IDs
student_data = {}

# Create QR folder if not exists
QR_FOLDER = os.path.join("static", "qr")
os.makedirs(QR_FOLDER, exist_ok=True)

# -------------------- HELPER FUNCTION --------------------
def calculate_status(subjects, attendance):
    total = sum(subjects.values())
    average = total / len(subjects)

    if average >= 40 and attendance >= 75:
        return "Eligible", total, round(average, 2)
    else:
        return "Not Eligible", total, round(average, 2)

# -------------------- HOME PAGE --------------------
@app.route("/")
def home():
    return render_template("home.html")

# -------------------- QR PAGE --------------------
@app.route("/qr_page")
def qr_page():
    return render_template("qr_page.html")


@app.route("/generate_qr", methods=["POST"])
def generate_qr():
    student_id = request.form["student_id"]

    if student_id not in student_data:
        return "Invalid Student ID"

    # URL embedded inside QR code
    qr_data = url_for("result", student_id=student_id, _external=True)

    # Generate QR code
    qr = qrcode.make(qr_data)

    # Save QR as image (.png)
    qr_path = os.path.join(QR_FOLDER, f"{student_id}.png")
    qr.save(qr_path)

    return render_template(
        "qr.html",
        qr_path=qr_path)
# -------------------- LOGIN (WITHOUT QR) --------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        student_id = request.form["student_id"]
        password = request.form["password"]
        name = request.form.get("name")

        # FIRST TIME USER
        if student_id not in student_data:
            if not name:
                return render_template(
                    "login.html",
                    error="Name is required for first-time registration"
                )

            student_data[student_id] = {
              "name": name,
              "subjects": {
                  "Mathematics": random.randint(35, 100),
                  "Physics": random.randint(35, 100),
                  "Chemistry": random.randint(35, 100),
                  "English": random.randint(35, 100),
                  "Computer Science": random.randint(35, 100)
               },
              "attendance": random.randint(60, 100),
              "password": password
            }
            return redirect(url_for("result", student_id=student_id))


        # EXISTING USER → CHECK PASSWORD
        if student_data[student_id]["password"] == password:
            return redirect(url_for("result", student_id=student_id))

        return render_template("login.html", error="Incorrect Password")

    return render_template("login.html")

@app.route("/result/<student_id>")
def result(student_id):
    student = student_data.get(student_id)
    if not student:
        return "Invalid Student ID"

    status, total, average = calculate_status(
    student["subjects"],
    student["attendance"]
    )
    

    return render_template(
    "result.html",
    student=student,
    status=status,
    total=total,
    average=average,
    student_id=student_id
    )


@app.route("/download_pdf/<student_id>")
def download_pdf(student_id):
    student = student_data.get(student_id)
    if not student:
        return "Invalid Student ID"

    status, total, average = calculate_status(
        student["subjects"],
        student["attendance"]
    )

    pdf_path = f"static/{student_id}_report.pdf"
    c = canvas.Canvas(pdf_path, pagesize=A4)

    c.setFont("Helvetica-Bold", 14)
    c.drawString(100, 800, "Student Progress Report")

    c.setFont("Helvetica", 11)
    c.drawString(100, 770, f"Student ID: {student_id}")
    c.drawString(100, 750, f"Name: {student['name']}")
    c.drawString(100, 730, f"Attendance: {student['attendance']}%")
    c.drawString(100, 710, f"Status: {status}")

    # -------- SUBJECT-WISE MARKS --------
    c.setFont("Helvetica-Bold", 12)
    c.drawString(100, 680, "Subject-wise Marks:")

    c.setFont("Helvetica", 11)
    y = 660
    for subject, mark in student["subjects"].items():
        c.drawString(120, y, f"{subject}: {mark}")
        y -= 20

    # -------- TOTAL & AVERAGE --------
    c.drawString(100, y - 10, f"Total Marks: {total}")
    c.drawString(100, y - 30, f"Average Marks: {average}")

    # -------- QR CODE (OPTIONAL) --------
    qr_image_path = f"static/qr/{student_id}.png"
    if os.path.exists(qr_image_path):
        c.drawImage(qr_image_path, 350, 520, width=150, height=150)
    else:
        c.drawString(350, 520, "QR Code not generated")

    c.save()
    return f"PDF generated: <a href='/{pdf_path}'>Download Report</a>"
if __name__ == "__main__":
    app.run(debug=True)