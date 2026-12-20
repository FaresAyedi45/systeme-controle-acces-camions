# 👤 Module Reconnaissance Faciale

Module de reconnaissance faciale des chauffeurs avec anti-spoof.

## 🎯 Fonctionnalités

- ✅ API REST FastAPI complète
- ✅ Dashboard web responsive
- ✅ Reconnaissance temps réel
- ✅ Anti-spoof FFT RGB (détection photo/écran)
- ✅ Cache embeddings (performance <2s)
- ✅ Base PostgreSQL

## 📦 Installation

```bash
cd face_recognition_module
pip install -r requirements.txt
```

## 🗄️ Base de données

Créer la base depuis le dossier racine:
```bash
psql -U postgres -f ../SQL/create_database.sql
```

## ⚙️ Configuration

Créer fichier `.env`:
```env
API_KEY=votre_cle_api
DB_USER=postgres
DB_PASSWORD=votre_password
DB_HOST=localhost
DB_NAME=face_recognition_db
```

## 🚀 Utilisation

### Lancer l'API + Dashboard:
```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

Dashboard: http://localhost:8000

### Reconnaissance temps réel (terminal):
```bash
python realtime_recognition.py
```

## 📡 API Endpoints

### Identifier un chauffeur:
```bash
POST /identify
Content-Type: multipart/form-data
Body: file (image)

Response:
{
  "status": "authorized",
  "driver": "NomChauffeur",
  "confidence": 0.92
}
```

### Enregistrer nouveau chauffeur:
```bash
POST /enroll/{driver_name}
Headers: X-API-Key: votre_cle
Body: file (image)
```

### Lister chauffeurs:
```bash
GET /drivers
Headers: X-API-Key: votre_cle
```

## 🔐 Sécurité

- **Anti-spoof FFT RGB**: Détecte photos/écrans
- **Embeddings ArcFace 512D**: Pas de photos en base
- **Seuil similarité**: 0.4 (ajustable)

## 📊 Performances

- **Temps reconnaissance**: 2-3s
- **Précision**: 95%+
- **Distance caméra**: 0.5-2m

## 🐛 Résolution problèmes

**Erreur: "Module deepface not found"**
```bash
pip install deepface
```

**Faible précision:**
- Éclairage uniforme
- Visage de face
- Pas d'ombres fortes

## 📚 Documentation

Voir: [`../docs/`](../docs/)
