# ==========================
# app.py (PART 1)
# ==========================

import os
import sqlite3
import uuid
from datetime import datetime
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    jsonify,
    flash
)
from werkzeug.utils import secure_filename

app = Flask(__name__)

app.secret_key = "civix_secret_key"

DB_NAME = "users.db"

UPLOAD_FOLDER = "static/uploads"

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    "png",
    "jpg",
    "jpeg",
    "gif",
    "webp"
}

# ==========================
# LOGIN CREDENTIALS
# ==========================

ADMIN_EMAIL = "admin@civix.com"
ADMIN_PASSWORD = "admin123"

DEPARTMENT_USERS = {
    "water": {
        "email": "water@civix.com",
        "password": "water123"
    },
    "electricity": {
        "email": "electricity@civix.com",
        "password": "electric123"
    },
    "police": {
        "email": "police@civix.com",
        "password": "police123"
    },
    "pwd": {
        "email": "pwd@civix.com",
        "password": "pwd123"
    },
    "cleanliness": {
        "email": "clean@civix.com",
        "password": "clean123"
    }
}

# ==========================
# DEPARTMENTS
# ==========================

DEPARTMENTS = {
    "water": {
        "name": "Water Department",
        "icon": "💧",
        "color": "#0ea5e9",
        "keywords": [
            "water",
            "pipe",
            "leak",
            "tap",
            "drain"
        ]
    },

    "electricity": {
        "name": "Electricity Department",
        "icon": "⚡",
        "color": "#f59e0b",
        "keywords": [
            "electricity",
            "power",
            "wire",
            "transformer",
            "street light"
        ]
    },

    "police": {
        "name": "Police Department",
        "icon": "🛡️",
        "color": "#6366f1",
        "keywords": [
            "crime",
            "fight",
            "robbery",
            "theft",
            "accident"
        ]
    },

    "pwd": {
        "name": "PWD / Roads",
        "icon": "🏗️",
        "color": "#f97316",
        "keywords": [
            "road",
            "bridge",
            "pothole",
            "construction"
        ]
    },

    "cleanliness": {
        "name": "Cleanliness Department",
        "icon": "🧹",
        "color": "#10b981",
        "keywords": [
            "garbage",
            "waste",
            "dirty",
            "smell"
        ]
    }
}

# ==========================
# DATABASE
# ==========================

def get_db_connection():

    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row

    return conn


def init_db():

    conn = get_db_connection()
    cursor = conn.cursor()

    # USERS TABLE
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        created_at TEXT
    )
    """)

    # COMPLAINTS TABLE
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS complaints(
        id TEXT PRIMARY KEY,
        user_name TEXT,
        phone TEXT,
        location TEXT,
        complaint_text TEXT,
        image_url TEXT,
        department TEXT,
        dept_name TEXT,
        dept_icon TEXT,
        priority TEXT,
        status TEXT,
        upvotes INTEGER DEFAULT 0,
        created_at TEXT
    )
    """)

    # STATUS HISTORY
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS complaint_history(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        complaint_id TEXT,
        status TEXT,
        updated_at TEXT
    )
    """)

    conn.commit()
    conn.close()


# ==========================
# HELPERS
# ==========================

def allowed_file(filename):

    return "." in filename and \
           filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def generate_ticket():

    return f"CIV-{uuid.uuid4().hex[:8].upper()}"


def detect_department(text):

    text = text.lower()

    best_department = "cleanliness"
    highest_score = 0

    for dept_key, dept_data in DEPARTMENTS.items():

        score = sum(
            1 for keyword in dept_data["keywords"]
            if keyword in text
        )

        if score > highest_score:

            highest_score = score
            best_department = dept_key

    return best_department


def detect_priority(text):

    text = text.lower()

    urgent_keywords = [
        "fire",
        "danger",
        "accident",
        "emergency",
        "dead"
    ]

    high_keywords = [
        "major",
        "broken",
        "huge",
        "serious"
    ]

    if any(word in text for word in urgent_keywords):
        return "High"

    if any(word in text for word in high_keywords):
        return "Medium"

    return "Low"


def save_complaint(
    complaint_id,
    user_name,
    phone,
    location,
    complaint_text,
    image_url,
    department,
    dept_name,
    dept_icon,
    priority
):

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO complaints(
        id,
        user_name,
        phone,
        location,
        complaint_text,
        image_url,
        department,
        dept_name,
        dept_icon,
        priority,
        status,
        created_at
    )
    VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
    """, (

        complaint_id,
        user_name,
        phone,
        location,
        complaint_text,
        image_url,
        department,
        dept_name,
        dept_icon,
        priority,
        "Pending",
        datetime.now().strftime(
            "%d %b %Y, %I:%M %p"
        )

    ))

    conn.commit()
    conn.close()


# ==========================
# AUTH ROUTES
# ==========================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        conn = get_db_connection()
        cursor = conn.cursor()

        try:

            cursor.execute("""
            INSERT INTO users(
                name,
                email,
                password,
                created_at
            )
            VALUES(?,?,?,?)
            """, (

                name,
                email,
                password,
                datetime.now().strftime(
                    "%d %b %Y"
                )

            ))

            conn.commit()

            flash("Registration Successful")
            return redirect("/login")

        except:

            flash("Email already exists")

        finally:

            conn.close()

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        # ADMIN LOGIN
        if (
            email == ADMIN_EMAIL
            and
            password == ADMIN_PASSWORD
        ):

            session["role"] = "admin"

            return redirect("/admin")

        # DEPARTMENT LOGIN
        for dept, creds in DEPARTMENT_USERS.items():

            if (
                creds["email"] == email
                and
                creds["password"] == password
            ):

                session["role"] = "department"
                session["department"] = dept

                return redirect("/dashboard")
# ==========================
# app.py (PART 2)
# CONTINUE BELOW PART 1
# ==========================

        # USER LOGIN
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
        SELECT *
        FROM users
        WHERE email=?
        AND password=?
        """, (

            email,
            password

        ))

        user = cursor.fetchone()

        conn.close()

        if user:

            session["role"] = "user"
            session["user_name"] = user["name"]
            session["user_email"] = user["email"]

            return redirect("/")

        flash("Invalid Credentials")

    return render_template("login.html")


@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")


# ==========================
# HOME PAGE
# ==========================

@app.route("/")
def home():

    if "role" not in session:
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT *
    FROM complaints
    ORDER BY rowid DESC
    """)

    complaints = cursor.fetchall()

    my_complaints = []

    if session["role"] == "user":

        cursor.execute("""
        SELECT *
        FROM complaints
        WHERE user_name=?
        ORDER BY rowid DESC
        """, (

            session["user_name"],

        ))

        my_complaints = cursor.fetchall()

    conn.close()

    return render_template(
        "index.html",
        complaints=complaints,
        my_complaints=my_complaints,
        departments=DEPARTMENTS,
        user_name=session.get("user_name")
    )


# ==========================
# FILE COMPLAINT
# ==========================

@app.route("/submit_complaint", methods=["POST"])
def submit_complaint():

    if session.get("role") != "user":
        return jsonify({
            "success": False
        })

    complaint_text = request.form.get(
        "complaint_text"
    )

    phone = request.form.get(
        "phone"
    )

    location = request.form.get(
        "location"
    )

    image_url = None

    # OPTIONAL IMAGE
    if "photo" in request.files:

        file = request.files["photo"]

        if (
            file
            and
            file.filename != ""
            and
            allowed_file(file.filename)
        ):

            filename = secure_filename(
                f"{uuid.uuid4()}_{file.filename}"
            )

            os.makedirs(
                app.config["UPLOAD_FOLDER"],
                exist_ok=True
            )

            save_path = os.path.join(
                app.config["UPLOAD_FOLDER"],
                filename
            )

            file.save(save_path)

            image_url = (
                f"/static/uploads/{filename}"
            )

    # SMART ROUTING
    department_key = detect_department(
        complaint_text
    )

    department = DEPARTMENTS[
        department_key
    ]

    priority = detect_priority(
        complaint_text
    )

    complaint_id = generate_ticket()

    save_complaint(

        complaint_id=complaint_id,

        user_name=session[
            "user_name"
        ],

        phone=phone,

        location=location,

        complaint_text=complaint_text,

        image_url=image_url,

        department=department_key,

        dept_name=department["name"],

        dept_icon=department["icon"],

        priority=priority
    )

    return jsonify({

        "success": True,
        "ticket_id": complaint_id

    })


# ==========================
# DEPARTMENT DASHBOARD
# ==========================

@app.route("/dashboard")
def dashboard():

    if (
        session.get("role")
        != "department"
    ):

        return redirect("/login")

    department = session[
        "department"
    ]

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT *
    FROM complaints
    WHERE department=?
    ORDER BY rowid DESC
    """, (

        department,

    ))

    complaints = cursor.fetchall()

    cursor.execute("""
    SELECT COUNT(*)
    FROM complaints
    WHERE department=?
    """, (

        department,

    ))

    total = cursor.fetchone()[0]

    cursor.execute("""
    SELECT COUNT(*)
    FROM complaints
    WHERE department=?
    AND status='Pending'
    """, (

        department,

    ))

    pending = cursor.fetchone()[0]

    cursor.execute("""
    SELECT COUNT(*)
    FROM complaints
    WHERE department=?
    AND status='Working'
    """, (

        department,

    ))

    working = cursor.fetchone()[0]

    cursor.execute("""
    SELECT COUNT(*)
    FROM complaints
    WHERE department=?
    AND status='Completed'
    """, (

        department,

    ))

    completed = cursor.fetchone()[0]

    conn.close()

    return render_template(

        "dashboard.html",

        complaints=complaints,

        total=total,

        pending=pending,

        working=working,

        completed=completed

    )


# ==========================
# UPDATE STATUS
# ==========================

@app.route(
    "/update_status/<complaint_id>",
    methods=["POST"]
)
def update_status(
    complaint_id
):

    if (
        session.get("role")
        != "department"
    ):
        return jsonify({
            "success": False
        })

    data = request.json

    new_status = data.get(
        "status"
    )

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
    UPDATE complaints
    SET status=?
    WHERE id=?
    """, (

        new_status,
        complaint_id

    ))

    cursor.execute("""
    INSERT INTO complaint_history(
        complaint_id,
        status,
        updated_at
    )
    VALUES(?,?,?)
    """, (

        complaint_id,
        new_status,
        datetime.now().strftime(
            "%d %b %Y, %I:%M %p"
        )

    ))

    conn.commit()
    conn.close()

    return jsonify({
        "success": True
    })
# ==========================
# app.py (PART 3)
# CONTINUE BELOW PART 2
# ==========================

# ==========================
# ADMIN DASHBOARD
# ==========================

@app.route("/admin")
def admin_dashboard():

    if session.get("role") != "admin":
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor()

    # TOTAL COMPLAINTS
    cursor.execute("""
    SELECT COUNT(*)
    FROM complaints
    """)

    total_complaints = cursor.fetchone()[0]

    # TOTAL USERS
    cursor.execute("""
    SELECT COUNT(*)
    FROM users
    """)

    total_users = cursor.fetchone()[0]

    # STATUS COUNTS
    cursor.execute("""
    SELECT COUNT(*)
    FROM complaints
    WHERE status='Pending'
    """)

    pending = cursor.fetchone()[0]

    cursor.execute("""
    SELECT COUNT(*)
    FROM complaints
    WHERE status='Working'
    """)

    working = cursor.fetchone()[0]

    cursor.execute("""
    SELECT COUNT(*)
    FROM complaints
    WHERE status='Completed'
    """)

    completed = cursor.fetchone()[0]

    # ALL COMPLAINTS
    cursor.execute("""
    SELECT *
    FROM complaints
    ORDER BY rowid DESC
    """)

    complaints = cursor.fetchall()

    # USERS LIST
    cursor.execute("""
    SELECT *
    FROM users
    ORDER BY id DESC
    """)

    users = cursor.fetchall()

    conn.close()

    return render_template(

        "admin_dashboard.html",

        total_complaints=total_complaints,
        total_users=total_users,

        pending=pending,
        working=working,
        completed=completed,

        complaints=complaints,
        users=users
    )


# ==========================
# UPVOTE COMPLAINT
# ==========================

@app.route(
    "/upvote/<complaint_id>",
    methods=["POST"]
)
def upvote_complaint(
    complaint_id
):

    if session.get("role") != "user":
        return jsonify({
            "success": False
        })

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
    UPDATE complaints
    SET upvotes = upvotes + 1
    WHERE id=?
    """, (

        complaint_id,

    ))

    conn.commit()
    conn.close()

    return jsonify({
        "success": True
    })


# ==========================
# SEARCH COMPLAINTS
# ==========================

@app.route("/search")
def search():

    if "role" not in session:
        return redirect("/login")

    keyword = request.args.get(
        "keyword",
        ""
    )

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT *
    FROM complaints
    WHERE complaint_text LIKE ?
    OR location LIKE ?
    OR dept_name LIKE ?
    ORDER BY rowid DESC
    """, (

        f"%{keyword}%",
        f"%{keyword}%",
        f"%{keyword}%"

    ))

    complaints = cursor.fetchall()

    conn.close()

    return render_template(

        "index.html",

        complaints=complaints,

        my_complaints=[],

        departments=DEPARTMENTS,

        user_name=session.get(
            "user_name"
        )
    )


# ==========================
# FILTER COMPLAINTS
# ==========================

@app.route("/filter")
def filter_complaints():

    status = request.args.get(
        "status"
    )

    department = request.args.get(
        "department"
    )

    conn = get_db_connection()
    cursor = conn.cursor()

    query = """
    SELECT *
    FROM complaints
    WHERE 1=1
    """

    params = []

    if status:

        query += """
        AND status=?
        """

        params.append(
            status
        )

    if department:

        query += """
        AND department=?
        """

        params.append(
            department
        )

    query += """
    ORDER BY rowid DESC
    """

    cursor.execute(
        query,
        params
    )

    complaints = cursor.fetchall()

    conn.close()

    return render_template(

        "index.html",

        complaints=complaints,

        my_complaints=[],

        departments=DEPARTMENTS,

        user_name=session.get(
            "user_name"
        )
    )


# ==========================
# DELETE COMPLAINT
# ADMIN ONLY
# ==========================

@app.route(
    "/delete_complaint/<complaint_id>"
)
def delete_complaint(
    complaint_id
):

    if session.get(
        "role"
    ) != "admin":

        return redirect(
            "/login"
        )

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
    DELETE FROM complaints
    WHERE id=?
    """, (

        complaint_id,

    ))

    conn.commit()
    conn.close()

    flash(
        "Complaint Deleted"
    )

    return redirect(
        "/admin"
    )


# ==========================
# MAIN
# ==========================

if __name__ == "__main__":

    os.makedirs(
        UPLOAD_FOLDER,
        exist_ok=True
    )

    init_db()

    app.run(
        debug=True
    )