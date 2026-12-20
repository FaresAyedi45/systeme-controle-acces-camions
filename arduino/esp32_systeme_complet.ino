/*
 * SYSTÈME COMPLET CONTRÔLE ACCÈS CAMIONS - ESP32 V2 CORRIGÉ
 * 
 * Workflow:
 * 1. Capteur FC-51 détecte camion → Envoie "DETECTION_CAMION"
 * 2. Python vérifie PLAQUE + ROUES + CHAUFFEUR
 * 3. Si OK → Python envoie "OPEN"
 * 4. ESP32 ouvre IMMÉDIATEMENT la barrière
 * 5. Après 10s, ESP32 ferme automatiquement
 * 6. ESP32 active mode pesée et attend camion sur Load Cell
 * 7. Quand poids détecté → Envoie "POIDS: xxx.x"
 * 
 * Hardware:
 * - Capteur FC-51: GPIO16
 * - Servo barrière: GPIO15
 * - Load Cell HX711: DT=GPIO4, SCK=GPIO2
 */

#include <ESP32Servo.h>
#include "HX711.h"

// ==================== PINS ====================
const int SENSOR_PIN = 16;      // Capteur FC-51
const int SERVO_PIN = 15;       // Servo barrière
const int DT_PIN = 4;           // HX711 DT
const int SCK_PIN = 2;          // HX711 SCK

// ==================== OBJETS ====================
Servo myservo;
HX711 scale;

// ==================== PARAMÈTRES ====================
const float CALIBRATION_FACTOR = -125.07;  // Facteur calibration
const float POIDS_SEUIL = 50.0;            // Seuil détection camion (grammes)
const int BARRIERE_OUVERTE = 58;           // Angle ouvert
const int BARRIERE_FERMEE = 180;           // Angle fermé
const unsigned long DUREE_OUVERTURE = 10000; // 10s ouverture

// ==================== VARIABLES ====================
bool camionDetecte = false;
bool barriereOuverte = false;
bool enAttentePesee = false;
unsigned long tempsOuverture = 0;
unsigned long tempsDernierPoids = 0;

void setup() {
  Serial.begin(115200);
  delay(1000);
  
  // Capteur FC-51
  pinMode(SENSOR_PIN, INPUT);
  
  // Servo barrière
  myservo.attach(SERVO_PIN);
  myservo.write(BARRIERE_FERMEE);
  
  // Load Cell HX711
  scale.begin(DT_PIN, SCK_PIN);
  scale.set_scale(CALIBRATION_FACTOR);
  scale.tare();  // Mise à zéro
  
  Serial.println("\n========================================");
  Serial.println("  ESP32 SYSTÈME V2 - READY");
  Serial.println("========================================");
  Serial.println("Capteur: GPIO16");
  Serial.println("Servo: GPIO15");
  Serial.println("Load Cell: GPIO4 (DT), GPIO2 (SCK)");
  Serial.println("Facteur: -125.07");
  Serial.println("========================================\n");
}

void loop() {
  
  // ========== 1. DÉTECTION CAMION PAR CAPTEUR ==========
  if (!camionDetecte && digitalRead(SENSOR_PIN) == LOW) {
    camionDetecte = true;
    Serial.println("DETECTION_CAMION");
    delay(500);
  }
  
  // ========== 2. RÉCEPTION COMMANDES PYTHON ==========
  if (Serial.available()) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();
    
    // Commande OPEN - OUVRE IMMÉDIATEMENT
    if (cmd == "OPEN") {
      Serial.println("OUVERTURE_BARRIERE");
      myservo.write(BARRIERE_OUVERTE);  // ✅ Ouvre tout de suite!
      barriereOuverte = true;
      tempsOuverture = millis();  // Mémoriser temps ouverture
      Serial.println("BARRIERE_OUVERTE");
    }
    
    // Commande CLOSE (fermeture manuelle si besoin)
    else if (cmd == "CLOSE") {
      Serial.println("FERMETURE_BARRIERE");
      myservo.write(BARRIERE_FERMEE);
      barriereOuverte = false;
      camionDetecte = false;
      enAttentePesee = false;
    }
    
    // Commande RESET
    else if (cmd == "RESET") {
      camionDetecte = false;
      barriereOuverte = false;
      enAttentePesee = false;
      scale.tare();
      Serial.println("RESET_OK");
    }
  }
  
  // ========== 3. FERMETURE AUTOMATIQUE APRÈS 10s ==========
  if (barriereOuverte && (millis() - tempsOuverture >= DUREE_OUVERTURE)) {
    Serial.println("FERMETURE_AUTOMATIQUE");
    myservo.write(BARRIERE_FERMEE);
    barriereOuverte = false;
    
    // Activer mode pesée
    enAttentePesee = true;
    Serial.println("EN_ATTENTE_PESEE");
    
    // Reset tare (mise à zéro avant pesée)
    scale.tare();
    delay(100);
  }
  
  // ========== 4. PESÉE AUTOMATIQUE APRÈS FERMETURE ==========
  if (enAttentePesee && scale.is_ready()) {
    
    // Lire poids (moyenne de 5 lectures)
    float poids = abs(scale.get_units(5));
    
    // Si poids significatif détecté
    if (poids > POIDS_SEUIL) {
      
      // Envoyer poids toutes les 2s (éviter spam)
      if (millis() - tempsDernierPoids > 2000) {
        Serial.print("POIDS:");
        Serial.println(poids, 1);  // 1 décimale
        tempsDernierPoids = millis();
      }
      
    } else {
      // Camion parti (poids < seuil)
      if (tempsDernierPoids > 0) {
        Serial.println("CAMION_PARTI");
        enAttentePesee = false;
        camionDetecte = false;
        tempsDernierPoids = 0;
      }
    }
  }
  
  delay(50);  // Petit délai pour éviter surcharge CPU
}
