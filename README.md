# AgriScan Pro 🌱 — AI Plant Disease Detection

An AI-powered plant disease detection web app for farmers, built as a **Progressive Web App (PWA)** — installable directly from Chrome.

---

## ✨ Features

- 🔬 **AI Leaf Scanning** — Upload or camera-capture a leaf; get instant disease diagnosis using a trained Keras model
- 🌦️ **Live Weather & Disease Risk** — Real-time temperature, humidity, rain chance, and fungal risk assessment using Open-Meteo API
- 💊 **AI Treatment Plans** — Powered by Google Gemini AI, providing localized remedies in English or Kannada
- 👨‍🌾 **Farmer Community** — Post updates, share images, like and reply to fellow farmers
- 📲 **PWA / Installable** — Works offline, adds to home screen, opens like a native app

---

## 🗂️ Project Structure

```
├── app.py                  # Flask backend (AI model, APIs)
├── templates/
│   └── index.html          # Full frontend (HTML/CSS/JS)
├── static/
│   ├── manifest.json       # PWA manifest
│   ├── service-worker.js   # Offline caching
│   └── icons/              # App icons (192px, 512px)
├── uploads/                # Temporary image uploads (gitignored)
├── .gitignore
└── requirements.txt
```

> **Note:** The trained model file (`plant_disease_model.keras`) is excluded from this repo due to its size (~32MB). Download it separately and place it in the project root.

---

## 🚀 Setup & Run

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Add the model
Place `plant_disease_model.keras` in the project root directory.

### 3. Run the Flask server
```bash
python app.py
```

### 4. Open in Chrome
Visit `http://127.0.0.1:5000` — you'll see an **Install** banner to add it to your desktop/phone.

---

## 🧠 Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python, Flask |
| AI Model | TensorFlow / Keras (MobileNetV2-based) |
| Leaf Validation | OpenCV |
| Treatment AI | Google Gemini 2.5 Flash |
| Weather | Open-Meteo API + Nominatim |
| Frontend | Vanilla HTML/CSS/JS (mobile-first) |
| PWA | Web App Manifest + Service Worker |

---

## 🌿 Supported Diseases (15 classes)

Pepper Bacterial Spot, Potato Early Blight, Potato Late Blight, Tomato Bacterial Spot, Tomato Early Blight, Tomato Late Blight, Tomato Leaf Mold, Tomato Septoria Leaf Spot, Tomato Spider Mites, Tomato Target Spot, Tomato Yellow Leaf Curl Virus, Tomato Mosaic Virus, and healthy variants.

---

## 📦 Install as App (Chrome)

1. Run the server and visit `http://127.0.0.1:5000`
2. An **"Install AgriScan Pro"** banner appears
3. Click **Install** → confirm → app opens in its own window!
