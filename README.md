# SnapMeal Hackathon MVP

A small Flask + HTML/CSS/JS demo for meal photo upload, nutrition estimates, health-context notes and smart swaps.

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

## 4-person split
- Frontend: `templates/index.html`, `static/style.css`, `static/app.js`
- Backend: `app.py` routes and upload handling
- Nutrition logic: `DEMO_MEALS` and `rule_analysis()` in `app.py`
- Integration/demo: run tests, add sample images, rehearse and prepare deployment

## Important
This is a hackathon prototype. Food recognition and nutrition values from a photo are uncertain; portion size, ingredients and cooking method are difficult to infer. Do not present this as diagnosis, treatment, or doctor-verified advice. Use qualified clinical review for real health decisions.

## Accounts (login / sign up)
- Pages: `/register`, `/login`; log out from the strip at the top of the home page.
- Users are stored in `instance/snapmeal.db` (SQLite, created automatically). Passwords are hashed, never stored in plain text.
- Sessions are signed with `SECRET_KEY` from `.env`; if unset, a key is generated once in `instance/secret_key`. Set your own `SECRET_KEY` in production.
- The meal analyser is still open to guests. To require login, add `if not g.user: return redirect(url_for("login"))` at the top of `index()` and `analyze()`.
- Before deploying: serve over HTTPS and set `SESSION_COOKIE_SECURE=True`.
