
import os
import re
import json
import base64
import time
import uuid
import sqlite3
import secrets
import hmac

from datetime import timedelta

from flask import (
    Flask, render_template, request, jsonify,
    redirect, url_for, session, g, abort
)

from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
from openai import OpenAI


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

load_dotenv()

app = Flask(__name__)

app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(days=14)
)

app.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(32)

IS_VERCEL = os.getenv("VERCEL") == "1"

if IS_VERCEL:
    STORAGE_DIR = "/tmp/snapmeal"
    UPLOAD_FOLDER = "/tmp/snapmeal_uploads"
else:
    STORAGE_DIR = app.instance_path
    UPLOAD_FOLDER = os.path.join(app.static_folder, "uploads")

os.makedirs(STORAGE_DIR, exist_ok=True)
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

DB_PATH = os.getenv(
    "DATABASE_PATH",
    os.path.join(STORAGE_DIR, "snapmeal.db")
)

ALLOWED = {"png", "jpg", "jpeg", "webp"}

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

client = OpenAI() if os.getenv("OPENAI_API_KEY") else None


# --------------------------------------------------
# DEMO MEALS
# --------------------------------------------------

DEMO_MEALS = {
    "rice dal": {
        "name": "Rice + Dal",
        "calories": 420,
        "protein": 13,
        "carbs": 76,
        "fat": 7,
        "tag": "BALANCED START",
        "swap": "Try a little more vegetables and keep the portion balanced.",
        "fact": "Rice and dal together provide a range of amino acids."
    },
    "roti paneer": {
        "name": "Roti + Paneer",
        "calories": 510,
        "protein": 22,
        "carbs": 54,
        "fat": 22,
        "tag": "CHECK PORTION",
        "swap": "Add a serving of vegetables and choose a less-oily preparation.",
        "fact": "Paneer is a fresh cheese made by curdling milk."
    },
    "salad": {
        "name": "Vegetable Salad",
        "calories": 180,
        "protein": 6,
        "carbs": 24,
        "fat": 8,
        "tag": "BALANCED START",
        "swap": "Add a protein source such as beans, paneer or egg if suitable.",
        "fact": "Some dietary fats help your body absorb fat-soluble vitamins."
    },
    "chips": {
        "name": "Packaged Chips",
        "calories": 280,
        "protein": 4,
        "carbs": 28,
        "fat": 18,
        "tag": "BETTER TO LIMIT",
        "swap": "Try roasted chana, fruit or unsalted makhana instead.",
        "fact": "Packaged snacks can contain considerable sodium."
    },
    "idli sambar": {
        "name": "Idli + Sambar",
        "calories": 300,
        "protein": 11,
        "carbs": 56,
        "fat": 4,
        "tag": "BALANCED START",
        "swap": "Add vegetables to the sambar.",
        "fact": "Idli batter is fermented before the cakes are steamed."
    },
    "masala dosa": {
        "name": "Masala Dosa",
        "calories": 380,
        "protein": 8,
        "carbs": 58,
        "fat": 13,
        "tag": "CHECK PORTION",
        "swap": "Add extra sambar for more vegetables and fibre.",
        "fact": "Dosa batter is made using fermented rice and urad dal."
    },
    "poha": {
        "name": "Vegetable Poha",
        "calories": 270,
        "protein": 6,
        "carbs": 46,
        "fat": 7,
        "tag": "BALANCED START",
        "swap": "Add peanuts or sprouts and more vegetables.",
        "fact": "Poha is made from flattened rice."
    },
    "chicken curry": {
        "name": "Chicken Curry + Rice",
        "calories": 560,
        "protein": 32,
        "carbs": 62,
        "fat": 19,
        "tag": "CHECK PORTION",
        "swap": "Add a side of vegetables or salad.",
        "fact": "Yoghurt marinades are traditionally used to tenderise chicken."
    },
    "fruit bowl": {
        "name": "Fresh Fruit Bowl",
        "calories": 150,
        "protein": 2,
        "carbs": 36,
        "fat": 1,
        "tag": "BALANCED START",
        "swap": "Add nuts or plain yoghurt if suitable.",
        "fact": "Whole fruit contains fibre that fruit juice may lack."
    },
    "oatmeal": {
        "name": "Oatmeal with Berries",
        "calories": 260,
        "protein": 9,
        "carbs": 44,
        "fat": 5,
        "tag": "BALANCED START",
        "swap": "Top with seeds for additional nutrients.",
        "fact": "Oats contain a soluble fibre called beta-glucan."
    }
}



# --------------------------------------------------
# CHEF GUAVA - THE SCOLDING (BUT CARING) FOOD COACH
# --------------------------------------------------
# Roasts the FOOD, never the person. Funny, short, always ends with
# concrete things to change.

MOODS = {
    "BALANCED START": {
        "mood": "proud", "emoji": "😇", "verdict": "CHEF APPROVES"
    },
    "CHECK PORTION": {
        "mood": "suspicious", "emoji": "🤨", "verdict": "HMMM... SIDE-EYE"
    },
    "BETTER TO LIMIT": {
        "mood": "furious", "emoji": "😤", "verdict": "WE NEED TO TALK"
    },
}

COACH = {
    "chips": {
        "scolds": [
            "CHIPS?! That bag is 90% air, 10% regret and 100% sodium. "
            "Your kidneys are updating their résumé.",
            "I heard that crunch from across the kitchen. Those chips have "
            "more salt than the Bay of Bengal. Put the bag down. Slowly.",
            "Snacking like it's a competitive sport? Your heart just sent "
            "a strongly worded email."
        ],
        "fixes": [
            "Swap the packet for roasted chana or unsalted makhana: same "
            "crunch, way less guilt.",
            "Pour a small bowl and put the bag away. Never eat from the packet.",
            "Pair it with fruit or curd so you're not just chasing salt.",
            "Drink a glass of water first. Half of 'hungry' is 'thirsty'."
        ]
    },
    "roti paneer": {
        "scolds": [
            "Paneer shining like a disco ball? I see the oil, and I am "
            "squinting at you.",
            "That paneer has been swimming in oil. Let it dry off and "
            "get a job."
        ],
        "fixes": [
            "Ask for less oil and butter, or go for grilled paneer tikka "
            "instead of rich gravy.",
            "Add a bowl of sabzi or salad. Half your plate should be veggies.",
            "Stick to 1-2 whole-wheat rotis, no butter on top."
        ]
    },
    "masala dosa": {
        "scolds": [
            "A dosa the size of a cricket bat? Respect. But that "
            "oil-slicked potato filling is plotting against you.",
            "Crispy, golden, glistening... the dosa is gorgeous and "
            "the oil is guilty."
        ],
        "fixes": [
            "Ask for a lighter-oil dosa, or a non-stick one.",
            "Double the sambar, halve the potato filling.",
            "Keep the coconut chutney to a small scoop. It's sneaky "
            "with calories."
        ]
    },
    "chicken curry": {
        "scolds": [
            "Chicken curry under a mountain of rice? That rice-to-veg ratio "
            "is a crime scene.",
            "I admire the protein. I do NOT admire the vegetable "
            "ghosting on this plate."
        ],
        "fixes": [
            "Shrink the rice to about one fist-sized portion.",
            "Add a big salad or sauteed veggies on the side.",
            "Skim off the shimmering oil layer floating on the curry."
        ]
    },
    "rice dal": {
        "scolds": [
            "Rice and dal, a classic! But where are the vegetables? "
            "Did they ghost you?",
            "Comfort food, I get it. But a plate this beige needs "
            "a little colour in its life."
        ],
        "fixes": [
            "Add a sabzi or a cucumber-tomato salad.",
            "Go half rice, extra dal.",
            "Try brown rice or mix in millets now and then."
        ]
    },
    "salad": {
        "scolds": [
            "Look at you eating leaves like a responsible adult! "
            "Chef Guava is proud. Slightly suspicious, but proud.",
            "A salad! Did someone hack your account? Keep going."
        ],
        "fixes": [
            "Add protein like chickpeas, paneer or a boiled egg so you "
            "aren't starving in an hour.",
            "Dressing should be a drizzle, not a swimming pool.",
            "Toss in some nuts or seeds for healthy fats."
        ]
    },
    "idli sambar": {
        "scolds": [
            "Steamed, fermented, not fried. Who are you and what did you "
            "do with the person who ate chips yesterday?",
            "Idli and sambar? Soft, light, smart. I'm tearing up. "
            "Quietly. In the pantry."
        ],
        "fixes": [
            "Load the sambar with extra vegetables.",
            "2-3 idlis plus more sambar beats 6 idlis with chutney.",
            "Go easy on the ghee or oily podi on top."
        ]
    },
    "poha": {
        "scolds": [
            "Poha! Light, tasty and not drowned in oil. I'm weeping "
            "with pride.",
            "Flattened rice, flattened excuses. Well done."
        ],
        "fixes": [
            "Add peanuts or sprouts for protein.",
            "Mix in more veggies: peas, carrots, beans.",
            "Finish with a squeeze of lemon."
        ]
    },
    "fruit bowl": {
        "scolds": [
            "Fruit! Nature's candy, no wrapper required. "
            "Gold star for you.",
            "A fruit bowl? Fine, fine, you win today."
        ],
        "fixes": [
            "Add a few nuts or plain curd so it keeps you full longer.",
            "Pick whole fruit over juice. The fibre is the point.",
            "Mix colours: the more colours, the more nutrients."
        ]
    },
    "oatmeal": {
        "scolds": [
            "Oats and berries? You're making the rest of us look bad.",
            "Beta-glucan and berries. Is there a halo above "
            "your breakfast?"
        ],
        "fixes": [
            "Go easy on sugar or honey. Let the berries do the sweet work.",
            "Add a spoon of seeds or nuts for healthy fats.",
            "Cook with water or plain milk instead of sweetened mixes."
        ]
    }
}

GENERIC_SCOLDS = {
    "BALANCED START": [
        "Well well well, a sensible plate! Chef Guava is "
        "impressed. Don't let it go to your head.",
        "Balanced and colourful? Who raised you so well?"
    ],
    "CHECK PORTION": [
        "Hmm. I'm not angry, just... squinting. That plate is "
        "doing a little too much.",
        "This meal has main-character energy, but the portion is "
        "stealing the whole show."
    ],
    "BETTER TO LIMIT": [
        "EXCUSE ME?! That's not a meal, that's a snack with a "
        "PR team. Your arteries just filed a complaint.",
        "I'm not mad, I'm disappointed. Okay, I'm a bit mad. "
        "Mostly at the oil."
    ]
}

CONDITION_FIX = {
    "Diabetes":
        "Keep the carbs to a modest portion and pair them with fibre "
        "and protein. Your clinician can tailor this.",
    "High blood pressure":
        "Go easy on salt, pickles, papad and packaged sauces. "
        "Your clinician can tailor this.",
    "High cholesterol":
        "Pick baked, steamed or grilled over fried, and add more "
        "fibre. Your clinician can tailor this."
}


def _num(value):
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return 0


def macro_fixes(data):
    """Generic, macro-driven fixes for meals we have no hand-written list for."""
    fixes = []
    fat, carbs = _num(data.get("fat")), _num(data.get("carbs"))
    protein, kcal = _num(data.get("protein")), _num(data.get("calories"))

    if fat >= 18:
        fixes.append("Cut the oil or butter, or choose a grilled, baked "
                     "or steamed version.")
    if carbs >= 70:
        fixes.append("Shrink the starchy part (rice, bread, noodles) to "
                     "about a fist-sized portion.")
    if protein < 10:
        fixes.append("Add a protein: dal, beans, egg, curd, paneer "
                     "or sprouts.")
    if kcal >= 550:
        fixes.append("Split it into two portions or share it. "
                     "Big plates add up quickly.")

    fixes.append("Add a serving of vegetables or salad on the side.")
    return fixes


def build_coach(data, condition, mkey=None):
    tag = data.get("tag", "CHECK PORTION")
    mood = dict(MOODS.get(tag, MOODS["CHECK PORTION"]))

    entry = COACH.get(mkey) if mkey else None

    scolds = list(
        entry["scolds"] if entry
        else GENERIC_SCOLDS.get(tag, GENERIC_SCOLDS["CHECK PORTION"])
    )

    fixes = list(entry["fixes"] if entry else macro_fixes(data))

    swap = data.get("swap")
    if swap and not entry:
        fixes.insert(0, swap)

    # Keep the health-context tip even when the list is full.
    if condition in CONDITION_FIX:
        fixes = fixes[:3] + [CONDITION_FIX[condition]]
    else:
        fixes = fixes[:4]

    mood["scolds"] = scolds
    mood["fixes"] = fixes
    return mood


def ai_coach(data, condition):
    """Optional: let the model write a fresh roast. Falls back silently."""
    if not client:
        return None

    prompt = (
        "You are Chef Guava, a funny, sassy but caring Indian food coach. "
        f"Meal: {data.get('meal')}. Approx calories {data.get('calories')}, "
        f"protein {data.get('protein')}g, carbs {data.get('carbs')}g, "
        f"fat {data.get('fat')}g. Verdict tag: {data.get('tag')}. "
        f"Health context: {condition}. "
        "Roast the FOOD (never the person, never their body or weight) in "
        "1-2 short, witty sentences. If the meal is healthy, praise it "
        "jokingly. Then give 3 short, concrete things to change. "
        "Do not diagnose or prescribe. Return ONLY JSON: "
        '{"scolds": ["roast one", "roast two", "roast three"], '
        '"fixes": ["change one", "change two", "change three"]}'
    )

    response = client.chat.completions.create(
        model=os.getenv("OPENAI_COACH_MODEL", "gpt-4o-mini"),
        messages=[{"role": "user", "content": prompt}],
        max_tokens=350
    )

    raw = (response.choices[0].message.content or "").strip()
    raw = raw.removeprefix("```json").removesuffix("```").strip()

    out = json.loads(raw)

    scolds = [s for s in out.get("scolds", []) if isinstance(s, str)][:3]
    fixes = [s for s in out.get("fixes", []) if isinstance(s, str)][:4]

    if not scolds or not fixes:
        return None

    return {"scolds": scolds, "fixes": fixes}


# --------------------------------------------------
# MEAL HELPERS
# --------------------------------------------------

def meal_image(key):
    slug = key.replace(" ", "-")

    for ext in ("jpg", "jpeg", "png", "webp", "svg"):
        path = os.path.join(
            app.static_folder,
            "meals",
            f"{slug}.{ext}"
        )

        if os.path.exists(path):
            return f"/static/meals/{slug}.{ext}"

    return None


def rule_analysis(meal, condition):
    key = (meal or "").lower()

    mkey = key if key in DEMO_MEALS else next(
        (k for k in DEMO_MEALS if k in key),
        "rice dal"
    )

    item = DEMO_MEALS[mkey]

    context_messages = {
        "High blood pressure":
            "Consider sodium levels in packaged and salty foods.",
        "Diabetes":
            "Consider carbohydrate portions and include fibre-rich foods.",
        "High cholesterol":
            "Consider fibre-rich foods and overall dietary variety.",
        "None":
            "Aim for variety and a balanced plate."
    }

    reason = context_messages.get(
        condition,
        "Follow the food guidance provided by your qualified clinician."
    )

    result = {
        "meal": item["name"],
        "calories": item["calories"],
        "protein": item["protein"],
        "carbs": item["carbs"],
        "fat": item["fat"],
        "tag": item["tag"],
        "fact": item["fact"],
        "image": meal_image(mkey),
        "reason": reason,
        "swap": item["swap"],
        "source": "Hackathon demo estimates",
        "note": "Nutrition values are illustrative estimates."
    }

    result["coach"] = build_coach(result, condition, mkey)

    return result


# --------------------------------------------------
# AI IMAGE ANALYSIS
# --------------------------------------------------

def ai_analyze(image_path, condition):
    if not client:
        return None

    with open(image_path, "rb") as file:
        encoded = base64.b64encode(file.read()).decode("utf-8")

    ext = image_path.rsplit(".", 1)[-1].lower()

    mime = (
        "image/jpeg"
        if ext in ("jpg", "jpeg")
        else f"image/{ext}"
    )

    prompt = (
        "Identify the visible foods in this meal photo. "
        "Return ONLY valid JSON with these keys: "
        "meal, calories, protein, carbs, fat, tag, reason, swap, fact. "
        "Calories, protein, carbs and fat must be integer estimates. "
        "Tag must be one of BALANCED START, CHECK PORTION, BETTER TO LIMIT. "
        "Use cautious language and state uncertainty if the food or "
        "portion is unclear. Do not diagnose or prescribe. "
        "Selected context: " + condition
    )

    response = client.chat.completions.create(
        model=os.getenv("OPENAI_VISION_MODEL", "gpt-4o-mini"),
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": prompt
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime};base64,{encoded}"
                        }
                    }
                ]
            }
        ],
        max_tokens=500
    )

    raw = response.choices[0].message.content or ""

    raw = raw.strip()
    raw = raw.removeprefix("```json").removesuffix("```").strip()

    data = json.loads(raw)

    data.setdefault("tag", "CHECK PORTION")
    data.setdefault("fact", "")
    data.setdefault("swap", "Consider adding vegetables to your meal.")
    data.setdefault("reason", "This is an approximate visual estimate.")

    data["source"] = "AI visual estimate"
    data["note"] = "AI estimates may be inaccurate. Verify independently."
    data["image"] = None

    coach = build_coach(data, condition)

    try:
        fresh = ai_coach(data, condition)
        if fresh:
            coach["scolds"] = fresh["scolds"]
            coach["fixes"] = fresh["fixes"]
    except Exception:
        pass

    data["coach"] = coach

    return data


# --------------------------------------------------
# DATABASE
# --------------------------------------------------

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row

    return g.db


def init_db():
    con = sqlite3.connect(DB_PATH)

    con.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)

    con.commit()
    con.close()


init_db()


@app.teardown_appcontext
def close_db(exception=None):
    database = g.pop("db", None)

    if database is not None:
        database.close()


# --------------------------------------------------
# AUTHENTICATION AND CSRF
# --------------------------------------------------

@app.before_request
def load_user():
    g.user = None

    if request.endpoint == "static":
        return

    user_id = session.get("user_id")

    if user_id:
        g.user = get_db().execute(
            "SELECT id, name, email FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()

        if g.user is None:
            session.pop("user_id", None)


def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(16)

    return session["_csrf"]


def csrf_ok():
    submitted = request.form.get("csrf_token", "")
    stored = session.get("_csrf", "")

    return bool(stored) and hmac.compare_digest(submitted, stored)


@app.context_processor
def inject_auth():
    return {
        "current_user": g.get("user"),
        "csrf_token": csrf_token
    }


def log_in(user_id):
    session.clear()
    session["user_id"] = user_id
    session.permanent = True


FAILED_LOGINS = {}

MAX_FAILS = 5
WINDOW = 300

DUMMY_HASH = generate_password_hash("not-a-real-password")


def recent_fails(key):
    now = time.time()

    FAILED_LOGINS[key] = [
        timestamp
        for timestamp in FAILED_LOGINS.get(key, [])
        if now - timestamp < WINDOW
    ]

    return FAILED_LOGINS[key]


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

@app.route("/")
def index():
    meals = [
        {
            "key": key,
            "name": value["name"],
            "image": meal_image(key)
        }
        for key, value in DEMO_MEALS.items()
    ]

    return render_template(
        "index.html",
        user=g.user,
        meals=meals
    )


# --------------------------------------------------
# SIGN UP / REGISTER
# --------------------------------------------------

@app.route("/signup", methods=["GET", "POST"])
@app.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("index"))

    errors = {}
    form = {
        "name": "",
        "email": ""
    }

    if request.method == "POST":

        if not csrf_ok():
            abort(400)

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")

        form = {
            "name": name,
            "email": email
        }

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
            database = get_db()

            try:
                cursor = database.execute(
                    """
                    INSERT INTO users (name, email, password_hash)
                    VALUES (?, ?, ?)
                    """,
                    (
                        name,
                        email,
                        generate_password_hash(password)
                    )
                )

                database.commit()

            except sqlite3.IntegrityError:
                errors["email"] = (
                    "An account with this email already exists. "
                    "Try logging in."
                )

            else:
                log_in(cursor.lastrowid)
                return redirect(url_for("index"))

    return render_template(
        "signup.html",
        errors=errors,
        form=form
    ), (400 if errors else 200)


# --------------------------------------------------
# LOG IN
# --------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("index"))

    error = None
    email = ""

    if request.method == "POST":

        if not csrf_ok():
            abort(400)

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        key = (request.remote_addr, email)

        if len(recent_fails(key)) >= MAX_FAILS:
            return render_template(
                "login.html",
                error="Too many failed attempts. Please wait a few minutes.",
                email=email
            ), 429

        row = get_db().execute(
            "SELECT id, password_hash FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        valid = check_password_hash(
            row["password_hash"] if row else DUMMY_HASH,
            password
        )

        if row and valid:
            FAILED_LOGINS.pop(key, None)

            log_in(row["id"])

            return redirect(url_for("index"))

        FAILED_LOGINS.setdefault(key, []).append(time.time())

        error = "Incorrect email or password."

    return render_template(
        "login.html",
        error=error,
        email=email
    ), (401 if error else 200)


# --------------------------------------------------
# LOG OUT
# --------------------------------------------------

@app.route("/logout", methods=["POST"])
def logout():
    if not csrf_ok():
        abort(400)

    session.clear()

    return redirect(url_for("index"))


# --------------------------------------------------
# MEAL ANALYSIS API
# --------------------------------------------------

@app.route("/api/analyze", methods=["POST"])
def analyze():

    condition = request.form.get("condition", "None")
    meal_text = request.form.get("meal_text", "rice dal")

    image = request.files.get("meal_image")

    if image and image.filename:

        filename = secure_filename(image.filename)

        ext = (
            filename.rsplit(".", 1)[-1].lower()
            if "." in filename
            else ""
        )

        if ext not in ALLOWED:
            return jsonify({
                "error": "Upload a PNG, JPG, JPEG or WEBP image."
            }), 400

        unique_name = f"{uuid.uuid4().hex}.{ext}"

        saved_path = os.path.join(
            UPLOAD_FOLDER,
            unique_name
        )

        image.save(saved_path)

        try:
            result = ai_analyze(saved_path, condition)

            if result is None:
                result = rule_analysis(meal_text, condition)
                result["note"] = (
                    "AI key not configured. Showing demo result instead."
                )

            return jsonify(result)

        except Exception:
            result = rule_analysis(meal_text, condition)

            result["note"] = (
                "AI analysis was unavailable. Showing a demo result instead."
            )

            return jsonify(result)

    return jsonify(
        rule_analysis(meal_text, condition)
    )


# --------------------------------------------------
# ERROR HANDLERS
# --------------------------------------------------

@app.errorhandler(413)
def too_large(error):
    return jsonify({
        "error": "Image is too large. Maximum upload size is 8 MB."
    }), 413


# --------------------------------------------------
# LOCAL DEVELOPMENT
# --------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True)
