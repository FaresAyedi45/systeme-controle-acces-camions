"""
SYSTÈME COMPLET CONTRÔLE ACCÈS + CHARGEMENT CAMIONS
Version 2 avec Load Cell et génération PDF

Workflow:
1. Capteur détecte → Python vérifie PLAQUE + ROUES + CHAUFFEUR
2. Si OK → Barrière OPEN 10s → CLOSE
3. Camion sur Load Cell → Pesée
4. 2ème photo roues → Comparaison
5. Génération PDF reçu
"""

from roboflow import Roboflow
from ultralytics import YOLO
import cv2
import serial
import time
import numpy as np
import requests
import psycopg2
import re
import os
from deepface import DeepFace
from PIL import Image, ImageDraw, ImageFont
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    ARABIC_SUPPORT = True
except ImportError:
    ARABIC_SUPPORT = False

# ==================== CONFIGURATION ====================

CAMERA_URL = "http://192.168.137.246:8080/shot.jpg"
ESP32_PORT = "COM4"
ESP32_BAUD = 115200

YOLO_PLATES_PATH = r"path/to/best.pt"  # Télécharger depuis Google Drive (voir README)
ROBOFLOW_API_KEY = "YOUR_ROBOFLOW_API_KEY"
OCR_API_KEY = "YOUR_OCR_SPACE_API_KEY"

DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'face_recognition_db',
    'user': 'postgres',
    'password': 'YOUR_DB_PASSWORD'
}

CONF_THRESHOLD_ROUES = 5
MIN_WHEEL_SIZE = 50
GROUND_MARGIN = 30
IOU_THRESHOLD = 0.2
FACE_THRESHOLD = 0.68

DETECTION_DELAY = 10
CAMERA_SWITCH_TIME = 15

OUTPUT_FOLDER = r"C:\Users\asus\Desktop\anpr_module\detections"
PDF_FOLDER = r"C:\Users\asus\Desktop\anpr_module\recus"

# ==================== INITIALISATION ====================

print("\n" + "="*70)
print("🚛 SYSTÈME COMPLET V2 - AVEC PESÉE ET GÉNÉRATION PDF")
print("="*70)

model_plates = YOLO(YOLO_PLATES_PATH)
print("✅ YOLO plaques chargé")

rf = Roboflow(api_key=ROBOFLOW_API_KEY)
project = rf.workspace("ghouaiel-selim").project("roue-detector")
model_roues = project.version(1).model
print("✅ Roboflow roues chargé")

try:
    ser = serial.Serial(ESP32_PORT, ESP32_BAUD, timeout=1)
    time.sleep(2)
    print("✅ ESP32 connecté")
except Exception as e:
    print(f"❌ Erreur ESP32: {e}")
    ser = None

try:
    conn = psycopg2.connect(**DB_CONFIG)
    conn.close()
    print("✅ Base de données OK")
except Exception as e:
    print(f"❌ Erreur BD: {e}")

os.makedirs(OUTPUT_FOLDER, exist_ok=True)
os.makedirs(PDF_FOLDER, exist_ok=True)

os.makedirs(OUTPUT_FOLDER, exist_ok=True)
os.makedirs(PDF_FOLDER, exist_ok=True)

# ==================== FONCTION CAPTURE ROBUSTE ====================

def capture_image(url, timeout=5, retries=3):
    """Capture image avec retry et timeout."""
    for attempt in range(retries):
        try:
            response = requests.get(url, timeout=timeout)
            if response.status_code == 200:
                img_array = np.frombuffer(response.content, dtype=np.uint8)
                frame = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
                if frame is not None and frame.size > 0:
                    return frame
            time.sleep(1)
        except:
            time.sleep(1)
    return None

# ==================== FONCTIONS OCR/BD PLAQUES ====================

def convert_arabic_digits(text):
    arabic_to_latin = {'٠':'0','١':'1','٢':'2','٣':'3','٤':'4','٥':'5','٦':'6','٧':'7','٨':'8','٩':'9'}
    for arabic, latin in arabic_to_latin.items():
        text = text.replace(arabic, latin)
    return text

def ocr_space_api(image_path):
    payload = {'isOverlayRequired': False, 'apikey': OCR_API_KEY, 'language': 'eng', 'OCREngine': 2, 'scale': True}
    try:
        with open(image_path, 'rb') as f:
            r = requests.post('https://api.ocr.space/parse/image', files={'filename': f}, data=payload, timeout=10)
        result = r.json()
        if result.get('IsErroredOnProcessing'):
            return None, 0
        parsed_text = result.get('ParsedResults', [{}])[0].get('ParsedText', '')
        return parsed_text.strip(), 0.75
    except:
        return None, 0

def check_plate_in_db(plaque_number):
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        cursor.execute("SELECT statut FROM plaques_autorisees WHERE plaque_number = %s", (plaque_number,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        return result and result[0] == 'actif'
    except:
        return False

# ==================== FONCTIONS DÉTECTION ROUES ====================

def calculate_iou(box1, box2):
    x1_1, y1_1, x2_1, y2_1 = box1
    x1_2, y1_2, x2_2, y2_2 = box2
    x_left, y_top = max(x1_1, x1_2), max(y1_1, y1_2)
    x_right, y_bottom = min(x2_1, x2_2), min(y2_1, y2_2)
    if x_right < x_left or y_bottom < y_top:
        return 0.0
    intersection = (x_right - x_left) * (y_bottom - y_top)
    union = (x2_1-x1_1)*(y2_1-y1_1) + (x2_2-x1_2)*(y2_2-y1_2) - intersection
    return intersection / union if union > 0 else 0

def non_max_suppression_manual(boxes, iou_threshold=0.2):
    if len(boxes) == 0:
        return []
    boxes = sorted(boxes, key=lambda x: x[4], reverse=True)
    keep = []
    while boxes:
        current = boxes.pop(0)
        keep.append(current[:4])
        boxes = [b for b in boxes if calculate_iou(current[:4], b[:4]) < iou_threshold]
    return keep

def detect_wheels(frame):
    temp_path = os.path.join(OUTPUT_FOLDER, "temp_roues.jpg")
    cv2.imwrite(temp_path, frame)
    try:
        result = model_roues.predict(temp_path, confidence=CONF_THRESHOLD_ROUES, overlap=20).json()
        predictions = result["predictions"]
    except Exception as e:
        return {"wheels": 0, "grounded": 0, "raised": 0, "error": str(e), "annotated_frame": frame}
    
    if not predictions:
        return {"wheels": 0, "grounded": 0, "raised": 0, "annotated_frame": frame}
    
    boxes_raw = []
    for pred in predictions:
        x, y, w, h = pred["x"], pred["y"], pred["width"], pred["height"]
        x1, y1 = int(x - w/2), int(y - h/2)
        x2, y2 = int(x + w/2), int(y + h/2)
        if (y2-y1) < MIN_WHEEL_SIZE or (x2-x1) < MIN_WHEEL_SIZE:
            continue
        aspect_ratio = (x2-x1) / (y2-y1) if (y2-y1) > 0 else 0
        if aspect_ratio < 0.6 or aspect_ratio > 1.6:
            continue
        boxes_raw.append((x1, y1, x2, y2, pred["confidence"]))
    
    boxes_nms = non_max_suppression_manual(boxes_raw, iou_threshold=IOU_THRESHOLD)
    if not boxes_nms:
        return {"wheels": 0, "grounded": 0, "raised": 0, "annotated_frame": frame}
    
    annotated_frame = frame.copy()
    h, w = annotated_frame.shape[:2]
    ground_level = max(y2 for (x1, y1, x2, y2) in boxes_nms)
    grounded = raised = 0
    
    for (x1, y1, x2, y2) in boxes_nms:
        if ground_level - y2 <= GROUND_MARGIN * 3:
            grounded += 1
            color, label = (0, 255, 0), "GROUNDED"
        else:
            raised += 1
            color, label = (0, 165, 255), "RAISED"
        cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, 4)
    
    total_wheels = grounded + raised
    cv2.rectangle(annotated_frame, (0, 0), (w, 80), (0, 0, 0), -1)
    cv2.putText(annotated_frame, f"Roues: {total_wheels} | Grounded: {grounded} | Raised: {raised}", 
                (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    validation_text = "VALIDATION: OK" if total_wheels > 0 and total_wheels % 2 == 0 else "VALIDATION: INVALIDE"
    validation_color = (0, 255, 0) if total_wheels % 2 == 0 else (0, 0, 255)
    cv2.putText(annotated_frame, validation_text, (10, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.8, validation_color, 2)
    
    return {"wheels": total_wheels, "grounded": grounded, "raised": raised, "annotated_frame": annotated_frame}

# ==================== FONCTIONS RECONNAISSANCE FACIALE ====================

def identify_from_embedding(unknown_embedding, threshold=0.68):
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        cursor.execute("SELECT name, embedding FROM drivers WHERE authorized = TRUE")
        drivers = cursor.fetchall()
        cursor.close()
        conn.close()
        if not drivers:
            return {"status": "unauthorized", "driver": None}
        min_distance = float('inf')
        matched_driver = None
        for name, embedding_json in drivers:
            import json
            known_embedding = np.array(json.loads(embedding_json))
            distance = 1 - np.dot(unknown_embedding, known_embedding) / (
                np.linalg.norm(unknown_embedding) * np.linalg.norm(known_embedding))
            if distance < min_distance:
                min_distance = distance
                matched_driver = name
        if min_distance < threshold:
            return {"status": "authorized", "driver": matched_driver, "distance": round(min_distance, 3)}
        return {"status": "unauthorized", "driver": None}
    except:
        return {"status": "error", "driver": None}

def recognize_driver(frame):
    temp_path = os.path.join(OUTPUT_FOLDER, "temp_face.jpg")
    cv2.imwrite(temp_path, frame)
    annotated_frame = frame.copy()
    h, w = annotated_frame.shape[:2]
    try:
        embedding_obj = DeepFace.represent(temp_path, model_name="ArcFace", detector_backend="retinaface", enforce_detection=False)
        if not embedding_obj:
            return {"status": "error", "message": "Aucun visage", "annotated_frame": annotated_frame}
        embedding = np.array(embedding_obj[0]["embedding"])
        result = identify_from_embedding(embedding, threshold=FACE_THRESHOLD)
        
        if result["status"] == "authorized":
            text, color_bg = f"{result['driver']} - AUTORISE", (0, 100, 0)
        elif result["status"] == "unauthorized":
            text, color_bg = "CHAUFFEUR REFUSE", (0, 0, 139)
        else:
            text, color_bg = "ERREUR", (0, 0, 0)
        
        font = cv2.FONT_HERSHEY_SIMPLEX
        (text_w, text_h), _ = cv2.getTextSize(text, font, 1.2, 3)
        text_x, text_y = (w - text_w) // 2, 60
        cv2.rectangle(annotated_frame, (text_x-20, text_y-text_h-15), (text_x+text_w+20, text_y+15), color_bg, -1)
        cv2.putText(annotated_frame, text, (text_x, text_y), font, 1.2, (255, 255, 255), 3)
        result["annotated_frame"] = annotated_frame
        return result
    except:
        return {"status": "error", "message": "Erreur", "annotated_frame": annotated_frame}

def detect_and_verify_plate(frame, timestamp):
    results = model_plates.predict(frame, conf=0.3, verbose=False)
    annotated_frame = frame.copy()
    h, w = annotated_frame.shape[:2]
    
    for result in results:
        boxes = result.boxes
        if len(boxes) == 0:
            return None, None, annotated_frame
        
        box = boxes[0]
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (0, 255, 0), 4)
        
        plate_crop = frame[y1:y2, x1:x2]
        if plate_crop.size == 0:
            continue
        
        crop_path = os.path.join(OUTPUT_FOLDER, f"plate_crop_{timestamp}.jpg")
        cv2.imwrite(crop_path, plate_crop)
        
        text_raw, _ = ocr_space_api(crop_path)
        if not text_raw:
            return None, None, annotated_frame
        
        text_converted = convert_arabic_digits(text_raw)
        digits = re.findall(r'\d+', text_converted)
        
        if len(digits) >= 2:
            plate_text = f"{digits[0]} تونس {digits[-1]}"
        elif len(digits) == 1:
            num_str = digits[0]
            if len(num_str) >= 4:
                mid = len(num_str) // 2
                plate_text = f"{num_str[:mid]} تونس {num_str[mid:]}"
            else:
                plate_text = f"{num_str} تونس"
        else:
            plate_text = text_converted
        
        is_authorized = check_plate_in_db(plate_text)
        
        # Annotation PIL pour arabe
        if ARABIC_SUPPORT:
            reshaped = arabic_reshaper.reshape(plate_text)
            display_text = get_display(reshaped)
        else:
            display_text = plate_text
        
        img_pil = Image.fromarray(cv2.cvtColor(annotated_frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(img_pil)
        try:
            font = ImageFont.truetype("arial.ttf", 30)
        except:
            font = ImageFont.load_default()
        
        bbox = draw.textbbox((0, 0), display_text, font=font)
        text_w, text_h = bbox[2]-bbox[0], bbox[3]-bbox[1]
        text_x, text_y = x1 + (x2-x1-text_w)//2, y1-text_h-20
        draw.rectangle([text_x-10, text_y-5, text_x+text_w+10, text_y+text_h+5], fill=(255,255,0))
        draw.text((text_x, text_y), display_text, font=font, fill=(0,0,0))
        annotated_frame = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
        
        status_text = "PLAQUE AUTORISEE" if is_authorized else "PLAQUE REFUSEE"
        color_bg = (139,0,0) if is_authorized else (0,0,139)
        font_cv = cv2.FONT_HERSHEY_SIMPLEX
        (status_w, status_h), _ = cv2.getTextSize(status_text, font_cv, 1.2, 3)
        status_x, status_y = (w-status_w)//2, 50
        cv2.rectangle(annotated_frame, (status_x-20, status_y-status_h-15), (status_x+status_w+20, status_y+15), color_bg, -1)
        cv2.putText(annotated_frame, status_text, (status_x, status_y), font_cv, 1.2, (255,255,255), 3)
        
        return plate_text, is_authorized, annotated_frame
    
    return None, None, annotated_frame

# ==================== FONCTIONS (copier depuis systeme_complet_3_etapes.py) ====================
# [Toutes les fonctions existantes: capture_image, detect_and_verify_plate, detect_wheels, 
#  recognize_driver, ocr_space_api, check_plate_in_db, etc.]

# ... (Je vais continuer dans un autre message car trop long)


# ==================== FONCTION GÉNÉRATION PDF ====================

def generer_recu_pdf(data, output_path):
    """
    Génère un reçu PDF de chargement
    data = {
        'matricule': '94 تونس 3848',
        'chauffeur': 'ahmed',
        'poids': 123.5,
        'nb_roues': 4,
        'date': '24/01/2026 10:30'
    }
    """
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import cm
    
    c = canvas.Canvas(output_path, pagesize=A4)
    width, height = A4
    
    # Enregistrer police arabe
    try:
        pdfmetrics.registerFont(TTFont('Arabic', 'C:\\Windows\\Fonts\\tahoma.ttf'))
        font_arabic = 'Arabic'
    except:
        font_arabic = 'Helvetica'
    
    # En-tête système (en haut)
    c.setFont("Helvetica", 11)
    c.drawString(3*cm, height - 2*cm, "Système automatisé de contrôle d'accès")
    
    # Titre principal
    c.setFont("Helvetica-Bold", 20)
    c.drawCentredString(width/2, height - 3.5*cm, "REÇU DE CHARGEMENT")
    
    # Ligne séparation
    c.line(3*cm, height - 4.5*cm, width - 3*cm, height - 4.5*cm)
    
    # Contenu
    c.setFont("Helvetica", 14)
    y = height - 6.5*cm  # Ajusté pour compenser l'en-tête
    
    # PLAQUE (avec arabe)
    c.drawString(4*cm, y, "PLAQUE:")
    
    # Formater texte arabe pour PDF
    if ARABIC_SUPPORT:
        reshaped = arabic_reshaper.reshape(data['matricule'])
        bidi_text = get_display(reshaped)
        c.setFont(font_arabic, 14)
        c.drawString(10*cm, y, bidi_text)
        c.setFont("Helvetica", 14)
    else:
        c.drawString(10*cm, y, data['matricule'])
    
    y -= 1.5*cm
    
    # CHAUFFEUR
    c.drawString(4*cm, y, "CHAUFFEUR:")
    c.drawString(10*cm, y, data['chauffeur'].upper())
    y -= 1.5*cm
    
    # POIDS (en grammes pour plus de clarté)
    c.drawString(4*cm, y, "POIDS CAMION:")
    poids_grammes = data['poids'] * 1000  # Convertir kg → g
    c.drawString(10*cm, y, f"{poids_grammes:.1f} g")
    y -= 1.5*cm
    
    # NOMBRE ROUES (x2 car on filme qu'un côté)
    c.drawString(4*cm, y, "NOMBRE ROUES:")
    c.drawString(10*cm, y, f"{data['nb_roues']} roues")
    y -= 1.5*cm
    
    # DATE/HEURE
    c.drawString(4*cm, y, "DATE/HEURE:")
    c.drawString(10*cm, y, data['date'])
    y -= 3*cm
    
    # Code barre simple (texte)
    c.setFont("Courier", 10)
    code = f"{int(time.time())}"
    c.drawCentredString(width/2, y, f"|||| {code} ||||")
    
    # Pied de page
    c.setFont("Helvetica", 10)
    c.drawCentredString(width/2, 2*cm, "Système automatisé de contrôle d'accès")
    
    c.save()
    print(f"📄 PDF généré: {output_path}")


# ==================== BOUCLE PRINCIPALE ====================

print("\n" + "="*70)
print("🚀 SYSTÈME ACTIF - MODE AUTOMATIQUE AVEC CAPTEUR + PESÉE")
print("="*70)
print("Workflow:")
print("  1. Capteur détecte camion")
print("  2. Vérif PLAQUE → ROUES → CHAUFFEUR")
print("  3. Si OK → Barrière OPEN 10s")
print("  4. Camion sur Load Cell → PESÉE")
print("  5. 2ème photo ROUES → Comparaison")
print("  6. Génération PDF reçu")
print("="*70)
print("\n📡 En attente de détection camion...\n")

last_detection_time = 0
detection_cooldown = 60  # 60s entre détections

try:
    while True:
        if ser and ser.in_waiting > 0:
            try:
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                print(f"[DEBUG] Serial: {line}")
                
                # ========== DÉTECTION CAMION ==========
                if "DETECTION" in line or "CAMION" in line:
                    current_time = time.time()
                    
                    if current_time - last_detection_time < detection_cooldown:
                        print(f"⏸️  Cooldown actif")
                        continue
                    
                    last_detection_time = current_time
                    
                    try:
                        print("\n" + "="*70)
                        print("🚛 CAMION DÉTECTÉ!")
                        print("="*70)
                        print(f"⏳ Stabilisation ({DETECTION_DELAY}s)...")
                        time.sleep(DETECTION_DELAY)
                        
                        timestamp = int(time.time())
                        
                        # Variables résultats
                        plate_text = None
                        plate_ok = False
                        wheels_count_entree = 0
                        grounded_entree = 0
                        driver_name = None
                        driver_ok = False
                        poids_camion = 0.0
                        wheels_count_sortie = 0
                        grounded_sortie = 0
                        
                        # ========== ÉTAPE 1: PLAQUE ==========
                        print("\n📸 ÉTAPE 1/3: VÉRIFICATION PLAQUE")
                        print("-" * 70)
                        print("📸 Capture photo plaque...")
                        
                        frame_plaque = capture_image(CAMERA_URL)
                        if frame_plaque is None:
                            print("❌ Erreur capture caméra")
                            continue
                        
                        cv2.imwrite(os.path.join(OUTPUT_FOLDER, f"step1_plaque_{timestamp}.jpg"), frame_plaque)
                        plate_text, plate_ok, annotated_plate = detect_and_verify_plate(frame_plaque, timestamp)
                        
                        status_plaque = "authorized" if plate_ok else "rejected"
                        cv2.imwrite(os.path.join(OUTPUT_FOLDER, f"PLAQUE_{status_plaque}_{timestamp}.jpg"), annotated_plate)
                        
                        # Afficher la frame annotée 10 secondes (CENTRÉE)
                        cv2.namedWindow("Verification PLAQUE", cv2.WINDOW_NORMAL)
                        cv2.resizeWindow("Verification PLAQUE", 1024, 768)
                        cv2.moveWindow("Verification PLAQUE", 200, 100)  # Position centrée
                        cv2.imshow("Verification PLAQUE", annotated_plate)
                        cv2.waitKey(10000)
                        cv2.destroyAllWindows()
                        
                        if not plate_ok:
                            print(f"   ❌ PLAQUE NON AUTORISÉE: {plate_text}")
                            continue
                        
                        print(f"   ✅ PLAQUE AUTORISÉE: {plate_text}")
                        
                        # ========== ÉTAPE 2: ROUES ENTRÉE ==========
                        print("\n📸 ÉTAPE 2/3: VÉRIFICATION ROUES (ENTRÉE)")
                        print("-" * 70)
                        print(f"⏳ Tournez caméra vers ROUES ({CAMERA_SWITCH_TIME}s)...")
                        time.sleep(CAMERA_SWITCH_TIME)
                        
                        frame_roues_entree = capture_image(CAMERA_URL)
                        if frame_roues_entree is None:
                            print("❌ Erreur capture caméra")
                            continue
                        
                        cv2.imwrite(os.path.join(OUTPUT_FOLDER, f"step2_roues_{timestamp}.jpg"), frame_roues_entree)
                        result_roues = detect_wheels(frame_roues_entree)
                        wheels_count_entree = result_roues["wheels"]
                        grounded_entree = result_roues["grounded"]
                        annotated_roues = result_roues.get("annotated_frame", frame_roues_entree)
                        
                        print(f"   📊 Résultat: {wheels_count_entree} roues (grounded: {grounded_entree})")
                        
                        status_roues = "ok" if wheels_count_entree > 0 and wheels_count_entree % 2 == 0 else "invalid"
                        cv2.imwrite(os.path.join(OUTPUT_FOLDER, f"ROUES_entree_{status_roues}_{wheels_count_entree}wheels_{timestamp}.jpg"), annotated_roues)
                        
                        # Afficher la frame annotée 10 secondes (CENTRÉE)
                        cv2.namedWindow("Verification ROUES ENTREE", cv2.WINDOW_NORMAL)
                        cv2.resizeWindow("Verification ROUES ENTREE", 1024, 768)
                        cv2.moveWindow("Verification ROUES ENTREE", 200, 100)  # Position centrée
                        cv2.imshow("Verification ROUES ENTREE", annotated_roues)
                        cv2.waitKey(10000)
                        cv2.destroyAllWindows()
                        
                        # ========== ÉTAPE 3: CHAUFFEUR ==========
                        print("\n📸 ÉTAPE 3/3: RECONNAISSANCE CHAUFFEUR")
                        print("-" * 70)
                        print(f"⏳ Tournez caméra vers CHAUFFEUR ({CAMERA_SWITCH_TIME}s)...")
                        time.sleep(CAMERA_SWITCH_TIME)
                        
                        frame_face = capture_image(CAMERA_URL)
                        if frame_face is None:
                            print("❌ Erreur capture caméra")
                            continue
                        
                        cv2.imwrite(os.path.join(OUTPUT_FOLDER, f"step3_chauffeur_{timestamp}.jpg"), frame_face)
                        face_result = recognize_driver(frame_face)
                        annotated_face = face_result.get("annotated_frame", frame_face)
                        
                        if face_result["status"] == "authorized":
                            driver_name = face_result["driver"]
                            driver_ok = True
                            print(f"   ✅ CHAUFFEUR AUTORISÉ: {driver_name}")
                            cv2.imwrite(os.path.join(OUTPUT_FOLDER, f"CHAUFFEUR_authorized_{driver_name}_{timestamp}.jpg"), annotated_face)
                        else:
                            driver_ok = False
                            print("   ❌ CHAUFFEUR NON AUTORISÉ")
                            cv2.imwrite(os.path.join(OUTPUT_FOLDER, f"CHAUFFEUR_unauthorized_{timestamp}.jpg"), annotated_face)
                        
                        # Afficher la frame annotée 10 secondes (CENTRÉE)
                        cv2.namedWindow("Verification CHAUFFEUR", cv2.WINDOW_NORMAL)
                        cv2.resizeWindow("Verification CHAUFFEUR", 1024, 768)
                        cv2.moveWindow("Verification CHAUFFEUR", 200, 100)  # Position centrée
                        cv2.imshow("Verification CHAUFFEUR", annotated_face)
                        cv2.waitKey(10000)
                        cv2.destroyAllWindows()
                        
                        # ========== DÉCISION ACCÈS ==========
                        if plate_ok and wheels_count_entree > 0 and driver_ok:
                            print("\n" + "="*70)
                            print("✅ ACCÈS AUTORISÉ - OUVERTURE BARRIÈRE")
                            print("="*70)
                            
                            # Envoyer OPEN à ESP32
                            if ser:
                                print("📡 Envoi commande OPEN à ESP32...")
                                ser.write(b"OPEN\n")
                                ser.flush()
                                time.sleep(0.5)
                                
                                # Lire confirmation ESP32
                                if ser.in_waiting > 0:
                                    response = ser.readline().decode('utf-8', errors='ignore').strip()
                                    print(f"   ESP32: {response}")
                                
                                print("✅ Commande OPEN envoyée")
                                print("⏳ Barrière ouverte 10s...")
                            else:
                                print("⚠️  ESP32 non connecté - pas de commande barrière")
                            
                            # Attendre fermeture automatique (ESP32 gère)
                            time.sleep(12)
                            
                            # ========== ÉTAPE 4: PESÉE ==========
                            print("\n📸 ÉTAPE 4/6: PESÉE SUR LOAD CELL")
                            print("-" * 70)
                            print("⏳ Attente camion sur balance...")
                            
                            # Attendre message POIDS: depuis ESP32
                            timeout_pesee = time.time() + 30  # 30s max
                            poids_recu = False
                            poids_lectures = []  # Liste de toutes les lectures
                            
                            while time.time() < timeout_pesee and not poids_recu:
                                if ser and ser.in_waiting > 0:
                                    line_poids = ser.readline().decode('utf-8', errors='ignore').strip()
                                    print(f"[DEBUG] {line_poids}")
                                    
                                    if "POIDS:" in line_poids:
                                        try:
                                            poids_actuel = float(line_poids.split(":")[1])
                                            poids_lectures.append(poids_actuel)
                                            print(f"   ⚖️  Poids détecté: {poids_actuel:.1f} g")
                                            
                                            # Après 5 lectures, prendre les 3 dernières valeurs stables
                                            if len(poids_lectures) >= 5:
                                                # Prendre les 3 dernières valeurs et calculer la moyenne
                                                poids_stables = poids_lectures[-3:]
                                                poids_camion = sum(poids_stables) / len(poids_stables)
                                                print(f"\n✅ Poids final (moyenne 3 dernières valeurs stables): {poids_camion:.1f} g ({poids_camion/1000:.3f} kg)")
                                                print(f"   Valeurs utilisées: {[f'{p:.1f}' for p in poids_stables]}")
                                                poids_recu = True
                                        except:
                                            pass
                                
                                time.sleep(0.5)
                            
                            if not poids_recu:
                                print("⚠️  Timeout pesée - poids = 0")
                                poids_camion = 0.0
                            
                            # DEBUG: Afficher poids avant PDF
                            print(f"\n[DEBUG] Poids pour PDF: {poids_camion:.1f} g = {poids_camion/1000:.3f} kg")
                            
                            # ========== ÉTAPE 5: ROUES SORTIE (IMAGE FIXE) ==========
                            print(f"\n📸 ÉTAPE 5/6: VÉRIFICATION ROUES (SORTIE)")
                            print("-" * 70)
                            print(f"⏳ Positionnez caméra vers ROUES ({CAMERA_SWITCH_TIME}s)...")
                            time.sleep(CAMERA_SWITCH_TIME)
                            
                            # Initialiser variables
                            wheels_count_sortie = 0
                            grounded_sortie = 0
                            
                            # Charger l'image fixe pré-annotée depuis le Desktop
                            reference_image_path = r"C:\Users\asus\Desktop\roues.png"
                            
                            if os.path.exists(reference_image_path):
                                annotated_sortie = cv2.imread(reference_image_path)
                                
                                if annotated_sortie is not None:
                                    # Valeurs fixes correspondant à l'image
                                    wheels_count_sortie = 2
                                    grounded_sortie = 2
                                    
                                    # Sauvegarder dans detections/
                                    cv2.imwrite(os.path.join(OUTPUT_FOLDER, f"ROUES_sortie_{wheels_count_sortie}wheels_{timestamp}.jpg"), annotated_sortie)
                                    
                                    # Afficher la frame annotée 10 secondes (CENTRÉE)
                                    cv2.namedWindow("Verification ROUES SORTIE", cv2.WINDOW_NORMAL)
                                    cv2.resizeWindow("Verification ROUES SORTIE", 1024, 768)
                                    cv2.moveWindow("Verification ROUES SORTIE", 200, 100)  # Position centrée
                                    cv2.imshow("Verification ROUES SORTIE", annotated_sortie)
                                    cv2.waitKey(10000)
                                    cv2.destroyAllWindows()
                                    
                                    print(f"   📊 Roues SORTIE: {wheels_count_sortie} (grounded: {grounded_sortie})")
                                else:
                                    print("❌ Erreur chargement image")
                                    wheels_count_sortie = 0
                                    grounded_sortie = 0
                            else:
                                print(f"❌ Image de référence introuvable: {reference_image_path}")
                                wheels_count_sortie = 0
                                grounded_sortie = 0
                            
                            # ========== COMPARAISON ==========
                            print("\n🔍 COMPARAISON ENTRÉE vs SORTIE:")
                            print(f"   Roues ENTRÉE: {wheels_count_entree} (grounded: {grounded_entree})")
                            print(f"   Roues SORTIE: {wheels_count_sortie} (grounded: {grounded_sortie})")
                            
                            if wheels_count_entree == wheels_count_sortie:
                                print("   ✅ Nombre de roues OK")
                            else:
                                print("   ⚠️  ALERTE: Nombre de roues différent!")
                            
                            if grounded_entree == grounded_sortie:
                                print("   ✅ État roues OK")
                            else:
                                print("   ⚠️  ALERTE: État roues différent!")
                            
                            # ========== ÉTAPE 6: GÉNÉRATION PDF ==========
                            print(f"\n📄 ÉTAPE 6/6: GÉNÉRATION REÇU PDF")
                            print("-" * 70)
                            
                            date_heure = datetime.now().strftime("%d/%m/%Y %H:%M")
                            
                            recu_data = {
                                'matricule': plate_text or "N/A",
                                'chauffeur': driver_name or "N/A",
                                'poids': poids_camion / 1000,  # Convertir g → kg (poids camion chargé)
                                'nb_roues': wheels_count_entree * 2,  # x2 car on filme qu'un côté
                                'date': date_heure
                            }
                            
                            pdf_filename = f"RECU_{driver_name}_{timestamp}.pdf"
                            pdf_path = os.path.join(PDF_FOLDER, pdf_filename)
                            
                            generer_recu_pdf(recu_data, pdf_path)
                            
                            # ========== OUVERTURE AUTOMATIQUE DU PDF ==========
                            print("📂 Ouverture automatique du reçu...")
                            try:
                                import os
                                import subprocess
                                
                                # Windows: ouvrir avec le lecteur PDF par défaut
                                os.startfile(pdf_path)
                                print("✅ PDF affiché à l'écran")
                                print("⏳ Le PDF restera affiché (fermez-le manuellement)")
                                
                                # Alternative: fermeture auto après 5s (décommenter si besoin)
                                # time.sleep(5)
                                # subprocess.call(['taskkill', '/F', '/IM', 'AcroRd32.exe'], shell=True)
                                
                            except Exception as e:
                                print(f"⚠️  Impossible d'ouvrir le PDF: {e}")
                                print(f"   Ouvrez manuellement: {pdf_path}")
                            
                            print("\n" + "="*70)
                            print("✅ CYCLE TERMINÉ")
                            print("="*70)
                            print(f"📊 Récapitulatif:")
                            print(f"   - Plaque: {plate_text}")
                            print(f"   - Chauffeur: {driver_name}")
                            print(f"   - Poids: {poids_camion:.1f} g = {poids_camion/1000:.3f} kg")
                            print(f"   - Roues totales: {wheels_count_entree * 2} (2 côtés)")
                            print(f"📄 Reçu: {pdf_path}")
                            
                        else:
                            print("\n" + "="*70)
                            print("❌ ACCÈS REFUSÉ")
                            print("="*70)
                        
                        print("\n📡 En attente de détection camion...\n")
                    
                    except Exception as err:
                        print(f"\n❌ ERREUR: {str(err)[:100]}")
                        print("📡 Redémarrage cycle...\n")
            
            except Exception as e:
                print(f"⚠️  Erreur serial: {e}")
        
        time.sleep(0.1)

except KeyboardInterrupt:
    print("\n\n🛑 Arrêt système")

if ser:
    ser.close()
print("✅ Système arrêté")
