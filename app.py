from flask import Flask, request, jsonify, render_template, send_from_directory
import tensorflow as tf
import numpy as np
import os
from werkzeug.utils import secure_filename
import google.generativeai as genai
import cv2
import requests

app = Flask(__name__, static_folder='static')
app.config['UPLOAD_FOLDER'] = 'uploads'

# Automatically creates the 'uploads' folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# 1. Lazy Model Loader — downloads & loads on first request, not at startup
#    This lets gunicorn bind to the port instantly (fixes Render "no open ports" error)
MODEL_PATH = "plant_disease_model.keras"
_model = None  # loaded on first use

def _load_model():
    global _model
    if _model is not None:
        return _model  # already loaded

    # Download model if missing (cloud deployment)
    if not os.path.exists(MODEL_PATH):
        model_url = os.environ.get("MODEL_DOWNLOAD_URL")
        if not model_url:
            raise FileNotFoundError(
                "plant_disease_model.keras not found. "
                "Set MODEL_DOWNLOAD_URL environment variable."
            )
        print("Downloading model from URL...")
        try:
            import urllib.request
            urllib.request.urlretrieve(model_url, MODEL_PATH)
            print("Model downloaded successfully!")
        except Exception as e:
            raise RuntimeError(f"Could not download model: {e}")

    print("Loading Keras model...")
    _model = tf.keras.models.load_model(MODEL_PATH)
    print("Model loaded successfully!")
    return _model

# 2. Exact Class Names
CLASS_NAMES = [
    'Pepper__bell___Bacterial_spot', 'Pepper__bell___healthy', 'Potato___Early_blight', 
    'Potato___Late_blight', 'Potato___healthy', 'Tomato_Bacterial_spot', 
    'Tomato_Early_blight', 'Tomato_Late_blight', 'Tomato_Leaf_Mold', 
    'Tomato_Septoria_leaf_spot', 'Tomato_Spider_mites_Two_spotted_spider_mite', 
    'Tomato__Target_Spot', 'Tomato__Tomato_YellowLeaf__Curl_Virus', 
    'Tomato__Tomato_mosaic_virus', 'Tomato_healthy'
]

# 3. Serve the Homepage
@app.route('/')
def home():
    return render_template('index.html')

# 4. Serve the PWA Manifest
@app.route('/manifest.json')
def manifest():
    response = send_from_directory('static', 'manifest.json')
    response.headers['Content-Type'] = 'application/manifest+json'
    return response

# 5. Serve the Service Worker (must be at root scope)
@app.route('/service-worker.js')
def service_worker():
    response = send_from_directory('static', 'service-worker.js')
    response.headers['Content-Type'] = 'application/javascript'
    response.headers['Service-Worker-Allowed'] = '/'
    return response

# 4. The Keras AI Prediction API
@app.route('/predict', methods=['POST'])
def predict():
    if 'file' not in request.files:
        return jsonify({'error': 'No image sent.'})
    
    file = request.files['file']
    
    if file:
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        # --- SMART LEAF VALIDATION (OPENCV) ---
        cv_img = cv2.imread(filepath)
        
        if cv_img is None:
            if os.path.exists(filepath):
                os.remove(filepath)
            return jsonify({'success': False, 'error': 'Could not read image format.'})

        hsv_img = cv2.cvtColor(cv_img, cv2.COLOR_BGR2HSV)
        
        # Tighter color range (Hue 25-90 strictly targets greens & plant yellows)
        lower_color = np.array([25, 40, 40])
        upper_color = np.array([90, 255, 255])
        
        mask = cv2.inRange(hsv_img, lower_color, upper_color)
        
        total_pixels = cv_img.shape[0] * cv_img.shape[1]
        plant_pixel_ratio = cv2.countNonZero(mask) / total_pixels
        
        # Require at least 10% of the image to be plant-colored
        if plant_pixel_ratio < 0.10:
            os.remove(filepath)
            return jsonify({'success': False, 'error': 'NOT_A_LEAF'})
        # ---------------------------------------------

        # Preprocess the image for Keras
        img = tf.keras.utils.load_img(filepath, target_size=(224, 224))
        img_array = tf.keras.utils.img_to_array(img)
        img_array = tf.expand_dims(img_array, 0)
        img_array = img_array / 255.0

        # Make prediction (loads model on first call)
        model = _load_model()
        predictions = model.predict(img_array)
        top_3_indices = np.argsort(predictions[0])[-3:][::-1]
        results = []
        
        for i in top_3_indices:
            disease_name = CLASS_NAMES[i].replace('___', ' - ').replace('__', ' ').replace('_', ' ')
            confidence = round(100 * float(predictions[0][i]), 1)
            results.append({"disease": disease_name, "confidence": confidence})

        os.remove(filepath)
        return jsonify({'success': True, 'predictions': results})

# --- REAL-TIME WEATHER & DISEASE RISK API ---
@app.route('/api/weather_risk', methods=['POST'])
def weather_risk():
    data = request.json
    lat = data.get('lat')
    lon = data.get('lon')

    # 1. Get City Name from Coordinates (Reverse Geocoding)
    location_name = "LOCAL"
    try:
        geo_url = f"https://nominatim.openstreetmap.org/reverse?format=json&lat={lat}&lon={lon}"
        geo_resp = requests.get(geo_url, headers={'User-Agent': 'AgriScanApp/1.0'}).json()
        addr = geo_resp.get('address', {})
        # Tries to find the most accurate local name
        raw_name = addr.get('city', addr.get('town', addr.get('village', addr.get('suburb', 'LOCAL'))))
        location_name = str(raw_name).upper()
    except Exception as e:
        print("Geocoding error:", e)

    # 2. Fetch weather from Open-Meteo
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m&hourly=precipitation_probability&timezone=auto"
    
    try:
        resp = requests.get(url).json()
        temp = resp['current']['temperature_2m']
        humidity = resp['current']['relative_humidity_2m']
        rain_chance = resp['hourly']['precipitation_probability'][0]

        # AI Agronomist Logic: Predict disease based on environment
        risk = "Low"
        disease_warning = "Conditions are clear. Excellent time for regular maintenance."
        risk_color = "#10b981" # Emerald Green

        if humidity > 80 and temp > 25:
            risk = "High"
            disease_warning = "High humidity & heat detected! Severe risk of Late Blight & Leaf Mold."
            risk_color = "#ef4444" # Red
        elif humidity > 70:
            risk = "Moderate"
            disease_warning = "Moderate moisture. Watch out for early signs of fungal infections."
            risk_color = "#f59e0b" # Orange
        elif temp > 35:
            risk = "Moderate"
            disease_warning = "High heat alert. Risk of heat stress and Spider Mites."
            risk_color = "#f59e0b" # Orange

        return jsonify({
            'success': True,
            'location_name': location_name,
            'temp': temp,
            'humidity': humidity,
            'rain_chance': rain_chance,
            'risk_level': risk,
            'warning': disease_warning,
            'color': risk_color
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

# --- GOOGLE GEMINI AI TREATMENT GENERATOR ---
@app.route('/get_cure_ai', methods=['POST'])
def get_cure_ai():
    data = request.json
    disease_name = data.get('disease')
    language = data.get('language', 'english') 
    
    if "healthy" in disease_name.lower():
        if language == "kannada":
            return jsonify({"success": True, "treatment": "ನಿಮ್ಮ ಸಸ್ಯ ಆರೋಗ್ಯವಾಗಿದೆ! ಉತ್ತಮ ನೀರು ಮತ್ತು ಸೂರ್ಯನ ಬೆಳಕನ್ನು ಕಾಪಾಡಿಕೊಳ್ಳಿ."})
        else:
            return jsonify({"success": True, "treatment": "Your plant is healthy! Keep maintaining good watering and sunlight habits."})

    # Note: Secure this API key before uploading to GitHub!
    GEMINI_API_KEY = "AIzaSyDnex4lqvE8OziYoWJbaUQ9RGjM-Kvo4xw"
    genai.configure(api_key=GEMINI_API_KEY)

    gemini_model = genai.GenerativeModel('gemini-2.5-flash')
    lang_instruction = "Write the entire response completely in the Kannada language (ಕನ್ನಡ)." if language == "kannada" else "Write the response in English."

    prompt = f"""You are an expert Indian agronomist familiar with the climate in Yelahanka, Bangalore. 
A local farmer has a plant with {disease_name}. 

Provide a highly structured, localized treatment plan:
    1. Local Organic Remedy (Ingredients found in local markets).
    2. Chemical Treatment (Specific brands available in India).
    3. Prevention (Tailored to Bangalore's climate).
    4. EXPERT DATA: Mention specific fertilizer NPK amounts and a short prevention tip.
Keep the language extremely simple for a rural farmer, very brief, and DO NOT use any markdown formatting like asterisks or bolding.
{lang_instruction}"""

    try:
        response = gemini_model.generate_content(prompt)
        return jsonify({"success": True, "treatment": response.text.strip()})
        
    except Exception as e:
        return jsonify({"success": False, "error": f"Gemini Error: {str(e)}"})

if __name__ == '__main__':
    app.run(debug=True, port=5000, host='0.0.0.0')