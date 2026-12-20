# NoteNest — Notes Sharing Platform

A clean, modern, college-level **DBMS Mini Project** built with **Python (Flask)**, **MySQL**, and **Bootstrap 5**. NoteNest provides a centralized platform where students can register, upload PDF academic notes, search and filter notes by subject or semester, download shared notes, and manage their own uploads.

---

## 1. Project Introduction & Objectives

Students frequently share lecture notes, lab manuals, and exam preparation guides across scattered messaging groups where files get lost over time. **NoteNest** solves this by storing note metadata in a structured relational MySQL database and serving PDF files cleanly from local storage.

### Objectives
- Provide a centralized, searchable repository for academic PDF notes.
- Implement secure student authentication using password hashing and server-side sessions.
- Demonstrate relational database design (**1-to-Many** relationship between `users` and `notes`) with primary keys, foreign keys, and parameterized SQL queries.
- Implement full **CRUD** (Create, Read, Update/Filter, Delete) operations cleanly.

---

## 2. Features

- **Landing Page (`/`):** Clean SaaS introduction with hero section, feature highlights, and call-to-action links.
- **Student Authentication (`/register`, `/login`, `/logout`):**
  - Full name, email, password, and confirm-password validation.
  - Duplicate email checks.
  - Password hashing using `werkzeug.security` (`generate_password_hash` / `check_password_hash`).
  - Session-based login state with `@login_required` route protection.
- **Student Dashboard (`/dashboard`):**
  - Personalized welcome banner.
  - Live MySQL statistics: **Total Notes**, **My Uploads**, and **Available Subjects**.
  - Recently uploaded notes and popular subjects breakdown.
- **Browse & Smart Search (`/browse`):**
  - Database-backed keyword search (`LIKE` across title, subject, description, and uploader name).
  - Dropdown filters for **Subject** and **Semester**.
  - Friendly empty state when no matching notes exist.
- **Upload Notes (`/upload`):**
  - Drag-and-drop or file-picker PDF upload (16 MB limit).
  - Server-side validation of `.pdf` extension and `%PDF-` file header.
  - Unique UUID-prefixed filenames via `secure_filename` to prevent collisions and path traversal.
- **My Uploads & Delete (`/my-uploads`, `/delete/<id>`):**
  - Lists only notes uploaded by the currently logged-in student.
  - Ownership verification before deletion (users can only delete their own notes).
  - Confirmation modal before deleting both the MySQL record and the local PDF file.
- **One-Click Download (`/download/<id>`):**
  - Downloads any publicly shared PDF safely using `send_from_directory` without exposing server-side file paths.

---

## 3. Technologies Used

| Layer | Technology |
| :--- | :--- |
| **Frontend** | HTML5, CSS3, JavaScript, Bootstrap 5, Bootstrap Icons, Inter Font |
| **Backend** | Python 3, Flask, Flask-WTF (CSRF Protection), Werkzeug Security |
| **Database** | MySQL, `mysql-connector-python` |
| **File Storage** | Local filesystem (`uploads/` directory) |

---

## 4. Database Schema & ER Diagram Explanation

Database name: `notes_sharing_db`

### Entity-Relationship (ER) Overview

```text
+-----------------------+          1     M          +-----------------------+
|         users         | ------------------------< |         notes         |
+-----------------------+   uploads / uploaded_by   +-----------------------+
| PK  id (INT)          |                           | PK  id (INT)          |
|     name              |                           |     title             |
| UQ  email             |                           |     subject           |
|     password          |                           |     semester          |
|     created_at        |                           |     description       |
+-----------------------+                           |     filename          |
                                                    | FK  uploaded_by       |
                                                    |     uploaded_at       |
                                                    +-----------------------+
```

### Relationship
- **One-to-Many (`1:M`)**: One user in `users` can upload many notes in `notes`, while each note in `notes` belongs to exactly one user via the foreign key `notes.uploaded_by -> users.id` with `ON DELETE CASCADE`.

### Tables
1. **`users`**
   - `id` (`INT`, `PRIMARY KEY`, `AUTO_INCREMENT`)
   - `name` (`VARCHAR(100)`, `NOT NULL`)
   - `email` (`VARCHAR(150)`, `UNIQUE`, `NOT NULL`)
   - `password` (`VARCHAR(255)`, `NOT NULL` — stores salted password hashes, never plain text)
   - `created_at` (`TIMESTAMP DEFAULT CURRENT_TIMESTAMP`)
2. **`notes`**
   - `id` (`INT`, `PRIMARY KEY`, `AUTO_INCREMENT`)
   - `title` (`VARCHAR(200)`, `NOT NULL`)
   - `subject` (`VARCHAR(100)`, `NOT NULL`)
   - `semester` (`VARCHAR(50)`, `NOT NULL`)
   - `description` (`TEXT`)
   - `filename` (`VARCHAR(255)`, `NOT NULL`)
   - `uploaded_by` (`INT`, `NOT NULL`, `FOREIGN KEY REFERENCES users(id)`)
   - `uploaded_at` (`TIMESTAMP DEFAULT CURRENT_TIMESTAMP`)

---

## 5. CRUD Operations Explained (For DBMS Viva)

All SQL queries in `database.py` use **parameterized queries (`%s` placeholders)** to prevent SQL Injection.

- **CREATE (`INSERT`):**
  - `create_user()` inserts a new student row into `users` during registration.
  - `create_note()` inserts note metadata and the uploader's `user_id` into `notes` when a PDF is uploaded.
- **READ (`SELECT` & `INNER JOIN`):**
  - `get_user_by_email()` fetches a user row for login verification.
  - `get_all_notes()` performs an `INNER JOIN` between `notes` and `users` and applies optional `LIKE` search and `WHERE` filters for subject/semester.
  - `get_dashboard_stats()` uses aggregate SQL functions (`COUNT(*)`, `COUNT(DISTINCT subject)`, `GROUP BY subject`) to compute live metrics.
- **DELETE (`DELETE`):**
  - `delete_note_by_id()` executes `DELETE FROM notes WHERE id = %s AND uploaded_by = %s`, ensuring a student can only delete records they own.

---

## 6. Installation & MySQL Setup Instructions

### Step 1: Clone / Open the Project Directory
```bash
cd notes-sharing-platform
```

### Step 2: Create & Activate a Python Virtual Environment
**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Database Setup (Zero-Setup SQLite by Default, or Optional MySQL)

**Option A — Built-in SQLite (Default, No External Software Needed):**
NoteNest uses Python's built-in `sqlite3` by default (`DB_BACKEND = "sqlite"` in `config.py`). When you run the app, it automatically creates `notes_sharing.db` with the `users` and `notes` tables and foreign keys—no MySQL installation required.

**Option B — External MySQL Server (Optional):**
1. Start your MySQL Server (e.g., MySQL Workbench, XAMPP, or system MySQL service).
2. Run `schema.sql` using MySQL CLI or MySQL Workbench:
   ```bash
   mysql -u root -p < schema.sql
   ```
3. Set `DB_BACKEND=mysql` and your MySQL credentials in `config.py` or environment variables:
   ```powershell
   $env:DB_BACKEND = "mysql"
   $env:MYSQL_USER = "root"
   $env:MYSQL_PASSWORD = "your_mysql_password"
   $env:MYSQL_DATABASE = "notes_sharing_db"
   ```

### Step 5: Run the Application
```bash
python app.py
```
Open your browser and visit:
**`http://127.0.0.1:5000`**

---

## 7. Common Troubleshooting

- **`Unable to connect to MySQL database`:** Verify MySQL Server is running and that `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, and `MYSQL_PASSWORD` in `config.py` match your local MySQL setup.
- **`Unknown database 'notes_sharing_db'`:** Make sure you executed `schema.sql` in MySQL before running `app.py`.
- **Sample notes show "file missing" on download:** The sample `INSERT` rows in `schema.sql` are metadata examples; upload a real PDF through `/upload` to test end-to-end file storage and download.
- **`413 Request Entity Too Large`:** Uploaded PDFs must be 16 MB or smaller.
