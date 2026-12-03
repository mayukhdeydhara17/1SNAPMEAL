# 🍽️ SnapMeal — A Step Towards a Healthier You

**Your Personalized AI Dietitian & Food Mentor, Connected to Your Doctor**

`Hackathon Project` `Team: Young Dumb & Broke` `Python` `Flask` `OpenAI Vision` `SQLite` `IFCT`

> **"SnapMeal scans and guides. The doctor prescribes and reviews. You eat better and recover."**

[What's Built](#-whats-built-in-this-repo) • [Executive Summary](#-executive-summary) • [Features](#-key-innovations--system-features) • [Business Model](#-business-model--market-opportunity) • [Architecture](#️-technical-architecture--how-it-works) • [Demo](#-demo-walkthrough--judge-qa)

---

## ✅ What's Built in This Repo

**Working prototype features**

- User registration and login with secure password hashing
- Meal image upload and preview
- AI-assisted meal analysis using the OpenAI vision API
- Sample meals for demonstration
- Basic nutrition insights
- **Chef Guava:** a funny food coach that scolds unhealthy meals and says what to change
- **Daily health scan:** log oxygen, pulse, blood pressure, temperature, sugar, weight, water, sleep, steps and mood, with a streak
- Responsive web interface

**Current technology stack**

`Python` · `Flask` · `HTML` · `CSS` · `JavaScript` · `SQLite` · `OpenAI API`

> The sections below describe the full SnapMeal vision. Clinic Mode, the Health Credit Score and the IFCT-backed rule engine are the planned roadmap, beyond the current prototype.

---

## 📌 Executive Summary

India carries a heavy load of diet-linked disease. The ICMR-INDIAB study (published 2023) estimated about **101 million** people with diabetes, **315 million** with hypertension and **213 million** with high cholesterol.

Yet everyday food decisions are still made blindly:

- **Calorie Blind Spot:** People don't know how many calories or nutrients are on their plate. Manual tracking is slow and confusing, so many give up within days.
- **One Style Fits None:** A person with diabetes, high BP or high cholesterol needs different food from someone losing weight. Generic advice fails, and people run between clinics for guidance.
- **Lost Consistency:** Looking up ingredients and counting calories for every meal takes too long under work pressure.

**SnapMeal** turns one photo of a meal into dish detection, portion estimates, nutrient ranges, a condition-aware health tag and a smarter food swap. It links these to the doctor's prescribed diet plan and rewards real recovery through a **Health Credit Score**.

---

## 🎯 Core Philosophy & Ethical Guardrails

> ⚠️ **SnapMeal supports the doctor. It does not replace one.**

- **AI identifies, the database calculates:** The vision model recognizes food and estimates portions. Nutrient values come from a food composition database, not from a language model's guess.
- **Rules decide the tags:** Health tags follow defined rules and clinician-set limits.
- **Ranges, not false precision:** A photo cannot reveal exact oil, sugar or weight, so estimates are shown as ranges where possible.
- **No self-diagnosis:** Biomarkers are meant to come from clinical reports, and treatment decisions stay with the doctor.
- **Consent first:** Health records are to be shared with a doctor only with the user's permission, designed with India's DPDP Act, 2023 in mind.

---

## 🚀 Key Innovations & System Features

### 1. 📸 Snap-to-Insight Meal Scan

| Step | What happens |
|---|---|
| **1. Click Photo** | User uploads a snap of the meal plate. |
| **2. AI Model Scan** | Recognizes dishes and estimates portion sizes. |
| **3. Nutrient Match** | Calculates calories, protein, carbs, fat and key nutrients within a range. |
| **4. Condition Check** | Filters against the user's condition or dietitian prescription. |
| **5. Health Score** | Awards credit points for healthy choices and verified recovery. |

Each result carries a tag (**Good**, **Average** or **Better Avoided**), the reason, and a suggested swap, in a regional language if chosen.

### 2. 🔄 Smart Diet Engine

| Condition | Instead of | Try |
|---|---|---|
| High Blood Sugar | White rice & sweets | Brown rice + salad |
| High Blood Pressure | Salty pickles & chips | Cucumber & roasted chana |
| High Cholesterol | Fried samosa & butter | Baked oats cutlet + nuts |

**Therapeutic rules**

- ✅ **Encourage:** Iron-rich greens (anaemia), oats and nuts (heart), fibre (sugar control).
- ❌ **Restrict:** Heavy oil (fatty liver), high salt and protein load (kidney issues), purines (gout).

### 3. 🏥 Clinic Mode

- **Prescription Sync:** Upload or enter the prescribed diet plan after a check-up.
- **Macro Guardrails:** Enforces calorie caps, sodium limits and restricted ingredients set by the nutritionist.
- **Follow-up Analytics:** Weekly compliance reports and biomarker progress for doctor visits.
- **Check-up Reminder:** A mandatory reminder at month end, or as prescribed by the clinic.
- **Doctor Connection:** The doctor can track progress, prepare reports and advise further tests.

### 4. 🏆 Health Credit Score & Recovery Leaderboard

- **Base Score:** From meal choices and streak consistency.
- **Biomarker Bonus:** Large boosts for verified drops in HbA1c, blood pressure or uric acid where these were high.
- **Dietitian Multiplier:** **1.5×** for following the prescribed diet 100%.
- **Improvement Ranking:** Ranks recovery progress, not the biggest calorie deficit.
- **Anonymous Cohorts:** Condition-specific groups such as a "Diabetes Reversal League".
- **Proposed Perks:** Lab test discounts and insurance benefits through future partners.

### 5. 🩺 Clinical Domains Covered

| Domain | What SnapMeal watches |
|---|---|
| Calorie Balance & BMI | Total calories against weight goals for the age group |
| Blood Sugar | Refined carbs and sugar spikes |
| Blood Pressure | Salt-heavy and packaged foods |
| Lipid Profile | Trans fats, fried food, ghee |
| Liver Health | Heavy oil, sugar, alcohol |
| Kidney Health | Sodium and protein load; creatinine and urine albumin from reports |
| Uric Acid | Purine-rich foods, alcohol, high-fructose drinks |
| Haemoglobin | Iron-rich greens and pulses |
| Vitamin & Mineral Levels | Vitamin D, B12, calcium |
| Food Allergies | Foods matching the user's known allergens |
| Gut Health | Foods linked to bloating or discomfort |

---

## 💼 Business Model & Market Opportunity

### 1. Market Focus

| Layer | Audience |
|---|---|
| **Broad market** | Indians managing, or at risk of, diet-linked conditions |
| **Serviceable market** | Smartphone users who follow up with a doctor or dietitian |
| **First target** | Diabetes and hypertension patients at partner clinics in Kolkata |

### 2. Proposed Revenue Model

*Pricing below is a starting hypothesis, still to be validated with users and clinics.*

| Channel | Audience | Proposed Pricing | Value |
|---|---|---|---|
| **B2C Freemium** | Individuals | Free basic scans; ₹99–₹199/month premium | Condition filters, history, regional languages |
| **Clinic SaaS** | Doctors & dietitians | ₹999/month per clinic | Prescription sync and compliance dashboard |
| **Lab Partnerships** | Diagnostic labs | Referral commission | Discounted follow-up tests |
| **Insurance & Corporate Wellness** | Insurers, employers | Per-member contract | Consent-based engagement programmes |

### 3. Competitive Comparison

| Feature | SnapMeal (design) | General AI Chatbots |
|---|---|---|
| Nutrition source | IFCT-based database | Broad training data; estimates may be inaccurate |
| Personalization | Condition and prescription rules | Depends on what the user types each time or has saved |
| Transparency | Values and rules traceable | Sources not always clear |
| Clinical review | Doctor-reviewed rules and plans | No review by the user's doctor by default |
| Follow-up | Doctor connection, reminders, health record | Not a clinical follow-up service |
| Motivation | Health Credit Score tied to recovery | No recovery-based rewards |

---

## 🏗️ Technical Architecture & How It Works

```mermaid
flowchart TD
    subgraph Client["1. Client Layer (Flutter / React Native)"]
        Cam["Meal Camera & Upload"]
        Result["Health Tag, Reason & Swaps"]
        Score["Credit Score & Leaderboard"]
    end

    subgraph API["2. API Layer (Python + FastAPI)"]
        Gateway["Scan, Profile & Report APIs"]
    end

    subgraph Vision["3. Vision Layer (OpenCV + PyTorch / TF)"]
        Detect["Dish Detection"]
        Portion["Portion Estimation"]
    end

    subgraph Nutrition["4. Nutrition & Rule Engine"]
        IFCT[("IFCT Ingredient Data")]
        Recipes[("Recipe & Packaged Food Data")]
        Rules["Condition & Prescription Rules"]
        Swaps["Smart Swap Engine"]
    end

    subgraph Clinic["5. Clinic Layer"]
        Plan["Prescription Sync"]
        Report["Weekly Compliance Report"]
    end

    Cam --> Gateway --> Detect --> Portion
    Portion --> Recipes
    IFCT --> Recipes
    Recipes --> Rules
    Plan --> Rules
    Rules --> Swaps --> Result
    Rules --> Score
    Rules --> Report
```

---

## 🛠️ Tech Stack & Engineering Decisions (Roadmap)

```text
Prototype today: Flask + SQLite + OpenAI vision (see above)

Planned production stack:
App:
└── Flutter / React Native   — Cross-platform mobile app (final choice pending)

Backend:
└── Python + FastAPI         — API layer and business logic

Computer Vision:
├── OpenCV                   — Image preprocessing
└── PyTorch / TensorFlow     — Food recognition and on-device inference

Nutrition:
├── IFCT Tables              — Ingredient-level nutrient values
├── Recipe & Label Data      — Cooked dishes and packaged foods
└── Rule Engine              — Condition filters and health tags
```

**Why a recipe layer?** IFCT 2017 covers uncooked food items, not composite dishes such as chapattis or curries. SnapMeal therefore needs to map each dish to its ingredients, and to use product label data for packaged foods.

---

## 🧪 Validation Plan

| Area | What we will measure |
|---|---|
| Dish detection | Accuracy on a labelled set of Indian meals |
| Portion estimation | Error against weighed portions |
| Nutrient values | Difference from dietitian calculations |
| Health tags | Agreement with clinician judgement |
| Safety | No restricted ingredient passes a prescription rule |
| Usability | Time per meal log and weekly retention |

---

## 🎤 Demo Walkthrough & Judge Q&A

### The 1-Minute Demo (sample scenarios)

| Meal | Estimate | Tag | Advice |
|---|---|---|---|
| Lay's chips (1 packet) + Diet Coke (1 can) | 260 kcal; C 25.6–27.8 g, P 3.3–3.6 g, F 15.9–17.2 g | 🔴 **Better Avoided** | Ragi chips, popcorn, roasted chana or makhana; sparkling or infused water |
| White rice, dal, 1 gulab jamun | 650 kcal; P 13–15 g, C 98–109 g, F 18 g, sugar 28 g | 🟡 **Average** | Swap gulab jamun for cucumber salad; halve the rice or choose roti |
| 2 rotis, fish steak, red amaranth (100 g) | 438 kcal; P 26–30 g, C 34–40 g, F 19–25 g | 🟢 **Good** | Enjoy your meal! |

### Top Judge Questions

**"Why not just use ChatGPT or Claude?"**
A chatbot can discuss a meal photo. SnapMeal adds a fixed nutrition source, repeatable rules, the doctor's own prescription, long-term records and recovery tracking.

**"How accurate is a photo-based estimate?"**
It is an estimate. Hidden oil, sugar and depth are hard to see, so we show ranges, plan to let users correct dishes and portions, and will test against weighed meals.

**"IFCT has no cooked dishes. How do you handle dal or gulab jamun?"**
Through recipe mapping: each dish is broken into ingredients with standard quantities. Packaged foods use label data. Home recipes vary, which is one reason for ranges.

**"Is this medical advice?"**
No. SnapMeal helps users follow dietary guidance. Diagnosis and treatment remain with the doctor.

**"How do you stop leaderboard cheating?"**
Biomarker bonuses count only from verified clinical reports. Ranking is anonymous and based on improvement, not eating less.

---

## 👥 The Team — Young Dumb & Broke

**Techno Main Salt Lake**

| Member | Role |
|---|---|
| **Neevv Khillan** | Frontend |
| **Mayukh Dey Dhara** | Backend |
| **Shreejib Das** | Data Feeder (feeds nutrition and food data into the system) |
| **Anushka Singh** | Research & Pitch (health research, presentation and demo) |

---

## ⚙️ Installation

```bash
git clone https://github.com/Shreejib/SNAPMEAL.git
cd SNAPMEAL

python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux/macOS:
# source .venv/bin/activate

pip install -r requirements.txt
```

Create a `.env` file (see `.env.example`):

```env
OPENAI_API_KEY=your_key_here
OPENAI_VISION_MODEL=gpt-4o-mini
SECRET_KEY=a_long_random_secret
```

Run the app:

```bash
flask --app app run
```

Then open http://127.0.0.1:5000.