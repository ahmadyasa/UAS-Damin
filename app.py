import os
from flask import Flask, request, jsonify, render_template
import tensorflow as tf
from PIL import Image
import io
import joblib
import pandas as pd

app = Flask(__name__)

# Tentukan path model (naik satu level ke root, lalu ke folder syntax)
MODEL_PATH = os.path.join(os.path.dirname(__file__), '..', 'model', 'model2.keras')
XGB_MODEL_PATH = os.path.join(os.path.dirname(__file__), '..', 'model', 'model1', 'model_xgb.pkl')
SCALER_PATH = os.path.join(os.path.dirname(__file__), '..', 'model', 'model1', 'scaler.pkl')
LE_PATH = os.path.join(os.path.dirname(__file__), '..', 'model', 'model1', 'label_encoder.pkl')

# Variabel global untuk menyimpan model
model = None
xgb_model = None
scaler = None
le = None

def load_model():
    global model, xgb_model, scaler, le
    if model is None:
        try:
            model = tf.keras.models.load_model(MODEL_PATH)
            print(f"Model berhasil dimuat dari {MODEL_PATH}")
        except Exception as e:
            print(f"Gagal memuat model: {e}")
            
    if xgb_model is None:
        try:
            xgb_model = joblib.load(XGB_MODEL_PATH)
            scaler = joblib.load(SCALER_PATH)
            le = joblib.load(LE_PATH)
            print("Model XGBoost, Scaler, dan Label Encoder berhasil dimuat.")
        except Exception as e:
            print(f"Gagal memuat model XGBoost/Scaler/Label Encoder: {e}")

# Fungsi preprocess gambar
def preprocess_image(image_bytes):
    try:
        # Buka gambar menggunakan Pillow
        img = Image.open(io.BytesIO(image_bytes))
        
        # Konversi ke RGB jika gambar memiliki channel alpha (RGBA) atau grayscale (L)
        if img.mode != "RGB":
            img = img.convert("RGB")
            
        # Resize ke 150x150 seperti yang diminta model
        img = img.resize((150, 150))
        
        # Konversi gambar ke array numpy
        img_array = tf.keras.utils.img_to_array(img)
        
        # Tambahkan dimensi batch (1, 150, 150, 3)
        img_array = tf.expand_dims(img_array, 0)
        
        return img_array
    except Exception as e:
        print(f"Error saat preprocessing: {e}")
        return None

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/predict', methods=['POST'])
def predict():
    if model is None:
        return jsonify({'error': 'Model belum siap, coba lagi dalam beberapa detik.'}), 503
        
    if 'file' not in request.files:
        return jsonify({'error': 'Tidak ada file gambar yang diunggah'}), 400
        
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'Nama file kosong'}), 400
        
    try:
        # Baca byte dari gambar
        image_bytes = file.read()
        
        # Preproses gambar
        processed_image = preprocess_image(image_bytes)
        
        if processed_image is None:
            return jsonify({'error': 'Gagal memproses gambar. Pastikan format gambar valid.'}), 400
            
        # Lakukan prediksi
        prediksi = model.predict(processed_image)
        probabilitas = float(prediksi[0][0])
        
        # Tentukan hasil berdasarkan threshold 0.5 (0 = Cat, 1 = Dog)
        if probabilitas > 0.5:
            hasil = 'Dog'
            prob_persen = probabilitas * 100
        else:
            hasil = 'Cat'
            prob_persen = (1 - probabilitas) * 100
            
        return jsonify({
            'success': True,
            'prediction': hasil,
            'probability': f"{prob_persen:.2f}%"
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/projek1')
def projek1():
    return render_template('projek1.html')

@app.route('/predict_projek1', methods=['POST'])
def predict_projek1():
    if xgb_model is None or scaler is None or le is None:
        return jsonify({'error': 'Model XGBoost belum siap, coba lagi dalam beberapa detik.'}), 503
        
    try:
        data = request.json
        if not data:
            return jsonify({'error': 'Data JSON tidak ditemukan'}), 400
            
        feature_cols = [
            'Start_Lat', 'Start_Lng', 'Distance(mi)', 'Temperature(F)', 'Humidity(%)',
            'Pressure(in)', 'Visibility(mi)', 'Wind_Speed(mph)', 'Precipitation(in)',
            'Amenity', 'Bump', 'Crossing', 'Give_Way', 'Junction', 'No_Exit', 'Railway',
            'Roundabout', 'Station', 'Stop', 'Traffic_Calming', 'Traffic_Signal',
            'Turning_Loop', 'Sunrise_Sunset', 'Hour', 'Day_of_Week'
        ]
        
        input_data = []
        for col in feature_cols:
            val = data.get(col, 0.0)
            if val == '':
                val = 0.0
                
            if col == 'Sunrise_Sunset':
                if val in ["Day", "Night"]:
                    val = le.transform([val])[0]
                
            input_data.append(float(val))
            
        df_input = pd.DataFrame([input_data], columns=feature_cols)
        
        kolom_numerik = ['Start_Lat', 'Start_Lng', 'Distance(mi)', 'Temperature(F)', 'Humidity(%)', 'Pressure(in)', 'Visibility(mi)', 'Wind_Speed(mph)', 'Precipitation(in)', 'Hour', 'Day_of_Week']
        df_input[kolom_numerik] = scaler.transform(df_input[kolom_numerik])
        
        probabilitas = xgb_model.predict_proba(df_input)
        
        persen_kelas_0 = probabilitas[0][0] * 100
        persen_kelas_1 = probabilitas[0][1] * 100
        
        if persen_kelas_0 > persen_kelas_1:
            prediction_main = "KELAS 1 (Dampak Ringan/Sedang)"
            if persen_kelas_0 >= 80:
                severity = 1
                detail = f"Persentase sangat tinggi ({persen_kelas_0:.2f}%). Sangat condong ke SEVERITY 1 (Hampir tidak macet)."
            else:
                severity = 2
                detail = f"Persentase menengah ({persen_kelas_0:.2f}%). Lebih condong ke SEVERITY 2 (Arus melambat)."
        else:
            prediction_main = "KELAS 2 (Dampak Parah/Ekstrem)"
            if persen_kelas_1 >= 80:
                severity = 4
                detail = f"Persentase sangat tinggi ({persen_kelas_1:.2f}%). Sangat condong ke SEVERITY 4 (Jalan tertutup total)."
            else:
                severity = 3
                detail = f"Persentase menengah ({persen_kelas_1:.2f}%). Lebih condong ke SEVERITY 3 (Macet parah)."
        
        return jsonify({
            'success': True,
            'prediction': prediction_main,
            'severity': severity,
            'detail': detail
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # Muat model sebelum server berjalan
    load_model()
    # Jalankan server
    app.run(debug=True, host='0.0.0.0', port=5000)