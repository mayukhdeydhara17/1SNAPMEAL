import os, json, base64, re, uuid, urllib.request
import cv2
import numpy as np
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

# ---------------------------------------------------------------------------
# OpenCV vision helpers
# ---------------------------------------------------------------------------
# Demo-only sample barcode (matches static/samples/demo_barcode_ean13.png).
DEMO_PRODUCTS = {
    "1234567890128": {"name": "Demo Masala Chips", "brand": "SnapMeal Sample",
                      "kcal": 536, "protein": 6.5, "carbs": 52.0, "fat": 33.0,
                      "sugars": 3.2, "salt": 1.8},
}


def save_upload(file_storage):
    name = secure_filename(file_storage.filename)
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext not in ALLOWED:
        raise ValueError("Upload a PNG, JPG, JPEG or WEBP image.")
    path = os.path.join(UPLOAD_FOLDER, f"{uuid.uuid4().hex[:10]}_{name}")
    file_storage.save(path)
    return path


def dominant_colors(img_bgr, k=4):
    """Top-k colours by share, via k-means on a tiny copy of the image."""
    px = cv2.resize(img_bgr, (48, 48), interpolation=cv2.INTER_AREA).reshape(-1, 3).astype(np.float32)
    k = min(k, len(px))
    cv2.setRNGSeed(42)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, labels, centers = cv2.kmeans(px, k, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    counts = np.bincount(labels.flatten(), minlength=k)
    out = []
    for i in np.argsort(-counts):
        b, g, r = centers[i].astype(int)
        out.append({"hex": f"#{r:02x}{g:02x}{b:02x}", "share": round(float(counts[i]) / counts.sum() * 100)})
    return out


def analyze_food_image(path):
    """Classic image processing on the meal photo.

    This finds a *likely food region* (colourful area), the dominant colours and a
    photo-quality hint. It does NOT recognise what the food is.
    """
    img = cv2.imread(path)
    if img is None:
        return None
    h, w = img.shape[:2]
    scale = 480 / max(h, w)
    small = cv2.resize(img, (int(w * scale), int(h * scale))) if scale < 1 else img.copy()
    sh, sw = small.shape[:2]

    hsv = cv2.cvtColor(cv2.GaussianBlur(small, (7, 7), 0), cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, (0, 50, 40), (180, 255, 255))      # saturated, not-too-dark pixels
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    bbox, method = None, "center-guess"
    if contours:
        biggest = max(contours, key=cv2.contourArea)
        if cv2.contourArea(biggest) > 0.04 * sw * sh:
            x, y, bw, bh = cv2.boundingRect(biggest)
            bbox, method = {"x": x / sw, "y": y / sh, "w": bw / sw, "h": bh / sh}, "color-segmentation"
    if bbox is None:
        bbox = {"x": 0.15, "y": 0.15, "w": 0.70, "h": 0.70}

    x0, y0 = int(bbox["x"] * sw), int(bbox["y"] * sh)
    x1, y1 = int((bbox["x"] + bbox["w"]) * sw), int((bbox["y"] + bbox["h"]) * sh)
    crop = small[y0:y1, x0:x1] if x1 > x0 and y1 > y0 else small

    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    brightness, sharpness = float(gray.mean()), float(cv2.Laplacian(gray, cv2.CV_64F).var())
    quality = "dark" if brightness < 60 else "blurry" if sharpness < 40 else "good"

    return {"width": w, "height": h, "bbox": bbox, "method": method,
            "palette": dominant_colors(crop), "quality": quality}


def _decode_barcodes(det, img):
    res = det.detectAndDecodeWithType(img)
    if len(res) == 4:
        ok, infos, types, pts = res
    else:                                   # older OpenCV builds
        ok, infos, pts = res
        types = [""] * len(infos or [])
    return ok, infos or [], types or [], pts


def detect_barcode(path):
    """Find and decode a 1D barcode (EAN/UPC etc.) with OpenCV's BarcodeDetector."""
    img = cv2.imread(path)
    if img is None:
        return None
    det = cv2.barcode.BarcodeDetector()
    h, w = img.shape[:2]
    # (image, undo-function mapping normalised points back to the original orientation)
    variants = [(img, lambda p: p)]
    if max(h, w) < 1000:
        variants.append((cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC), lambda p: p))
    variants.append((cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE), lambda p: (p[1], 1 - p[0])))
    # tightly cropped barcode photos: the detector needs some surrounding margin
    pad = max(h, w)
    padded = cv2.copyMakeBorder(img, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=(200, 200, 200))
    ph, pw = padded.shape[:2]
    variants.append((padded, lambda p, pw=pw, ph=ph, pad=pad, w=w, h=h:
                     ((p[0] * pw - pad) / w, (p[1] * ph - pad) / h)))

    detected_only = None
    for im, undo in variants:
        ok, infos, types, pts = _decode_barcodes(det, im)
        if pts is None or len(pts) == 0:
            continue
        ih, iw = im.shape[:2]
        for i, quad in enumerate(pts):
            poly = [list(undo((float(x) / iw, float(y) / ih))) for x, y in quad]
            code = infos[i] if i < len(infos) else ""
            if code:
                return {"code": code, "type": (types[i] if i < len(types) else "") or "barcode",
                        "polygon": poly, "decoded": True}
            detected_only = detected_only or {"code": None, "type": None, "polygon": poly, "decoded": False}
    return detected_only


def product_tag(p):
    """Rough per-100 g flags (approximate front-of-pack 'high' thresholds)."""
    highs = []
    if (p.get("fat") or 0) > 17.5: highs.append("fat")
    if (p.get("sugars") or 0) > 22.5: highs.append("sugars")
    if (p.get("salt") or 0) > 1.5: highs.append("salt")
    if highs:
        return "CHECK PORTION", "Per 100 g this is high in " + ", ".join(highs) + ". Keep the portion in mind."
    return "BALANCED START", "No nutrient is in the 'high' range per 100 g (approximate check). Portion size still matters."


def lookup_product(code):
    """Demo table first, then Open Food Facts (needs internet). Returns (product|None, status)."""
    if code in DEMO_PRODUCTS:
        return {**DEMO_PRODUCTS[code], "source": "Demo sample product"}, "demo"
    url = (f"https://world.openfoodfacts.org/api/v2/product/{code}.json"
           "?fields=product_name,brands,nutriments")
    req = urllib.request.Request(url, headers={"User-Agent": "SnapMealHackathon/0.1 (student project)"})
    try:
        with urllib.request.urlopen(req, timeout=6) as r:
            data = json.load(r)
    except Exception:
        return None, "unavailable"
    if data.get("status") != 1:
        return None, "not_found"
    p, n = data.get("product", {}), data.get("product", {}).get("nutriments", {})

    def g(key):
        v = n.get(key)
        return round(float(v), 1) if isinstance(v, (int, float)) else None

    return {"name": p.get("product_name") or "Unnamed product", "brand": (p.get("brands") or "").split(",")[0],
            "kcal": g("energy-kcal_100g"), "protein": g("proteins_100g"), "carbs": g("carbohydrates_100g"),
            "fat": g("fat_100g"), "sugars": g("sugars_100g"), "salt": g("salt_100g"),
            "source": "Open Food Facts (community data — verify on the pack)"}, "openfoodfacts"


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/analyze", methods=["POST"])
def analyze():
    condition = request.form.get("condition", "None")
    meal_text = request.form.get("meal_text", "")
    barcode_text = re.sub(r"\D", "", request.form.get("barcode_text", ""))
    food_file, code_file = request.files.get("meal_image"), request.files.get("barcode_image")
    try:
        food_path = save_upload(food_file) if food_file and food_file.filename else None
        code_path = save_upload(code_file) if code_file and code_file.filename else None
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    out = {"report": None, "vision": None, "barcode": None}

    # --- meal report (same behaviour as before) ---
    if food_path:
        try:
            report = ai_analyze(food_path, condition)
            if report is None:
                report = rule_analysis(meal_text, condition)
                report["note"] = "AI key not configured; showing demo result. Select a sample meal or add a text description."
        except Exception as e:
            report = rule_analysis(meal_text, condition)
            report["note"] = "AI analysis unavailable; showing demo result. " + str(e)[:140]
        out["report"] = report
        try:
            out["vision"] = analyze_food_image(food_path)
        except Exception:
            out["vision"] = None
    elif meal_text or not (code_path or barcode_text):
        out["report"] = rule_analysis(meal_text or "rice dal", condition)

    # --- barcode ---
    barcode = None
    if code_path:
        barcode = detect_barcode(code_path) or {"code": None, "type": None, "polygon": None, "decoded": False}
    elif re.fullmatch(r"\d{8,14}", barcode_text):
        barcode = {"code": barcode_text, "type": "typed", "polygon": None, "decoded": True}
    if barcode and barcode.get("code"):
        product, status = lookup_product(barcode["code"])
        barcode["lookup"] = status
        if product:
            product["tag"], product["reason"] = product_tag(product)
        barcode["product"] = product
    out["barcode"] = barcode
    return jsonify(out)


if __name__ == "__main__":
    app.run(debug=True)
