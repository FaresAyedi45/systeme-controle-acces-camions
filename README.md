# 🚛 Système Intelligent de Contrôle d'Accès pour Camions en Zones Industrielles

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![YOLOv8](https://img.shields.io/badge/YOLO-v8-00FFFF.svg)](https://github.com/ultralytics/ultralytics)
[![License](https://img.shields.io/badge/License-Academic-green.svg)](LICENSE)

**Projet Académique** - Système automatisé de contrôle d'accès multi-critères pour camions industriels

---

## 📋 Résumé

Système complet de contrôle d'accès pour camions combinant:

✅ **Reconnaissance faciale** (DeepFace + ArcFace) → Identification chauffeur  
✅ **Lecture automatique plaques** (YOLOv8 + OCR) → Vérification immatriculation  
✅ **Détection roues** (YOLO) → Validation configuration véhicule  
✅ **Barrière automatique** (ESP32 + servo) → Accès contrôlé  
✅ **Génération reçus** (PDF) → Traçabilité  

**Workflow:** Authentification multi-niveaux (chauffeur + plaque + roues) → Décision accès → Génération reçu

---

## 🎥 Démonstration

Le système a été testé avec succès sur un prototype matériel complet intégrant reconnaissance faciale, détection plaques, validation roues et barrière automatique.

### 📸 Captures d'écran

| Module | Aperçu |
|--------|--------|
| **Base de données** | ![Database](demo/screenshots/database_drivers.png) |
| **ANPR - Détection plaque** | ![ANPR](demo/screenshots/anpr_detection.png) |
| **Test prototype réel** | ![Prototype](demo/screenshots/test_reel_prototype.png) |
| **Détection roues camion** | ![Wheels](demo/screenshots/wheels_detection.png) |

**Résultats :**
- ✅ Reconnaissance faciale : 4 chauffeurs (ahmed, ryan, lando, stapp)
- ✅ ANPR plaques tunisiennes : 91-99% confiance
- ✅ Validation roues : Détection + filtrage géométrique
- ✅ Barrière ESP32 : Servo-moteur fonctionnel

---

## 🏗️ Architecture Système

```
┌─────────────┐
│   Camion    │
└──────┬──────┘
       ↓
┌─────────────────────────────────┐
│  MODULE 1: Reconnaissance Faciale│
│  DeepFace + ArcFace              │
└──────┬──────────────────────────┘
       ↓ ✅ Chauffeur OK?
┌─────────────────────────────────┐
│  MODULE 2: Lecture Plaque (ANPR) │
│  YOLOv8 + OCR.space              │
└──────┬──────────────────────────┘
       ↓ ✅ Plaque autorisée?
┌─────────────────────────────────┐
│  MODULE 3: Détection Roues       │
│  YOLO Roboflow                   │
└──────┬──────────────────────────┘
       ↓ ✅ Roues OK?
┌─────────────────────────────────┐
│  MODULE 4: Barrière ESP32        │
│  Servo-moteur                    │
└──────┬──────────────────────────┘
       ↓
┌─────────────────────────────────┐
│  MODULE 5: Génération Reçu PDF   │
│  ReportLab                       │
└─────────────────────────────────┘
```

---

## 🛠️ Technologies

| Domaine | Technologies |
|---------|--------------|
| **IA/ML** | YOLOv8, DeepFace (ArcFace), Roboflow, OCR.space |
| **Backend** | Python 3.10, FastAPI, PostgreSQL |
| **Hardware** | ESP32, Arduino, Servo-moteur, Caméra IP |
| **Traitement** | OpenCV, Ultralytics, ReportLab |

---

## 📂 Structure du Projet

```
systeme-controle-acces-camions/
│
├── README.md                           # Ce fichier
├── .gitignore                          # Fichiers exclus
│
├── anpr_module/                        # Module ANPR (plaques)
│   ├── systeme_complet_final.py        # Script principal
│   ├── requirements.txt
│   └── README.md                       # Installation
│
├── face_recognition_module/            # Module reconnaissance faciale
│   ├── main.py                         # API FastAPI
│   ├── recognition.py                  # Logique DeepFace
│   ├── database.py                     # PostgreSQL
│   ├── requirements.txt
│   └── README.md
│
├── wheels_module/                      # Module roues
│   ├── systeme_complet.py
│   ├── requirements.txt
│   └── README.md
│
├── arduino/                            # Code ESP32
│   └── esp32_systeme_complet.ino
│
├── SQL/                                # Base de données
│   └── create_database.sql
│
├── docs/                               # Documentation
│   ├── CONFIG.md                       # Guide configuration
│   └── INSTALLATION.md                 # Guide installation
│
└── demo/                               # Démonstration
    └── screenshots/                    # Captures d'écran tests
```

---

## 🚀 Installation Rapide

### Prérequis
- Python 3.10+
- PostgreSQL 12+
- Arduino IDE (pour ESP32)
- Caméra IP ou webcam

### 1. Cloner le repo
```bash
git clone https://github.com/votre-username/systeme-controle-acces-camions.git
cd systeme-controle-acces-camions
```

### 2. Installer dépendances Python
```bash
# Module ANPR
cd anpr_module
pip install -r requirements.txt

# Module reconnaissance faciale
cd ../face_recognition_module
pip install -r requirements.txt
```

### 3. Configurer PostgreSQL
```bash
psql -U postgres -f SQL/create_database.sql
```

### 4. Configurer l'environnement
```bash
# Copier le template
cp .env.example .env

# Éditer avec vos valeurs (API keys, DB password, etc.)
nano .env
```

Voir [`docs/CONFIG.md`](docs/CONFIG.md) pour obtenir les clés API nécessaires.

### 5. Lancer le système
```bash
cd anpr_module
python systeme_complet_final.py
```

**Documentation complète:** [`docs/INSTALLATION.md`](docs/INSTALLATION.md)

---

## 📊 Performances Mesurées

| Module | Temps | Précision |
|--------|-------|-----------|
| Reconnaissance faciale | 2-3s | 95%+ |
| Détection plaque (YOLO) | 1-2s | 99.1% mAP |
| OCR plaque | 10-15s | 85-95% |
| Détection roues | 1-2s | 90-95% |
| **Workflow complet** | **~30-40s** | - |

---

## 🎯 Fonctionnalités Principales

### Module Reconnaissance Faciale
- ✅ API REST complète (FastAPI)
- ✅ Dashboard web responsive
- ✅ Anti-spoof FFT RGB
- ✅ Cache embeddings (performance)
- ✅ Base PostgreSQL

### Module ANPR (Plaques)
- ✅ YOLOv8 custom (99.1% mAP)
- ✅ OCR multilingue (arabe/français)
- ✅ Format tunisien: `XX تونس YYYY`
- ✅ Vérification base temps réel

### Module Roues
- ✅ Détection roues grounded
- ✅ Validation paires
- ✅ 2 classes: LOWERED/RAISED

### Barrière ESP32
- ✅ Communication série Python ↔ ESP32
- ✅ Servo-moteur 5V
- ✅ Capteur FC-51 (optionnel)

### Génération Reçus
- ✅ PDF automatique
- ✅ Support texte arabe RTL
- ✅ Code-barres unique
- ✅ Toutes données transaction

---

## 🔐 Sécurité

- ✅ **Anti-spoof FFT RGB** (détection photo/écran)
- ✅ **Embeddings chiffrés** (pas de photos en base)
- ✅ **Whitelist plaques** (base PostgreSQL)
- ✅ **Clés API** dans `.env` (non versionnées)
- ✅ **Logs horodatés** toutes transactions

---

## 📚 Documentation

| Document | Description |
|----------|-------------|
| [`docs/INSTALLATION.md`](docs/INSTALLATION.md) | Guide installation complet |
| [`docs/CONFIG.md`](docs/CONFIG.md) | Configuration système détaillée |

---

## ⚠️ Limitations Connues

1. **OCR externe:** Dépend API OCR.space (internet requis)
2. **Mono-caméra:** Rotation manuelle entre modules (~30s perdu)
3. **Éclairage:** Performance réduite en faible luminosité

---

## 🚀 Améliorations Futures

- [ ] OCR local (PaddleOCR) → éliminer dépendance API
- [ ] Multi-caméras (3 fixes) → supprimer rotation
- [ ] Dashboard unifié → monitoring centralisé
- [ ] Mode nuit (infrarouge)
- [ ] Mobile app (Android/iOS)

---

## 👨‍💻 Auteurs

**Selim Ghouaiel & Afrse Ayedi**  
École Nationale d'Électronique et des Télécommunications de Sfax  
Année Académique: 2024-2025

---

## 📄 Licence

Projet académique - Usage éducatif et démonstration uniquement

---

## 🙏 Remerciements

- Communauté open-source (Ultralytics, DeepFace, Roboflow)
- Encadrement académique ENETCOM Sfax

---

**⭐ Si ce projet vous intéresse, n'hésitez pas à le star!**
