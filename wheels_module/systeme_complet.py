"""
SYSTÈME COMPLET - INTÉGRATION FINALE
- Capteur FC-51 détecte camion (ESP32)
- Détection roues avec Roboflow
- Validation nombre PAIRE
- Commande barrière servo (ESP32)
"""

from roboflow import Roboflow
import cv2
import serial
import time
import numpy as np

# ========== CONFIGURATION ==========
CAMERA1_URL = "http://192.168.137.246:8080/video"  # Caméra roues
ESP32_PORT = "COM4"  # Port ESP32
ESP32_BAUD = 115200

OUTPUT_FOLDER = r"C:\Users\asus\Desktop\protest"

# Paramètres détection roues (VALIDÉS)
CONF_THRESHOLD = 5
MIN_WHEEL_SIZE = 50
GROUND_MARGIN = 30
IOU_THRESHOLD = 0.2

# ========== INITIALISATION ROBOFLOW ==========
print("="*70)
print("SYSTÈME COMPLET - CONTRÔLE BARRIÈRE + DÉTECTION ROUES")
print("="*70)
print("\n⏳ Chargement du modèle Roboflow...")
rf = Roboflow(api_key="YOUR_ROBOFLOW_API_KEY")
project = rf.workspace("YOUR_WORKSPACE").project("roue-detector")
version = project.version(1)
model = version.model
print("✅ Modèle Roboflow chargé")

# ========== INITIALISATION ESP32 ==========
print(f"\n⏳ Connexion à l'ESP32 sur {ESP32_PORT}...")
try:
    ser = serial.Serial(ESP32_PORT, ESP32_BAUD, timeout=1)
    time.sleep(2)
    print("✅ ESP32 connecté")
except Exception as e:
    print(f"❌ Erreur connexion ESP32: {e}")
    exit()

# ========== INITIALISATION CAMÉRA ==========
print(f"\n⏳ Connexion à la caméra roues...")
cap = cv2.VideoCapture(CAMERA1_URL)
if not cap.isOpened():
    print(f"❌ Impossible d'ouvrir la caméra: {CAMERA1_URL}")
    exit()
print("✅ Caméra connectée")

# Créer dossier sortie
import os
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# ========== FONCTIONS DÉTECTION ROUES ==========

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

def calculate_iou(box1, box2):
    x1_1, y1_1, x2_1, y2_1 = box1
    x1_2, y1_2, x2_2, y2_2 = box2
    x_left = max(x1_1, x1_2)
    y_top = max(y1_1, y1_2)
    x_right = min(x2_1, x2_2)
    y_bottom = min(y2_1, y2_2)
    if x_right < x_left or y_bottom < y_top:
        return 0.0
    intersection = (x_right - x_left) * (y_bottom - y_top)
    area1 = (x2_1 - x1_1) * (y2_1 - y1_1)
    area2 = (x2_2 - x1_2) * (y2_2 - y1_2)
    union = area1 + area2 - intersection
    return intersection / union if union > 0 else 0

def classify_ultra_simple(boxes_with_center, ground_margin=30):
    """Classification basée sur distance au sol"""
    ground_level = max(y2 for _, _, _, y2, _ in boxes_with_center)
    
    results = []
    for (x1, y1, x2, y2, cy) in boxes_with_center:
        distance_from_ground = ground_level - y2
        
        if distance_from_ground <= ground_margin * 3:
            label = "GROUNDED"
            color = (0, 255, 0)
        else:
            label = "RAISED"
            color = (0, 165, 255)
        
        results.append((x1, y1, x2, y2, cy, label, distance_from_ground, ground_level, color))
    
    return results

def detect_wheels_from_frame(frame):
    """Détecte et classifie les roues sur une frame"""
    temp_path = "temp_frame_system.jpg"
    cv2.imwrite(temp_path, frame)
    
    h_img, w_img = frame.shape[:2]
    
    try:
        result = model.predict(temp_path, confidence=CONF_THRESHOLD, overlap=20).json()
        predictions = result["predictions"]
    except Exception as e:
        return frame, {"wheels": 0, "grounded": 0, "raised": 0, "error": str(e)}
    
    if not predictions:
        return frame, {"wheels": 0, "grounded": 0, "raised": 0}
    
    boxes_raw = []
    for pred in predictions:
        x, y, w, h = pred["x"], pred["y"], pred["width"], pred["height"]
        x1, y1 = int(x - w/2), int(y - h/2)
        x2, y2 = int(x + w/2), int(y + h/2)
        wheel_height = y2 - y1
        wheel_width = x2 - x1
        
        if wheel_height < MIN_WHEEL_SIZE or wheel_width < MIN_WHEEL_SIZE:
            continue
        
        aspect_ratio = wheel_width / wheel_height if wheel_height > 0 else 0
        if aspect_ratio < 0.6 or aspect_ratio > 1.6:
            continue
        
        boxes_raw.append((x1, y1, x2, y2, pred["confidence"]))
    
    boxes_nms = non_max_suppression_manual(boxes_raw, iou_threshold=IOU_THRESHOLD)
    if not boxes_nms:
        return frame, {"wheels": 0, "grounded": 0, "raised": 0}
    
    boxes_with_center = []
    for (x1, y1, x2, y2) in boxes_nms:
        cy = (y1 + y2) // 2
        boxes_with_center.append((x1, y1, x2, y2, cy))
    
    classifications = classify_ultra_simple(boxes_with_center, ground_margin=GROUND_MARGIN)
    ground_level = classifications[0][7] if classifications else h_img - 10
    
    cv2.line(frame, (0, ground_level), (w_img, ground_level), (0, 255, 255), 2)
    
    grounded = raised = 0
    
    for (x1, y1, x2, y2, cy, label, distance, ground_level, color) in classifications:
        if label == "RAISED":
            raised += 1
        else:
            grounded += 1
        
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 3)
        cv2.putText(frame, label, (x1, y1 - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
        cv2.putText(frame, f"d={distance:.0f}px", (x1, y1 - 10), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
    
    total = grounded + raised
    summary = f"Roues:{total} | Grounded:{grounded} | Raised:{raised}"
    cv2.rectangle(frame, (5, 5), (500, 40), (0, 0, 0), -1)
    cv2.putText(frame, summary, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    
    return frame, {"wheels": total, "grounded": grounded, "raised": raised}

# ========== BOUCLE PRINCIPALE ==========

print("\n" + "="*70)
print("🚀 SYSTÈME DÉMARRÉ - EN ATTENTE DE DÉTECTION CAMION")
print("="*70)
print("Workflow:")
print("  1. Capteur FC-51 détecte camion")
print("  2. Analyse roues avec caméra")
print("  3. Si nombre PAIRE → Ouverture barrière")
print("  4. Barrière ouvre 58° pendant 10s puis ferme 180°")
print("="*70)
print("\nAppuyez sur CTRL+C pour arrêter\n")

detection_active = False
last_detection_time = 0
DETECTION_COOLDOWN = 15  # 15s entre deux détections

try:
    while True:
        # Lire les messages de l'ESP32
        if ser.in_waiting > 0:
            message = ser.readline().decode('utf-8', errors='ignore').strip()
            
            # Afficher TOUS les messages pour debug
            if message:  # Ignorer lignes vides
                print(f"[ESP32] {message}")
            
            # Si camion détecté et pas en cooldown
            if "CAMION_DETECTE" in message and not detection_active:
                current_time = time.time()
                if current_time - last_detection_time > DETECTION_COOLDOWN:
                    print("\n" + "="*70)
                    print("🚛 CAMION DÉTECTÉ PAR CAPTEUR FC-51")
                    print("="*70)
                    detection_active = True
                    last_detection_time = current_time
        
        # **TEST MANUEL : Envoyer détection avec touche 't'**
        # (Commenté pour production, décommenter pour test)
        # if input_available():
        #     key = input()
        #     if key == 't':
        #         print("TEST MANUEL - Simulation détection camion")
        #         detection_active = True
        
        # Si détection active, analyser les roues
        # Si détection active, analyser les roues
        if detection_active:
            print("⏳ Attente positionnement camion (20 secondes)...")
            
            # Vider le buffer de la caméra pendant l'attente
            for i in range(20):
                cap.read()  # Lire et jeter les frames
                time.sleep(1)
                if (i+1) % 5 == 0:
                    print(f"   ... {i+1}s écoulées")
            
            print("📸 Capture image caméra MAINTENANT...")
            
            # Lire LA NOUVELLE frame de la caméra
            ret, frame = cap.read()
            if not ret:
                print("❌ Erreur lecture caméra")
                detection_active = False
                continue
            
            # Augmenter la luminosité de l'image (compensation faible éclairage)
            print("💡 Ajustement luminosité...")
            frame = cv2.convertScaleAbs(frame, alpha=1.5, beta=50)  # alpha=contraste, beta=luminosité
            
            # Analyser les roues
            frame_analyzed, result = detect_wheels_from_frame(frame)
            
            if "error" in result:
                print(f"❌ Erreur détection: {result['error']}")
                detection_active = False
                continue
            
            total_wheels = result["wheels"]
            grounded = result["grounded"]
            raised = result["raised"]
            
            print(f"🔍 Résultat détection:")
            print(f"   - Total roues: {total_wheels}")
            print(f"   - Grounded: {grounded}")
            print(f"   - Raised: {raised}")
            
            # Sauvegarder l'image analysée
            timestamp = int(time.time())
            output_path = os.path.join(OUTPUT_FOLDER, f"detection_{timestamp}.jpg")
            cv2.imwrite(output_path, frame_analyzed)
            print(f"💾 Image sauvegardée: {output_path}")
            
            # Validation : nombre PAIRE
            if total_wheels > 0 and total_wheels % 2 == 0:
                print(f"\n✅ VALIDATION OK - {total_wheels} roues (nombre PAIRE)")
                print("📡 Envoi commande OPEN à l'ESP32...")
                
                # Envoyer OPEN une seule fois
                ser.write(b"OPEN\n")
                ser.flush()
                print("   Commande OPEN envoyée")
                
                # Attendre confirmation ouverture
                timeout = time.time() + 3
                while time.time() < timeout:
                    if ser.in_waiting > 0:
                        msg = ser.readline().decode('utf-8', errors='ignore').strip()
                        if msg:
                            print(f"[ESP32] {msg}")
                        if "OUVERTURE" in msg:
                            print("✅ Barrière ouverte")
                            break
                    time.sleep(0.1)
                
                # Attendre 5 secondes que le camion passe
                print("\n⏳ Attente 5 secondes (passage camion)...")
                time.sleep(5)
                
                # Fermer la barrière
                print("📡 Envoi commande CLOSE à l'ESP32...")
                ser.write(b"CLOSE\n")
                ser.flush()
                print("   Commande CLOSE envoyée")
                
                # Attendre confirmation fermeture
                timeout = time.time() + 3
                while time.time() < timeout:
                    if ser.in_waiting > 0:
                        msg = ser.readline().decode('utf-8', errors='ignore').strip()
                        if msg:
                            print(f"[ESP32] {msg}")
                        if "FERMETURE" in msg:
                            print("✅ Barrière fermée")
                            break
                    time.sleep(0.1)
                
                print("✅ CYCLE COMPLET")
                    
            elif total_wheels == 0:
                print(f"\n❌ VALIDATION ÉCHEC - Aucune roue détectée")
                print("🚫 Barrière reste fermée")
            else:
                print(f"\n❌ VALIDATION ÉCHEC - {total_wheels} roues (nombre IMPAIRE)")
                print("🚫 Barrière reste fermée")
            
            print("="*70 + "\n")
            print("⏳ En attente de prochaine détection (cooldown 15s)...\n")
            detection_active = False
        
        # Petite pause
        time.sleep(0.1)

except KeyboardInterrupt:
    print("\n\n🛑 Arrêt du système (CTRL+C détecté)")

# Nettoyage
cap.release()
ser.close()
print("✅ Système arrêté proprement")
