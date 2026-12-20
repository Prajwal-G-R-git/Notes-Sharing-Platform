import os
import re
import uuid
from functools import wraps

from flask import (
    Flask,
    abort,
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from flask_wtf.csrf import CSRFError, CSRFProtect
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from config import Config
from database import (
    DatabaseError,
    create_note,
    create_user,
    delete_note_by_id,
    get_all_notes,
    get_dashboard_stats,
    get_filter_options,
    get_note_by_id,
    get_notes_by_user,
    get_user_by_email,
)

app = Flask(__name__)
app.config.from_object(Config)

# Ensure the local uploads directory exists
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

# Enable global CSRF protection for all POST forms
csrf = CSRFProtect(app)

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

STANDARD_SEMESTERS = [
    "Semester 1",
    "Semester 2",
    "Semester 3",
    "Semester 4",
    "Semester 5",
    "Semester 6",
    "Semester 7",
    "Semester 8",
]


def allowed_pdf_file(file_storage):
    """Validate both the .pdf extension and the %PDF- file magic header."""
    filename = file_storage.filename or ""
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    if ext not in app.config["ALLOWED_EXTENSIONS"]:
        return False

    # Peek at the first 5 bytes to confirm it is a real PDF
    header = file_storage.stream.read(5)
    file_storage.stream.seek(0)
    return header == b"%PDF-"


def login_required(view_func):
    """Decorator to protect routes that require an authenticated user session."""

    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("login", next=request.path))
        return view_func(*args, **kwargs)

    return wrapped_view


@app.context_processor
def inject_user_context():
    """Make current logged-in user info available in all Jinja templates."""
    return {
        "current_user_id": session.get("user_id"),
        "current_user_name": session.get("user_name"),
        "current_user_email": session.get("user_email"),
    }


# ------------------------------------------------------------------
# Public Routes
# ------------------------------------------------------------------


@app.route("/")
def index():
    """Render the public landing page."""
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    """Handle student registration with validation and password hashing."""
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    form_data = {"name": "", "email": ""}

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        form_data = {"name": name, "email": email}

        # Server-side input validation
        if not name or len(name) < 2 or len(name) > 100:
            flash("Full name must be between 2 and 100 characters.", "danger")
            return render_template("register.html", form_data=form_data)

        if not email or not EMAIL_REGEX.match(email) or len(email) > 150:
            flash("Please enter a valid email address.", "danger")
            return render_template("register.html", form_data=form_data)

        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "danger")
            return render_template("register.html", form_data=form_data)

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template("register.html", form_data=form_data)

        try:
            existing_user = get_user_by_email(email)
            if existing_user:
                flash("An account with this email already exists. Please log in.", "danger")
                return render_template("register.html", form_data=form_data)

            hashed_password = generate_password_hash(password)
            create_user(name, email, hashed_password)
            flash("Account created successfully! Please log in.", "success")
            return redirect(url_for("login"))
        except DatabaseError:
            flash("Database connection error. Please check your MySQL configuration and try again.", "danger")
            return render_template("register.html", form_data=form_data)

    return render_template("register.html", form_data=form_data)


@app.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate student credentials and initialize Flask session."""
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    email = ""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Please enter both email and password.", "danger")
            return render_template("login.html", email=email)

        try:
            user = get_user_by_email(email)
        except DatabaseError:
            flash("Database connection error. Please check your MySQL configuration and try again.", "danger")
            return render_template("login.html", email=email)

        if user and check_password_hash(user["password"], password):
            session.clear()
            session.permanent = True
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session["user_email"] = user["email"]
            flash(f"Welcome back, {user['name']}!", "success")

            next_url = request.args.get("next", "")
            # Prevent open redirect: only allow relative internal paths
            if next_url.startswith("/") and not next_url.startswith("//"):
                return redirect(next_url)
            return redirect(url_for("dashboard"))

        flash("Invalid email or password. Please try again.", "danger")

    return render_template("login.html", email=email)


@app.route("/logout", methods=["POST", "GET"])
def logout():
    """Clear the active user session and redirect to the landing page."""
    session.clear()
    flash("You have been logged out successfully.", "info")
    return redirect(url_for("login"))


# ------------------------------------------------------------------
# Authenticated Student Workspace Routes
# ------------------------------------------------------------------


@app.route("/dashboard")
@login_required
def dashboard():
    """Display student dashboard with statistics, recent notes, and popular subjects."""
    stats = {
        "total_notes": 0,
        "my_uploads": 0,
        "total_subjects": 0,
        "recent_notes": [],
        "popular_subjects": [],
    }
    try:
        stats = get_dashboard_stats(session["user_id"])
    except DatabaseError:
        flash("Could not load dashboard data from MySQL. Please verify your database connection.", "danger")

    return render_template("dashboard.html", stats=stats)


@app.route("/browse")
def browse():
    """Browse, search, and filter all shared academic notes."""
    search_query = request.args.get("q", "").strip()
    subject_filter = request.args.get("subject", "").strip()
    semester_filter = request.args.get("semester", "").strip()

    notes = []
    subjects = []
    semesters = []

    try:
        notes = get_all_notes(
            search_query=search_query,
            subject_filter=subject_filter,
            semester_filter=semester_filter,
        )
        subjects, semesters = get_filter_options()
    except DatabaseError:
        flash("Unable to fetch notes from MySQL. Please check your database connection.", "danger")

    return render_template(
        "browse.html",
        notes=notes,
        subjects=subjects,
        semesters=semesters,
        search_query=search_query,
        subject_filter=subject_filter,
        semester_filter=semester_filter,
    )


@app.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    """Handle PDF note uploads with server-side validation and secure storage."""
    form_data = {"title": "", "subject": "", "semester": "", "description": ""}

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        subject = request.form.get("subject", "").strip()
        semester = request.form.get("semester", "").strip()
        description = request.form.get("description", "").strip()
        pdf_file = request.files.get("pdf_file")

        form_data = {
            "title": title,
            "subject": subject,
            "semester": semester,
            "description": description,
        }

        if not title or len(title) < 3 or len(title) > 200:
            flash("Note title must be between 3 and 200 characters.", "danger")
            return render_template("upload.html", form_data=form_data, semesters=STANDARD_SEMESTERS)

        if not subject or len(subject) < 2 or len(subject) > 100:
            flash("Subject must be between 2 and 100 characters.", "danger")
            return render_template("upload.html", form_data=form_data, semesters=STANDARD_SEMESTERS)

        if not semester or len(semester) > 50:
            flash("Please select a valid semester.", "danger")
            return render_template("upload.html", form_data=form_data, semesters=STANDARD_SEMESTERS)

        if not pdf_file or not pdf_file.filename:
            flash("Please choose a PDF file to upload.", "danger")
            return render_template("upload.html", form_data=form_data, semesters=STANDARD_SEMESTERS)

        if not allowed_pdf_file(pdf_file):
            flash("Invalid file. Only genuine PDF files (.pdf) up to 16 MB are allowed.", "danger")
            return render_template("upload.html", form_data=form_data, semesters=STANDARD_SEMESTERS)

        # Generate a unique, path-traversal-safe filename
        safe_original = secure_filename(pdf_file.filename)
        unique_filename = f"{uuid.uuid4().hex}_{safe_original}"
        save_path = os.path.join(app.config["UPLOAD_FOLDER"], unique_filename)

        try:
            pdf_file.save(save_path)
            create_note(
                title=title,
                subject=subject,
                semester=semester,
                description=description,
                filename=unique_filename,
                uploaded_by=session["user_id"],
            )
            flash("Your note has been uploaded and shared successfully!", "success")
            return redirect(url_for("my_uploads"))
        except DatabaseError:
            # Roll back saved file if DB insert fails
            if os.path.exists(save_path):
                os.remove(save_path)
            flash("Database error while saving note metadata. Please try again.", "danger")
        except OSError:
            flash("Failed to save the uploaded PDF file on the server.", "danger")

    return render_template("upload.html", form_data=form_data, semesters=STANDARD_SEMESTERS)


@app.route("/my-uploads")
@login_required
def my_uploads():
    """Display notes uploaded by the currently logged-in student."""
    notes = []
    try:
        notes = get_notes_by_user(session["user_id"])
    except DatabaseError:
        flash("Unable to load your uploads from MySQL.", "danger")

    return render_template("my_uploads.html", notes=notes)


@app.route("/download/<int:note_id>")
def download(note_id):
    """Serve an uploaded PDF file for download without exposing server paths."""
    try:
        note = get_note_by_id(note_id)
    except DatabaseError:
        flash("Database error while retrieving note.", "danger")
        return redirect(url_for("browse"))

    if not note:
        abort(404)

    # Strip any directory components to guard against path traversal
    safe_filename = os.path.basename(note["filename"])
    file_path = os.path.join(app.config["UPLOAD_FOLDER"], safe_filename)

    if not os.path.isfile(file_path):
        flash("The PDF file for this note is missing from server storage.", "warning")
        return redirect(request.referrer or url_for("browse"))

    download_title = secure_filename(note["title"]) or "note"
    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        safe_filename,
        as_attachment=True,
        download_name=f"{download_title}.pdf",
    )


@app.route("/delete/<int:note_id>", methods=["POST"])
@login_required
def delete_note(note_id):
    """Delete a note and its local PDF file after verifying ownership."""
    try:
        note = get_note_by_id(note_id)
    except DatabaseError:
        flash("Database error while verifying note ownership.", "danger")
        return redirect(url_for("my_uploads"))

    if not note:
        flash("Note not found.", "warning")
        return redirect(url_for("my_uploads"))

    if note["uploaded_by"] != session["user_id"]:
        flash("Unauthorized: You can only delete notes that you uploaded.", "danger")
        return redirect(url_for("my_uploads"))

    try:
        deleted_rows = delete_note_by_id(note_id, session["user_id"])
    except DatabaseError:
        flash("Database error while deleting the note.", "danger")
        return redirect(url_for("my_uploads"))

    if deleted_rows == 0:
        flash("Note could not be deleted or you do not have permission.", "danger")
        return redirect(url_for("my_uploads"))

    # Remove the local PDF file safely
    safe_filename = os.path.basename(note["filename"])
    file_path = os.path.join(app.config["UPLOAD_FOLDER"], safe_filename)
    if os.path.isfile(file_path):
        try:
            os.remove(file_path)
        except OSError:
            flash("Note record deleted, but the local file could not be removed.", "warning")
            return redirect(url_for("my_uploads"))

    flash("Note deleted successfully.", "success")
    return redirect(url_for("my_uploads"))


# ------------------------------------------------------------------
# Error Handlers
# ------------------------------------------------------------------


@app.errorhandler(413)
def file_too_large(error):
    flash("The uploaded file exceeds the 16 MB maximum size limit.", "danger")
    return redirect(url_for("upload"))


@app.errorhandler(404)
def page_not_found(error):
    flash("The requested page or note was not found.", "warning")
    return redirect(url_for("browse"))


@app.errorhandler(CSRFError)
def handle_csrf_error(error):
    flash("Your form session expired or failed security validation. Please try again.", "danger")
    return redirect(request.referrer or url_for("index"))


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
