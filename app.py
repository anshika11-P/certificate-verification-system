from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    send_file
)

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from io import BytesIO
from datetime import datetime

import qrcode
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader


app = Flask(__name__)

# ==========================================
# CONFIGURATION
# ==========================================

app.secret_key = "certificate-verification-secret-key"

app.config["SQLALCHEMY_DATABASE_URI"] = (
    "postgresql://postgres:anshika@localhost:5432/certification_verification"
)

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# ==========================================
# CERTIFICATE MODEL
# ==========================================

class Certificate(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    certificate_id = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    student_name = db.Column(
        db.String(100),
        nullable=False
    )

    role = db.Column(
        db.String(50),
        nullable=True
    )

    start_date = db.Column(
        db.String(50),
        nullable=True
    )

    end_date = db.Column(
        db.String(50),
        nullable=True
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="Active"
    )

    course = db.Column(
        db.String(100),
        nullable=False
    )

    issue_date = db.Column(
        db.String(50),
        nullable=False
    )


# ==========================================
# ADMIN MODEL
# ==========================================

class Admin(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    username = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    password = db.Column(
        db.String(100),
        nullable=False
    )


# ==========================================
# DATABASE UPDATE
# ==========================================

def update_database():

    try:

        db.session.execute(
            text("""
                ALTER TABLE certificate
                ADD COLUMN IF NOT EXISTS role VARCHAR(50)
            """)
        )

        db.session.execute(
            text("""
                ALTER TABLE certificate
                ADD COLUMN IF NOT EXISTS start_date VARCHAR(50)
            """)
        )

        db.session.execute(
            text("""
                ALTER TABLE certificate
                ADD COLUMN IF NOT EXISTS end_date VARCHAR(50)
            """)
        )

        db.session.execute(
            text("""
                ALTER TABLE certificate
                ADD COLUMN IF NOT EXISTS status VARCHAR(20)
            """)
        )

        db.session.execute(
            text("""
                UPDATE certificate
                SET status = 'Completed'
                WHERE status IS NULL
            """)
        )

        db.session.commit()

        print("Database update completed.")

    except Exception as e:

        db.session.rollback()

        print("Database update error:", e)


# ==========================================
# HOME / VERIFICATION PAGE
# ==========================================

@app.route("/")
def home():

    return render_template(
        "index.html"
    )


# ==========================================
# VERIFY CERTIFICATE
# ==========================================

@app.route(
    "/verify",
    methods=["GET", "POST"]
)
def verify():

    if request.method == "POST":

        certificate_id = request.form.get(
            "certificate_id"
        )

    else:

        certificate_id = request.args.get(
            "certificate_id"
        )

    if not certificate_id:

        return render_template(
            "certificate_result.html",
            certificate=None
        )

    certificate = Certificate.query.filter_by(
        certificate_id=certificate_id.strip()
    ).first()

    return render_template(
        "certificate_result.html",
        certificate=certificate
    )


# ==========================================
# ADMIN LOGIN
# ==========================================

@app.route(
    "/admin-login",
    methods=["GET", "POST"]
)
def admin_login():

    if request.method == "POST":

        username = request.form.get(
            "username"
        )

        password = request.form.get(
            "password"
        )

        admin = Admin.query.filter_by(
            username=username
        ).first()

        if admin and admin.password == password:

            session["admin_logged_in"] = True

            return redirect(
                url_for("admin_dashboard")
            )

        return render_template(
            "admin_login.html",
            error="Invalid username or password"
        )

    return render_template(
        "admin_login.html"
    )


# ==========================================
# ADMIN DASHBOARD
# ==========================================

@app.route("/admin-dashboard")
def admin_dashboard():

    if not session.get(
        "admin_logged_in"
    ):

        return redirect(
            url_for("admin_login")
        )

    certificates = Certificate.query.order_by(
        Certificate.id.desc()
    ).all()

    return render_template(
        "admin_dashboard.html",
        certificates=certificates
    )


# ==========================================
# ADMIN LOGOUT
# ==========================================

@app.route("/admin-logout")
def admin_logout():

    session.pop(
        "admin_logged_in",
        None
    )

    return redirect(
        url_for("admin_login")
    )


# ==========================================
# GENERATE CERTIFICATE ID
# ==========================================

def generate_certificate_id(role):

    year = datetime.now().year

    role_codes = {
        "Frontend": "FE",
        "Backend": "BE",
        "Fullstack": "FS",
        "Data Analyst": "DA"
    }

    role_code = role_codes.get(
        role,
        "IN"
    )

    prefix = f"HS-{year}-{role_code}-"

    last_certificate = Certificate.query.filter(
        Certificate.certificate_id.like(
            f"{prefix}%"
        )
    ).order_by(
        Certificate.id.desc()
    ).first()

    if last_certificate:

        try:

            last_number = int(
                last_certificate.certificate_id.split("-")[-1]
            )

        except ValueError:

            last_number = 0

        next_number = last_number + 1

    else:

        next_number = 1

    return (
        f"{prefix}{next_number:04d}"
    )


# ==========================================
# ADD CERTIFICATE
# ==========================================

@app.route(
    "/add-certificate",
    methods=["GET", "POST"]
)
def add_certificate():

    if not session.get(
        "admin_logged_in"
    ):

        return redirect(
            url_for("admin_login")
        )

    if request.method == "POST":

        student_name = request.form.get(
            "student_name"
        )

        role = request.form.get(
            "role"
        )

        start_date = request.form.get(
            "start_date"
        )

        end_date = request.form.get(
            "end_date"
        )

        status = request.form.get(
            "status"
        )

        course = request.form.get(
            "course"
        )

        issue_date = request.form.get(
            "issue_date"
        )

        certificate_id = generate_certificate_id(
            role
        )

        new_certificate = Certificate(

            certificate_id=certificate_id,

            student_name=student_name,

            role=role,

            start_date=start_date,

            end_date=end_date,

            status=status,

            course=course,

            issue_date=issue_date
        )

        try:

            db.session.add(
                new_certificate
            )

            db.session.commit()

            return redirect(
                url_for(
                    "admin_dashboard"
                )
            )

        except IntegrityError:

            db.session.rollback()

            return render_template(
                "add_certificate.html",
                error="Certificate could not be created. Please try again."
            )

    return render_template(
        "add_certificate.html"
    )


# ==========================================
# EDIT CERTIFICATE
# ==========================================

@app.route(
    "/edit-certificate/<int:certificate_id>",
    methods=["GET", "POST"]
)
def edit_certificate(certificate_id):

    if not session.get(
        "admin_logged_in"
    ):

        return redirect(
            url_for("admin_login")
        )

    certificate = Certificate.query.get_or_404(
        certificate_id
    )

    if request.method == "POST":

        certificate.student_name = request.form.get(
            "student_name"
        )

        certificate.role = request.form.get(
            "role"
        )

        certificate.start_date = request.form.get(
            "start_date"
        )

        certificate.end_date = request.form.get(
            "end_date"
        )

        certificate.status = request.form.get(
            "status"
        )

        certificate.course = request.form.get(
            "course"
        )

        certificate.issue_date = request.form.get(
            "issue_date"
        )

        try:

            db.session.commit()

            return redirect(
                url_for("admin_dashboard")
            )

        except Exception:

            db.session.rollback()

            return render_template(
                "edit_certificate.html",
                certificate=certificate,
                error="Certificate could not be updated."
            )

    return render_template(
        "edit_certificate.html",
        certificate=certificate
    )


# ==========================================
# REVOKE CERTIFICATE
# ==========================================

@app.route(
    "/revoke-certificate/<int:certificate_id>",
    methods=["POST"]
)
def revoke_certificate(certificate_id):

    if not session.get(
        "admin_logged_in"
    ):

        return redirect(
            url_for("admin_login")
        )

    certificate = Certificate.query.get_or_404(
        certificate_id
    )

    certificate.status = "Revoked"

    try:

        db.session.commit()

    except Exception:

        db.session.rollback()

    return redirect(
        url_for("admin_dashboard")
    )


# ==========================================
# QR CODE
# ==========================================

@app.route(
    "/certificate-qr/<int:certificate_id>"
)
def certificate_qr(certificate_id):

    certificate = Certificate.query.get_or_404(
        certificate_id
    )

    verification_url = url_for(
        "verify",
        certificate_id=certificate.certificate_id,
        _external=True
    )

    qr = qrcode.make(
        verification_url
    )

    qr_buffer = BytesIO()

    qr.save(
        qr_buffer,
        format="PNG"
    )

    qr_buffer.seek(0)

    return send_file(
        qr_buffer,
        mimetype="image/png"
    )


# ==========================================
# PDF DOWNLOAD
# ==========================================

@app.route(
    "/download-certificate/<int:certificate_id>"
)
def download_certificate(certificate_id):

    certificate = Certificate.query.get_or_404(
        certificate_id
    )

    pdf_buffer = BytesIO()

    pdf = canvas.Canvas(
        pdf_buffer
    )

    pdf.setTitle(
        "HalwaiSetu Internship Certificate"
    )

    # Border

    pdf.rect(
        40,
        40,
        520,
        710
    )

    # Branding

    pdf.setFont(
        "Helvetica-Bold",
        30
    )

    pdf.drawCentredString(
        300,
        700,
        "HALWAISETU"
    )

    pdf.setFont(
        "Helvetica-Bold",
        20
    )

    pdf.drawCentredString(
        300,
        655,
        "CERTIFICATE OF INTERNSHIP"
    )

    pdf.setFont(
        "Helvetica",
        12
    )

    pdf.drawCentredString(
        300,
        615,
        "This certificate is proudly presented to"
    )

    pdf.setFont(
        "Helvetica-Bold",
        26
    )

    pdf.drawCentredString(
        300,
        570,
        certificate.student_name
    )

    pdf.setFont(
        "Helvetica-Bold",
        16
    )

    pdf.drawCentredString(
        300,
        530,
        certificate.role or "Intern"
    )

    pdf.setFont(
        "Helvetica",
        13
    )

    pdf.drawCentredString(
        300,
        495,
        f"Course: {certificate.course}"
    )

    pdf.drawCentredString(
        300,
        465,
        f"Duration: {certificate.start_date or '-'} to {certificate.end_date or '-'}"
    )

    pdf.drawCentredString(
        300,
        435,
        f"Issue Date: {certificate.issue_date}"
    )

    pdf.drawCentredString(
        300,
        405,
        f"Certificate ID: {certificate.certificate_id}"
    )

    pdf.setFont(
        "Helvetica-Bold",
        14
    )

    pdf.drawCentredString(
        300,
        365,
        f"Status: {certificate.status}"
    )

    # QR Code inside PDF

    verification_url = url_for(
        "verify",
        certificate_id=certificate.certificate_id,
        _external=True
    )

    qr = qrcode.make(
        verification_url
    )

    qr_buffer = BytesIO()

    qr.save(
        qr_buffer,
        format="PNG"
    )

    qr_buffer.seek(0)

    qr_image = ImageReader(
        qr_buffer
    )

    pdf.drawImage(
        qr_image,
        235,
        130,
        width=130,
        height=130
    )

    pdf.setFont(
        "Helvetica",
        10
    )

    pdf.drawCentredString(
        300,
        110,
        "Scan to verify this certificate"
    )

    pdf.setFont(
        "Helvetica",
        10
    )

    pdf.drawCentredString(
        300,
        70,
        "HalwaiSetu Certificate Verification System"
    )

    pdf.save()

    pdf_buffer.seek(0)

    return send_file(

        pdf_buffer,

        as_attachment=True,

        download_name=(
            f"{certificate.certificate_id}.pdf"
        ),

        mimetype="application/pdf"
    )


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

with app.app_context():

    db.create_all()

    update_database()

    admin = Admin.query.filter_by(
        username="admin"
    ).first()

    if not admin:

        admin = Admin(
            username="admin",
            password="admin123"
        )

        db.session.add(
            admin
        )

        db.session.commit()


# ==========================================
# RUN
# ==========================================

if __name__ == "__main__":

    app.run(
        debug=True
    )