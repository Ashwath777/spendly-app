from flask import Flask, render_template, request, redirect, session
from datetime import date
import sqlite3

app = Flask(__name__)
app.secret_key = "secret123"

# CATEGORY DETECTION
def get_category(desc):
    desc = desc.lower()
    if "food" in desc:
        return "Food"
    elif "uber" in desc or "petrol" in desc:
        return "Travel"
    elif "movie" in desc:
        return "Entertainment"
    return "Other"

# INIT DATABASE
def init_db():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        password TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS expenses(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        date TEXT,
        description TEXT,
        category TEXT,
        amount REAL
    )
    """)

    conn.commit()
    conn.close()

init_db()

# REGISTER
@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()
        cursor.execute("INSERT INTO users(username,password) VALUES(?,?)", (username,password))
        conn.commit()
        conn.close()

        return redirect("/login")

    return render_template("register.html")

# LOGIN
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username=? AND password=?", (username,password))
        user = cursor.fetchone()

        if user:
            session["user_id"] = user[0]
            return redirect("/")

        return "Invalid Login"

    return render_template("login.html")

# LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

# ADD EXPENSE
@app.route("/add", methods=["GET","POST"])
def add():
    if "user_id" not in session:
        return redirect("/login")

    if request.method == "POST":
        date = request.form["date"]
        desc = request.form["description"]
        amount = float(request.form["amount"])

        category = get_category(desc)

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO expenses(user_id,date,description,category,amount) VALUES(?,?,?,?,?)",
            (session["user_id"], date, desc, category, amount)
        )

        conn.commit()
        conn.close()

        return redirect("/")

    return render_template("add.html")

@app.route("/")
def index():
    if "user_id" not in session:
        return redirect("/login")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM expenses WHERE user_id=?", (session["user_id"],))
    data = cursor.fetchall()

    total = sum(row[5] for row in data)

    # Budget alert
    budget = 5000
    alert = total > budget

    # Summary
    summary = {}
    for row in data:
        cat = row[4]
        amt = row[5]
        summary[cat] = summary.get(cat, 0) + amt

    top_category = max(summary, key=summary.get) if summary else "None"

    # ✅ NEW: Daily Expense
    today = str(date.today())
    daily_total = sum(row[5] for row in data if row[2] == today)

    conn.close()

    return render_template(
        "index.html",
        data=data,
        total=total,
        alert=alert,
        summary=summary,
        top_category=top_category,
        daily_total=daily_total
    )

if __name__ == "__main__":
    app.run(debug=True)