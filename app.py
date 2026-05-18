# app.py

import os
import sqlite3
import uuid
from datetime import datetime

from flask import Flask, render_template, request, jsonify, session, redirect
from werkzeug.utils import secure_filename

app = Flask(__name__)

app.secret_key = "civix-secret-key"

app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

DB_NAME = "users.db"

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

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

DEPARTMENTS = {
    "water": {
        "name": "Water Supply Department",
        "icon": "💧",
        "color": "#0ea5e9",
        "keywords": ["water", "pipe", "leak", "drain"]
    },
    "electricity": {
        "name": "Electricity Board",
        "icon": "⚡",
        "color": "#f59e0b",
        "keywords": ["electricity", "power", "wire"]
    },
    "police": {
        "name": "Police Department",
        "icon": "🛡️",
        "color": "#6366f1",
        "keywords": ["crime", "fight", "theft"]
    },
    "pwd": {
        "name": "PWD / Roads",
        "icon": "🏗️",
        "color": "#f97316",
        "keywords": ["road", "bridge", "pothole"]
    },
    "cleanliness": {
        "name": "Cleanliness Department",
        "icon": "🧹",
        "color": "#10b981",
        "keywords": ["garbage", "dirty", "waste"]
    }
}


def init_db():

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        password TEXT
    )
    """)

    conn.commit()
    conn.close()


def init_complaints_table():

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS complaints(
        id TEXT PRIMARY KEY,
        name TEXT,
        phone TEXT,
        location TEXT,
        text TEXT,
        image_url TEXT,
        department TEXT,
        dept_name TEXT,
        dept_icon TEXT,
        dept_color TEXT,
        status TEXT,
        timestamp_display TEXT
    )
    """)

    conn.commit()
    conn.close()


def save_complaint(complaint):

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO complaints(
        id,
        name,
        phone,
        location,
        text,
        image_url,
        department,
        dept_name,
        dept_icon,
        dept_color,
        status,
        timestamp_display
    )
    VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
    """, (

        complaint['id'],
        complaint['name'],
        complaint['phone'],
        complaint['location'],
        complaint['text'],
        complaint['image_url'],
        complaint['department'],
        complaint['dept_name'],
        complaint['dept_icon'],
        complaint['dept_color'],
        complaint['status'],
        complaint['timestamp_display']

    ))

    conn.commit()
    conn.close()


def get_all_complaints():

    conn = sqlite3.connect(DB_NAME)

    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    cursor.execute("""
    SELECT * FROM complaints
    ORDER BY rowid DESC
    """)

    rows = cursor.fetchall()

    conn.close()

    return [dict(row) for row in rows]


def allowed_file(filename):

    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def route_complaint(text):

    text = text.lower()

    best_dept = "cleanliness"
    best_score = 0

    for dept_key, dept in DEPARTMENTS.items():

        score = sum(
            1 for kw in dept["keywords"]
            if kw in text
        )

        if score > best_score:
            best_score = score
            best_dept = dept_key

    return {
        "department": best_dept
    }


@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        try:

            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()

            cursor.execute(
                "INSERT INTO users(name,email,password) VALUES(?,?,?)",
                (name, email, password)
            )

            conn.commit()
            conn.close()

            return redirect('/login')

        except:
            return "Email already exists"

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']

        for dept, creds in DEPARTMENT_USERS.items():

            if creds['email'] == email and creds['password'] == password:

                session['user_type'] = 'department'
                session['department'] = dept

                return redirect('/dashboard')

        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM users WHERE email=? AND password=?",
            (email, password)
        )

        user = cursor.fetchone()

        conn.close()

        if user:

            session['user_type'] = 'public'
            session['user'] = user[1]

            return redirect('/')

        return "Invalid Credentials"

    return render_template('login.html')


@app.route('/logout')
def logout():

    session.clear()

    return redirect('/login')


@app.route('/')
def index():

    if 'user' not in session and \
       session.get('user_type') != 'department':

        return redirect('/login')

    complaints = get_all_complaints()

    stats = {
        "total": len(complaints),
        "pending": sum(
            1 for c in complaints
            if c['status'] == 'Pending'
        ),
        "resolved": sum(
            1 for c in complaints
            if c['status'] == 'Completed'
        )
    }

    my_complaints = []

    if session.get('user'):

        my_complaints = [
            c for c in complaints
            if c['name'] == session.get('user')
        ]

    return render_template(
        'index.html',
        departments=DEPARTMENTS,
        stats=stats,
        complaints=complaints,
        my_complaints=my_complaints
    )


@app.route('/submit', methods=['POST'])
def submit_complaint():

    text = request.form.get('complaint_text')
    name = request.form.get('name')
    phone = request.form.get('phone')
    location = request.form.get('location')

    image_url = None

    if 'photo' in request.files:

        file = request.files['photo']

        if file and file.filename and allowed_file(file.filename):

            filename = secure_filename(
                f"{uuid.uuid4()}_{file.filename}"
            )

            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

            save_path = os.path.join(
                app.config['UPLOAD_FOLDER'],
                filename
            )

            file.save(save_path)

            image_url = f"/static/uploads/{filename}"

    routing = route_complaint(text)

    dept_key = routing['department']
    dept_info = DEPARTMENTS[dept_key]

    complaint = {
        "id": f"CIV-{uuid.uuid4().hex[:6].upper()}",
        "name": name,
        "phone": phone,
        "location": location,
        "text": text,
        "image_url": image_url,
        "department": dept_key,
        "dept_name": dept_info["name"],
        "dept_icon": dept_info["icon"],
        "dept_color": dept_info["color"],
        "status": "Pending",
        "timestamp_display": datetime.now().strftime(
            "%d %b %Y, %I:%M %p"
        )
    }

    save_complaint(complaint)

    return jsonify({
        "success": True
    })


@app.route('/dashboard')
def dashboard():

    if session.get('user_type') != 'department':
        return redirect('/login')

    dept_filter = session.get('department')

    complaints = get_all_complaints()

    filtered = [
        c for c in complaints
        if c['department'] == dept_filter
    ]

    return render_template(
        'dashboard.html',
        complaints=filtered
    )


@app.route('/update_status/<ticket_id>', methods=['POST'])
def update_status(ticket_id):

    data = request.json

    new_status = data.get('status')

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
    UPDATE complaints
    SET status=?
    WHERE id=?
    """, (

        new_status,
        ticket_id

    ))

    conn.commit()
    conn.close()

    return jsonify({
        "success": True
    })


if __name__ == '__main__':

    os.makedirs('static/uploads', exist_ok=True)

    init_db()

    init_complaints_table()

    app.run(debug=True)