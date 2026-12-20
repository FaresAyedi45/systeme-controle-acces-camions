-- ============================================
-- SCRIPT SQL - CRÉATION BASE DE DONNÉES
-- Projet: Contrôle d'accès camions
-- ============================================

-- 1. CRÉER LA BASE (exécuter depuis postgres ou pgAdmin)
CREATE DATABASE face_recognition_db;

-- 2. SE CONNECTER À face_recognition_db PUIS EXÉCUTER CE QUI SUIT:

-- ============================================
-- TABLE: drivers (reconnaissance faciale)
-- ============================================
CREATE TABLE drivers (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    embedding TEXT NOT NULL,  -- JSON string des embeddings ArcFace
    authorized BOOLEAN DEFAULT TRUE
);

-- ============================================
-- TABLE: plaques_autorisees (ANPR)
-- ============================================
CREATE TABLE plaques_autorisees (
    id SERIAL PRIMARY KEY,
    plaque_number VARCHAR(50) UNIQUE NOT NULL,
    statut VARCHAR(20) DEFAULT 'actif',
    date_ajout TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- DONNÉES DE TEST
-- ============================================

-- Plaques autorisées (exemples tunisiens)
INSERT INTO plaques_autorisees (plaque_number, statut) VALUES 
('121 تونس 4909', 'actif'),
('156 تونس 6516', 'actif'),
('77 تونس 8769', 'actif'),
('94 تونس 3848', 'actif');

-- Note: La table drivers sera remplie via l'API /enroll
-- ou via le module de reconnaissance faciale

-- ============================================
-- VÉRIFICATIONS
-- ============================================

-- Afficher toutes les plaques
SELECT * FROM plaques_autorisees;

-- Afficher tous les chauffeurs
SELECT id, name, authorized FROM drivers;

-- Compter les enregistrements
SELECT 
    (SELECT COUNT(*) FROM drivers) as nb_chauffeurs,
    (SELECT COUNT(*) FROM plaques_autorisees) as nb_plaques;
