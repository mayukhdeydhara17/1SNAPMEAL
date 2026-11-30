import os, json, base64, re, time, sqlite3, secrets, hmac
from datetime import timedelta
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, g, abort
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
UPLOAD_FOLDER = os.path.join("static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
ALLOWED = {"png", "jpg", "jpeg", "webp"}
client = OpenAI() if os.getenv("OPENAI_API_KEY") else None

# Hackathon demo data only. Values are illustrative estimates, not clinical advice.
DEMO_MEALS = {
    "rice dal": {"name":"Rice + Dal", "calories":420, "protein":13, "carbs":76, "fat":7,
                 "swap":"Try a little more vegetables and keep the portion balanced."},
    "roti paneer": {"name":"Roti + Paneer", "calories":510, "protein":22, "carbs":54, "fat":22,
                    "swap":"Add a serving of vegetables; choose a less-oily preparation."},
    "salad": {"name":"Vegetable Salad", "calories":180, "protein":6, "carbs":24, "fat":8,
              "swap":"Add a protein source such as beans, paneer or egg if suitable."},
    "chips": {"name":"Packaged Chips", "calories":280, "protein":4, "carbs":28, "fat":18,
              "swap":"Try roasted chana, fruit or unsalted makhana instead."}
}

def rule_analysis(meal, condition):
    key = (meal or "").lower()
    item = next((v for k, v in DEMO_MEALS.items() if k in key), DEMO_MEALS["rice dal"])
    tags = []
    if condition == "High blood pressure":
        tags.append("Check sodium: packaged and salty foods may be less suitable.")
    elif condition == "Diabetes":
        tags.append("Pay attention to carbohydrate portions and pair them with fibre and protein.")
    elif condition == "High cholesterol":
        tags.append("Consider fibre-rich foods and limit frequent high-saturated-fat choices.")
    elif condition == "None":
        tags.append("Aim for variety and a balanced plate.")
    else:
        tags.append("Follow the food guidance provided by your qualified clinician.")
    return {
        "meal": item["name"], "calories": item["calories"],
        "protein": item["protein"], "carbs": item["carbs"], "fat": item["fat"],
        "tag": "BETTER TO LIMIT" if "Chips" in item["name"] else "BALANCED START",
        "reason": tags[0],
        "swap": item["swap"],
        "source": "Hackathon demo estimates"
    }

def ai_analyze(image_path, condition):
    if not client:
        return None
    with open(image_path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode("utf-8")
    ext = image_path.rsplit(".", 1)[-1].lower()
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
    prompt = (
        "Identify visible foods in this meal photo. Return ONLY valid JSON with keys: "
        "meal (short string), calories (integer estimate), protein (integer grams), "
        "carbs (integer grams), fat (integer grams), tag (one of BALANCED START, "
        "CHECK PORTION, BETTER TO LIMIT), reason (one cautious sentence), "
        "swap (one general food alternative). User-selected context: " + condition + ". "
        "State uncertainty if food or portion is unclear. Do not diagnose or prescribe."
    )
    response = client.chat.completions.create(
        model=os.getenv("OPENAI_VISION_MODEL", "gpt-6.2-astra"),
        messages=[{"role":"user","content":[
            {"type":"text","text":prompt},
            {"type":"image_url","image_url":{"url":f"data:{mime};base64,{encoded}"}}
        ]}],
        max_tokens=350
    )
    raw = response.choices[0].message.content.strip()
    raw = raw.removeprefix("```json").removesuffix("```").strip()
    data = json.loads(raw)
    data["source"] = "AI visual estimate — verify before relying on it"
    return data

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/analyze", methods=["POST"])
def analyze():
    condition = request.form.get("condition", "None")
    meal_text = request.form.get("meal_text", "")
    image = request.files.get("meal_image")
    if image and image.filename:
        filename = secure_filename(image.filename)
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if ext not in ALLOWED:
            return jsonify({"error":"Upload a PNG, JPG, JPEG or WEBP image."}), 400
        saved = os.path.join(UPLOAD_FOLDER, filename)
        image.save(saved)
        try:
            result = ai_analyze(saved, condition)
            if result is None:
                result = rule_analysis(meal_text, condition)
                result["note"] = "AI key not configured; showing demo result. Select a sample meal or add a text description."
            return jsonify(result)
        except Exception as e:
            result = rule_analysis(meal_text, condition)
            result["note"] = "AI analysis unavailable; showing demo result. " + str(e)[:140]
            return jsonify(result)
    return jsonify(rule_analysis(meal_text or "rice dal", condition))

# ---------------------------------------------------------------------------
# Accounts: sign up / log in / log out
# SQLite database + hashed passwords + signed session cookie.
# The analyser stays open to guests; accounts are optional.
# ---------------------------------------------------------------------------
os.makedirs(app.instance_path, exist_ok=True)
DB_PATH = os.path.join(app.instance_path, "snapmeal.db")


def _load_secret_key():
    """Use SECRET_KEY from .env, else create one once and reuse it across restarts."""
    key = os.getenv("SECRET_KEY")
    if key:
        return key
    path = os.path.join(app.instance_path, "secret_key")
    if os.path.exists(path):
        with open(path) as f:
            return f.read().strip()
    key = secrets.token_hex(32)
    with open(path, "w") as f:
        f.write(key)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return key


app.secret_key = _load_secret_key()
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(days=14),
)


def init_db():
    db = sqlite3.connect(DB_PATH)
    try:
        db.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        db.commit()
    finally:
        db.close()


init_db()


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@app.before_request
def load_user():
    g.user = None
    if request.endpoint == "static":
        return
    uid = session.get("user_id")
    if uid:
        g.user = get_db().execute("SELECT id, name, email FROM users WHERE id = ?", (uid,)).fetchone()
        if g.user is None:
            session.pop("user_id", None)


def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(16)
    return session["_csrf"]


def csrf_ok():
    return hmac.compare_digest(request.form.get("csrf_token", ""), session.get("_csrf", ""))


@app.context_processor
def inject_auth():
    return {"current_user": g.get("user"), "csrf_token": csrf_token}


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DUMMY_HASH = generate_password_hash("not-a-real-password")
FAILED_LOGINS = {}  # (ip, email) -> timestamps; simple in-memory brute-force guard
MAX_FAILS, WINDOW = 5, 300  # 5 failed attempts per 5 minutes


def _recent_fails(key):
    now = time.time()
    FAILED_LOGINS[key] = [t for t in FAILED_LOGINS.get(key, []) if now - t < WINDOW]
    return FAILED_LOGINS[key]


def _log_in(user_id):
    session.clear()
    session["user_id"] = user_id
    session.permanent = True


@app.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("index"))
    errors, form = {}, {"name": "", "email": ""}
    if request.method == "POST":
        if not csrf_ok():
            abort(400)
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        form = {"name": name, "email": email}
        if not 1 <= len(name) <= 60:
            errors["name"] = "Enter your name (up to 60 characters)."
        if len(email) > 254 or not EMAIL_RE.match(email):
            errors["email"] = "Enter a valid email address."
        if len(password) < 8:
            errors["password"] = "Use at least 8 characters."
        elif len(password) > 128:
            errors["password"] = "Use 128 characters or fewer."
        elif password != confirm:
            errors["confirm"] = "Passwords do not match."
        if not errors:
            db = get_db()
            try:
                cur = db.execute(
                    "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                    (name, email, generate_password_hash(password)))
                db.commit()
            except sqlite3.IntegrityError:
                errors["email"] = "An account with this email already exists. Try logging in."
            else:
                _log_in(cur.lastrowid)
                return redirect(url_for("index"))
    return render_template("register.html", errors=errors, form=form), (400 if errors else 200)


@app.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("index"))
    error, email = None, ""
    if request.method == "POST":
        if not csrf_ok():
            abort(400)
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        key = (request.remote_addr, email)
        if len(_recent_fails(key)) >= MAX_FAILS:
            return render_template("login.html", error="Too many failed attempts. Please wait a few minutes and try again.", email=email), 429
        row = get_db().execute("SELECT id, password_hash FROM users WHERE email = ?", (email,)).fetchone()
        valid = check_password_hash(row["password_hash"] if row else DUMMY_HASH, password)
        if row and valid:
            FAILED_LOGINS.pop(key, None)
            _log_in(row["id"])
            return redirect(url_for("index"))
        FAILED_LOGINS[key].append(time.time())
        error = "Incorrect email or password."
    return render_template("login.html", error=error, email=email), (401 if error else 200)


@app.route("/logout", methods=["POST"])
def logout():
    if not csrf_ok():
        abort(400)
    session.clear()
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)
