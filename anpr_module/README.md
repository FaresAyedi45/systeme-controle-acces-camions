# 📋 Module ANPR - Lecture Automatique de Plaques

Module de détection et reconnaissance automatique de plaques d'immatriculation tunisiennes.

## 🎯 Fonctionnalités

- ✅ Détection ROI plaque (YOLOv8 custom - 99.1% mAP)
- ✅ OCR multilingue arabe/français (OCR.space API)
- ✅ Support format tunisien: `XX تونس YYYY`
- ✅ Vérification base PostgreSQL
- ✅ Workflow complet: détection → OCR → validation

## 📦 Installation

```bash
cd anpr_module
pip install -r requirements.txt
```

## 🤖 Télécharger le modèle YOLO

Le modèle `best.pt` (6 MB) est disponible sur Google Drive:  
👉 Voir [`../demo/modeles_link.txt`](../demo/modeles_link.txt)

Placer le fichier téléchargé dans: `anpr_module/best.pt`

## ⚙️ Configuration

Modifier dans `systeme_complet_final.py`:

```python
# Caméra IP
CAMERA_URL = "http://192.168.X.X:8080/shot.jpg"  # Votre IP

# ESP32
ESP32_PORT = "COM4"  # Votre port

# PostgreSQL
DB_CONFIG = {
    'password': 'votre_mot_de_passe'  # Modifier
}
```

## 🚀 Utilisation

### Mode complet (workflow ANPR + Roues + Barrière):
```bash
python systeme_complet_final.py
```

### Workflow:
1. Tape "ok" quand camion positionné
2. Caméra vers plaque (5s)
3. Détection YOLO + OCR
4. Vérification base de données
5. Si OK → Suite (roues)

## 🔑 Clés API

### OCR.space (déjà configurée):
```python
OCR_API_KEY = "K85672278188957"
```

Quota gratuit: 25,000 requêtes/mois  
Si dépassé, créer nouvelle clé: https://ocr.space/ocrapi

## 📊 Performances

| Étape | Temps | Précision |
|-------|-------|-----------|
| Détection YOLO | 1-2s | 99.1% mAP |
| OCR | 10-15s | 85-95% |

## ⚠️ Dépendances

- Python 3.10+
- PostgreSQL
- Caméra IP Android (IP Webcam app)
- ESP32 (optionnel, pour barrière)
- Internet (API OCR.space)

## 🐛 Résolution problèmes

**Erreur: "Module ultralytics not found"**
```bash
pip install ultralytics
```

**Erreur: "Cannot open camera"**
- Vérifier IP Webcam lancée
- Tester URL dans navigateur
- PC et smartphone sur même WiFi

**OCR ne détecte rien:**
- Éclairage suffisant
- Distance 1-2 mètres
- Plaque propre

## 📚 Documentation

Voir documentation principale: [`../docs/`](../docs/)
