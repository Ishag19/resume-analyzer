from flask import Flask, render_template, request, redirect, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from resume_analyzer import analyze_resume

# ---------------- APP SETUP ----------------
app = Flask(__name__)
app.secret_key = "supersecretkey"

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# ---------------- USER MODEL ----------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

class ResumeResult (db.Model):
    id = db.Column(db.Integer, primary_key=True)
    score = db.Column(db.Integer)
    skills = db.Column(db.String(500))
    user_id = db.Column(db.Integer)


# ---------------- CREATE DATABASE ----------------
with app.app_context():
    db.create_all()

# ---------------- ROUTES ----------------

@app.route("/")
def home():
    if "user_id" in session:
        return redirect("/dashboard")
    return redirect("/login")


# -------- REGISTER --------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form.get("email")
        password = generate_password_hash(request.form.get("password"))
       

        if User.query.filter_by(email=email).first():
            return "Email already registered"

        user = User(email=email, password=password)
        db.session.add(user)
        db.session.commit()

        return redirect("/login")

    return render_template("register.html")


# -------- LOGIN --------
@app.route("/login", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        
        user = User.query.filter_by(email=email).first()

        if not user or not check_password_hash(user.password, password):
            error = "Invalid email or password or name"
        else:
            session["user_id"] = user.id
            return redirect("/dashboard")

    return render_template("login.html", error=error)


# -------- DASHBOARD --------
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    return render_template("dashboard.html")


# -------- LOGOUT --------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# -------- FORGOT PASSWORD --------
@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    message = None

    if request.method == "POST":
        email = request.form.get("email")

        print("EMAIL ENTERED:", email)   # 🔍 DEBUG

        user = User.query.filter_by(email=email).first()

        if user:
            session["reset_email"] = email
            return redirect("/reset-password")
        else:
            message = "Email not registered"

    return render_template("forgot_password.html", message=message)


# -------- RESET PASSWORD --------
@app.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    if "reset_email" not in session:
        return redirect("/login")

    if request.method == "POST":
        new_password = request.form.get("password")

        user = User.query.filter_by(email=session["reset_email"]).first()
        user.password = generate_password_hash(new_password)

        db.session.commit()

        session.pop("reset_email")

        return redirect("/login")

    return render_template("reset_password.html")

@app.route("/upload", methods=["GET", "POST"])
def upload():
    if "user_id" not in session:
        return redirect("/login")

    result = None

    if request.method == "POST":
           # -------- COMPARE MODE --------
        if "resume1" in request.files:
            file1 = request.files["resume1"]
            file2 = request.files["resume2"]

            res1 = analyze_resume(file1)
            res2 = analyze_resume(file2)

            return render_template("compare.html", r1=res1, r2=res2)

        file = request.files.get("resume")

        if file and file.filename.endswith(".pdf"):
            result = analyze_resume(file)
            session["last_result"] = result

            # SAVE TO DB
            new_result = ResumeResult(
                score=result["score"],
                skills=", ".join(result["skills"]),
                user_id=session["user_id"]
            )
            db.session.add(new_result)
            db.session.commit()

    return render_template("upload.html", result=result)

@app.route("/history")
def history():
    if "user_id" not in session:
        return redirect("/login")

    results = ResumeResult.query.filter_by(user_id=session["user_id"]).all()
    return render_template("history.html", results=results)
   
from flask import send_file
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

@app.route("/download")
def download():
    if "last_result" not in session:
        return "No report available"

    result = session["last_result"]

    file_path = "report.pdf"

    doc = SimpleDocTemplate(file_path)
    styles = getSampleStyleSheet()

    content = []

    # Title
    content.append(Paragraph("Resume Analysis Report", styles["Title"]))
    content.append(Spacer(1, 10))

    # Score
    content.append(Paragraph(f"Score: {result['score']}%", styles["Normal"]))
    content.append(Spacer(1, 10))

    # Skills
    content.append(Paragraph("Skills Found:", styles["Heading2"]))
    content.append(Paragraph(", ".join(result["skills"]), styles["Normal"]))
    content.append(Spacer(1, 10))

    # Jobs
    content.append(Paragraph("Recommended Jobs:", styles["Heading2"]))
    content.append(Paragraph(", ".join(result["jobs"]), styles["Normal"]))
    content.append(Spacer(1, 10))

    # Suggestions
    content.append(Paragraph("Suggestions:", styles["Heading2"]))
    content.append(Paragraph(", ".join(result["suggestions"]), styles["Normal"]))

    doc.build(content)

    # 🔥 THIS LINE MAKES IT DOWNLOAD
    return send_file(file_path, as_attachment=True)

@app.after_request
def add_header(response):
    response.headers["Cache-Control"] = "no-store"
    return response

# ---------------- RUN ----------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", port=5000)