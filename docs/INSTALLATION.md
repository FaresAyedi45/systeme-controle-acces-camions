# 📦 Guide d'Installation

## 🖥️ Prérequis Système

### Configuration Minimale

| Composant | Spécification |
|-----------|---------------|
| **OS** | Windows 10/11, Ubuntu 20.04+, macOS 11+ |
| **Python** | 3.8 - 3.10 (recommandé 3.9) |
| **RAM** | 8 GB minimum, 16 GB recommandé |
| **GPU** | Optionnel (NVIDIA avec CUDA pour accélération) |
| **Stockage** | 5 GB espace libre |

---

## 🐍 Installation Python

### Windows

```bash
# Télécharger depuis python.org
https://www.python.org/downloads/

# Vérifier installation
python --version
pip --version
```

### Linux

```bash
sudo apt update
sudo apt install python3.9 python3-pip python3-venv
```

---

## 📥 Cloner le Projet

```bash
git clone https://github.com/votre-username/systeme-controle-acces-camions.git
cd systeme-controle-acces-camions
```

---

## 🔧 Installation par Module

### 1️⃣ Module Reconnaissance Faciale

```bash
cd face_recognition_module

# Créer environnement virtuel
python -m venv venv

# Activer l'environnement
# Windows :
venv\Scripts\activate
# Linux/Mac :
source venv/bin/activate

# Installer dépendances
pip install -r requirements.txt
```

**Dépendances principales :**
- `deepface` : Reconnaissance faciale
- `sqlalchemy` : ORM base de données
- `psycopg2-binary` : Driver PostgreSQL
- `fastapi` : API REST
- `opencv-python` : Traitement image

### 2️⃣ Module ANPR (Plaques)

```bash
cd ../anpr_module

# Utiliser même venv ou créer nouveau
pip install -r requirements.txt
```

**Dépendances principales :**
- `ultralytics` : YOLO v8
- `opencv-python` : Capture caméra
- `psycopg2-binary` : Base données
- `requests` : API OCR
- `reportlab` : Génération PDF
- `arabic-reshaper` : Support arabe RTL
- `python-bidi` : Texte bidirectionnel

### 3️⃣ Module Roues

```bash
cd ../wheels_module
pip install -r requirements.txt
```

**Dépendances principales :**
- `roboflow` : API détection roues
- `opencv-python` : Traitement image
- `pyserial` : Communication ESP32
- `numpy` : Calculs matriciels

---

## 🗄️ Installation PostgreSQL

### Windows

1. **Télécharger** : [postgresql.org/download/windows](https://www.postgresql.org/download/windows/)
2. **Installer** : Suivre l'assistant (noter le mot de passe !)
3. **Vérifier** :
   ```bash
   psql --version
   ```

### Linux

```bash
sudo apt update
sudo apt install postgresql postgresql-contrib

# Démarrer service
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

### Configuration Base de Données

```bash
# Se connecter à PostgreSQL
psql -U postgres

# Créer la base
CREATE DATABASE face_recognition_db;

# Quitter
\q

# Exécuter le script de création
cd systeme-controle-acces-camions
psql -U postgres -d face_recognition_db -f SQL/create_database.sql
```

---

## 📡 Installation Arduino IDE (pour ESP32)

### Étape 1 : Télécharger Arduino IDE

- **Windows/Mac** : [arduino.cc/en/software](https://www.arduino.cc/en/software)
- **Linux** :
  ```bash
  sudo apt install arduino
  ```

### Étape 2 : Ajouter Support ESP32

1. Ouvrir Arduino IDE
2. **Fichier → Préférences**
3. URLs de gestionnaire de cartes additionnelles :
   ```
   https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
   ```
4. **Outils → Type de carte → Gestionnaire de cartes**
5. Rechercher "ESP32" → Installer "esp32 by Espressif Systems"

### Étape 3 : Installer Bibliothèques

**Outils → Gérer les bibliothèques** :
- `Servo` (inclus)
- `HX711` (si pesée)

---

## 📥 Télécharger les Modèles

### Modèle YOLO Plaques (best.pt)

**Taille** : 6.2 MB  
**Classes** : 1 (license_plate)  
**Performances** : 99.1% mAP50

**Emplacement** : `anpr_module/best.pt`

⚠️ **Note** : Le modèle n'est pas inclus dans le repository GitHub (trop lourd, exclus par .gitignore). Contacter les auteurs du projet ou entraîner votre propre modèle YOLO.

### Modèle Roues (Roboflow Cloud)

> ✅ Pas de téléchargement nécessaire  
> Le modèle est hébergé sur Roboflow (API cloud)

---

## 🔑 Configuration Variables d'Environnement

```bash
# Copier le template
cp .env.example .env

# Éditer avec vos valeurs
nano .env  # ou notepad .env sur Windows
```

**Valeurs à renseigner :**

```env
DB_PASSWORD=votre_mot_de_passe_postgresql
ROBOFLOW_API_KEY=votre_clé_api_roboflow
OCR_API_KEY=votre_clé_ocr_space
CAMERA_URL=http://192.168.X.X:8080/shot.jpg
ESP32_PORT=COM4  # ou /dev/ttyUSB0 sur Linux
```

📖 Voir [CONFIG.md](CONFIG.md) pour obtenir les clés API

---

## 🧪 Vérification Installation

### Test 1 : Python et Dépendances

```bash
# Module reconnaissance faciale
cd face_recognition_module
python -c "import deepface; import sqlalchemy; print('✅ OK')"

# Module ANPR
cd ../anpr_module
python -c "import ultralytics; import cv2; print('✅ OK')"
```

### Test 2 : PostgreSQL

```bash
psql -U postgres -d face_recognition_db -c "SELECT COUNT(*) FROM plaques_autorisees;"
```

**Résultat attendu** : `4` (plaques de test)

### Test 3 : Caméra IP

```bash
# Tester accès caméra (remplacer IP)
curl http://192.168.X.X:8080/shot.jpg --output test_camera.jpg

# Vérifier image créée
ls -lh test_camera.jpg
```

### Test 4 : ESP32

1. Connecter ESP32 via USB
2. Ouvrir `arduino/esp32_systeme_complet.ino`
3. **Outils → Port** : Sélectionner COM4 (ou /dev/ttyUSB0)
4. **Téléverser** ➡️
5. **Outils → Moniteur série** (115200 baud)

**Sortie attendue** :
```
ESP32 Système Complet - Barrière + Capteur
Capteur: 0 (aucun camion)
```

---

## 🚀 Premier Lancement

### Mode Test (sans matériel)

```bash
# Tester les modules individuellement
# Utiliser les scripts de test intégrés dans chaque module
# ou créer vos propres scripts de test
```

### Mode Production (avec matériel)

```bash
# 1. Vérifier matériel connecté
# - Caméra IP accessible
# - ESP32 branché
# - PostgreSQL démarré

# 2. Lancer système complet
cd anpr_module
python systeme_complet_final.py
```

**Console attendue** :
```
══════════════════════════════════════════════════════════
🚛 SYSTÈME COMPLET V2 - AVEC PESÉE ET GÉNÉRATION PDF
══════════════════════════════════════════════════════════
✅ YOLO plaques chargé
✅ Roboflow roues chargé
✅ ESP32 connecté sur COM4
✅ Connexion PostgreSQL OK

🛡️ EN ATTENTE DÉTECTION CAMION...
```

---

## ⚠️ Problèmes Fréquents

### ❌ `ModuleNotFoundError: No module named 'cv2'`

```bash
pip install opencv-python
```

### ❌ `psycopg2.OperationalError: could not connect`

```bash
# Vérifier service PostgreSQL
sudo systemctl status postgresql  # Linux
# ou Gestionnaire Services Windows

# Réinitialiser mot de passe
sudo -u postgres psql
ALTER USER postgres PASSWORD 'nouveau_mdp';
```

### ❌ `serial.serialutil.SerialException: could not open port`

```bash
# Windows : Vérifier Gestionnaire de périphériques
# COM4 doit apparaître dans "Ports (COM et LPT)"

# Linux : Ajouter permissions
sudo usermod -a -G dialout $USER
# Redémarrer session
```

### ❌ `RuntimeError: CUDA not available`

> ℹ️ Normal si pas de GPU NVIDIA  
> Le système fonctionne sur CPU (plus lent)

Pour activer GPU :
```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
```

---

## 📚 Prochaines Étapes

1. ✅ Installation terminée
2. 📖 Lire [CONFIG.md](CONFIG.md) pour configuration détaillée
3. 🎯 Consulter [README.md](../README.md) pour l'architecture
4. 🧪 Tester chaque module indépendamment
5. 🚀 Lancer le système complet
