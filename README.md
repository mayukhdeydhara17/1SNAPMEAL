# SnapMeal Hackathon MVP

A small Flask + HTML/CSS/JS demo for meal photo upload, nutrition estimates, health-context notes and smart swaps, now with an OpenCV vision view (food photo + barcode scan) and rolling animations.

## Run locally
1. Install Python 3.10+.
2. Create and activate a virtual environment:
   - Windows: `py -m venv .venv` then `.venv\Scripts\activate`
3. Install: `pip install -r requirements.txt`
4. Copy `.env.example` to `.env`.
5. Add your own API key to `.env` if your team has access. Keep `.env` private and never commit it.
6. Run: `python app.py`
7. Open `http://127.0.0.1:5000`.

Without an API key, the sample meal selector works using clearly labelled demo estimates. With a valid vision-capable API key, uploaded photos are sent for an AI visual estimate.

## OpenCV vision view
- **Barcode:** upload a barcode photo (or type the number). `cv2.barcode.BarcodeDetector` finds and decodes EAN/UPC codes; the detected box is drawn over the photo and the digits roll in. Product details come from a tiny demo table first (try `static/samples/demo_barcode_ean13.png` = `1234567890128`), then Open Food Facts (needs internet; community data, so verify on the pack).
- **Food photo:** OpenCV estimates a likely food region (colour segmentation), dominant colours and a blurry/dark hint. This is image processing, *not* food recognition. The meal report itself still comes from the AI key or the demo data.
- **Animations:** scan line + corner brackets while analysing, odometer-style rolling numbers for calories/macros/barcode, colour chips that roll in. Respects `prefers-reduced-motion`.
- Barcode-only run: leave the food photo empty and either leave the meal dropdown untouched or choose "No meal (barcode only)".

## 4-person split
- Frontend: `templates/index.html`, `static/style.css`, `static/app.js`
- Backend: `app.py` routes and upload handling
- Nutrition logic: `DEMO_MEALS` and `rule_analysis()` in `app.py`
- Integration/demo: run tests, add sample images, rehearse and prepare deployment

## Important
This is a hackathon prototype. Food recognition and nutrition values from a photo are uncertain; portion size, ingredients and cooking method are difficult to infer. Do not present this as diagnosis, treatment, or doctor-verified advice. Use qualified clinical review for real health decisions.
