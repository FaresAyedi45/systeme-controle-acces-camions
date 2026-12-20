# 🔧 Configuration du Système

## 📋 Prérequis

### 1. Clés API Requises

| Service | Utilité | Obtention |
|---------|---------|-----------|
| **Roboflow** | Détection roues | [app.roboflow.com/settings/api](https://app.roboflow.com/settings/api) |
| **OCR.space** | Reconnaissance texte plaques | [ocr.space/ocrapi](https://ocr.space/ocrapi) |

### 2. Modèles YOLO

- **best.pt** (6.2 MB) : Modèle détection plaques tunisiennes
- 📍 **Placer dans** : `anpr_module/best.pt`
- ⚠️ **Non inclus dans le repo** (trop lourd pour GitHub, exclus par .gitignore)
- 📥 **Télécharger** : Contacter les auteurs du projet ou entraîner votre propre modèle

### 3. Base de Données PostgreSQL

```bash
# Installation PostgreSQL
sudo apt install postgresql postgresql-contrib  # Linux
# ou télécharger depuis postgresql.org pour Windows

# Créer la base de données
psql -U postgres
CREATE DATABASE face_recognition_db;
\q

# Exécuter le script SQL
psql -U postgres -d face_recognition_db -f SQL/create_database.sql
```

---

## ⚙️ Configuration Variables d'Environnement

### Étape 1 : Créer le fichier `.env`

```bash
cp .env.example .env
```

### Étape 2 : Remplir les valeurs

Éditer `.env` avec vos vraies valeurs :

```env
# Base de données
DB_USER=postgres
DB_PASSWORD=votre_mot_de_passe_postgresql
DB_HOST=localhost
DB_NAME=face_recognition_db

# APIs
ROBOFLOW_API_KEY=votre_clé_roboflow
ROBOFLOW_WORKSPACE=votre_workspace
OCR_API_KEY=votre_clé_ocr_space

# Caméra IP (application IP Webcam ou DroidCam)
CAMERA_URL=http://192.168.X.X:8080/shot.jpg

# ESP32
ESP32_PORT=COM4  # Windows: COM4, Linux: /dev/ttyUSB0
ESP32_BAUD=115200

# Modèles
YOLO_PLATES_PATH=anpr_module/best.pt
```

---

## 🔌 Configuration Matériel

### Caméra IP

**Applications recommandées :**
- **IP Webcam** (Android) : [Play Store](https://play.google.com/store/apps/details?id=com.pas.webcam)
- **DroidCam** (Android/iOS) : [droidcam.com](https://www.dev47apps.com/)

**Configuration :**
1. Installer l'application sur smartphone
2. Connecter au même réseau WiFi que l'ordinateur
3. Noter l'URL affichée (ex: `http://192.168.1.100:8080`)
4. Tester l'accès : `http://IP:PORT/shot.jpg`

### ESP32

**Connexions :**

| Composant | Pin ESP32 | Description |
|-----------|-----------|-------------|
| Capteur FC-51 | GPIO 13 | Détection présence camion |
| Servo barrière | GPIO 12 | Commande ouverture/fermeture |
| Load Cell | HX711 | Pesée (optionnel) |

**Upload du code :**
```bash
# Depuis Arduino IDE
1. Ouvrir arduino/esp32_systeme_complet.ino
2. Sélectionner carte : ESP32 Dev Module
3. Port : COM4 (vérifier dans Gestionnaire périphériques)
4. Upload
```

---

## 🗄️ Configuration Base de Données

### Structure Tables

```sql
-- Chauffeurs autorisés (reconnaissance faciale)
CREATE TABLE drivers (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    embedding TEXT NOT NULL,
    authorized BOOLEAN DEFAULT TRUE
);

-- Plaques autorisées (ANPR)
CREATE TABLE plaques_autorisees (
    id SERIAL PRIMARY KEY,
    plaque_number VARCHAR(50) UNIQUE NOT NULL,
    statut VARCHAR(20) DEFAULT 'actif',
    date_ajout TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Ajouter des Données

**Méthode 1 : Via SQL**
```sql
INSERT INTO plaques_autorisees (plaque_number, statut) 
VALUES ('121 تونس 4909', 'actif');
```

**Méthode 2 : Via API Python**
```python
# Enregistrer un nouveau chauffeur
curl -X POST http://localhost:5000/enroll \
  -F "name=Ali Ben Saleh" \
  -F "image=@photo_ali.jpg"
```

---

## 🎯 Paramètres de Détection

### ANPR (Plaques)

```python
# anpr_module/systeme_complet_final.py
CONF_THRESHOLD = 0.25      # Confiance minimale détection
IOU_THRESHOLD = 0.2        # Suppression doublons
```

### Roues

```python
# wheels_module/systeme_complet.py
CONF_THRESHOLD = 5         # Confiance minimale Roboflow
MIN_WHEEL_SIZE = 50        # Taille minimale roue (pixels)
GROUND_MARGIN = 30         # Marge bas image (sol)
```

### Reconnaissance Faciale

```python
# face_recognition_module/recognition.py
FACE_THRESHOLD = 0.68      # Distance cosinus maximale
DETECTOR = "retinaface"    # Détecteur visage
MODEL = "ArcFace"          # Modèle embeddings
```

---

## 🚀 Lancement du Système

### Mode Production

```bash
# Terminal 1 : Module reconnaissance faciale
cd face_recognition_module
python main.py

# Terminal 2 : Système complet (ANPR + Roues)
cd anpr_module
python systeme_complet_final.py
```

### Mode Test (sans matériel)

```bash
# Tester chaque module individuellement
# avec les scripts de test intégrés dans chaque module
```

---

## ⚠️ Dépannage

### Erreur : "Could not connect to PostgreSQL"

```bash
# Vérifier service PostgreSQL
sudo systemctl status postgresql  # Linux
# ou Services Windows → postgresql-x64-XX

# Tester connexion
psql -U postgres -h localhost
```

### Erreur : "Camera not accessible"

```bash
# Tester URL caméra
curl http://192.168.X.X:8080/shot.jpg --output test.jpg

# Vérifier firewall
# Windows : Autoriser port 8080 entrant
```

### Erreur : "ESP32 not found on COM4"

```bash
# Lister ports disponibles
# Windows :
mode

# Linux :
ls /dev/ttyUSB* /dev/ttyACM*

# Installer driver CH340 si nécessaire
```

---

## 📚 Ressources

- [Documentation PostgreSQL](https://www.postgresql.org/docs/)
- [Roboflow API Docs](https://docs.roboflow.com/)
- [Ultralytics YOLO](https://docs.ultralytics.com/)
- [DeepFace Documentation](https://github.com/serengil/deepface)
- [ESP32 Arduino Core](https://docs.espressif.com/projects/arduino-esp32/)
