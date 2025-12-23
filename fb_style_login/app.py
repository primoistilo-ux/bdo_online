from flask import Flask, render_template, request, redirect, session
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret")


def get_db():
    return sqlite3.connect(
        "users.db",
        timeout=10,
        check_same_thread=False
    )


@app.route("/")
def index():
    return redirect("/login")


# ---------- LOGIN ----------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        # FAKE LOGIN — kahit ano pwede
        email = request.form.get("email", "demo@email.com")

        db = get_db()
        cursor = db.cursor()

        # Kunin kahit anong existing user
        cursor.execute("SELECT id FROM users LIMIT 1")
        user = cursor.fetchone()

        # Kung walang user sa DB, gumawa ng demo user
        if not user:
            cursor.execute(
                """
                INSERT INTO users
                (email, username, password, birthday, phone, profile_image)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    "demo@email.com",
                    "demo_user",
                    generate_password_hash("password"),
                    "",
                    "",
                    "default.png"
                )
            )
            db.commit()
            user_id = cursor.lastrowid
        else:
            user_id = user[0]

        db.close()

        # FAKE LOGIN SUCCESS
        session["temp_user"] = user_id
        session["otp_attempts"] = 0

        return redirect("/otp")

    return render_template("login.html")



# ---------- FAKE OTP ----------
@app.route("/otp", methods=["GET", "POST"])
def otp():
    if "temp_user" not in session:
        return redirect("/login")

    error = None

    if request.method == "POST":
        session["otp_attempts"] += 1

        if session["otp_attempts"] < 3:
            error = "Invalid OTP. Please check the code and try again."
        else:
            session["user_id"] = session["temp_user"]
            session.pop("temp_user")
            session.pop("otp_attempts")
            return redirect("/dashboard")

    return render_template("otp.html", error=error)


# ---------- DASHBOARD ----------
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        "SELECT username, email, birthday, phone, profile_image FROM users WHERE id=?",
        (session["user_id"],)
    )
    user = cursor.fetchone()
    db.close()

    return render_template(
        "dashboard.html",
        username=user[0],
        email=user[1],
        birthday=user[2],
        phone=user[3],
        profile_image=user[4]
    )


# ---------- FAKE REGISTER (SAFE DEMO) ----------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        if session.get("registering"):
            return redirect("/login")

        session["registering"] = True

        email = request.form.get("email", "demo@email.com")
        username = request.form.get("username", "demo_user")
        password = request.form.get("password", "password")
        birthday = request.form.get("birthday", "")
        phone = request.form.get("phone", "")

        hashed = generate_password_hash(password)

        db = get_db()
        cursor = db.cursor()

        try:
            cursor.execute(
                """
                INSERT OR IGNORE INTO users
                (email, username, password, birthday, phone, profile_image)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (email, username, hashed, birthday, phone, "default.png")
            )
            db.commit()
        except Exception:
            pass
        finally:
            db.close()
            session.pop("registering", None)

        return redirect("/login")

    return render_template("register.html")


# ---------- LOGOUT ----------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
