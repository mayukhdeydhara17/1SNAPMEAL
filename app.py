import os, json, base64
from flask import Flask, render_template, request, jsonify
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

if __name__ == "__main__":
    app.run(debug=True)
