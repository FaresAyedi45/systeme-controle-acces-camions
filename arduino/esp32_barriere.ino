/*
 * CALIBRATION Load Cell
 * Permet de trouver le facteur d'échelle pour convertir valeurs brutes en grammes
 */

#include "HX711.h"

const int DT_PIN = 4;
const int SCK_PIN = 2;

HX711 scale;

void setup() {
  Serial.begin(115200);
  delay(1000);
  
  Serial.println("\n=========================================");
  Serial.println("    CALIBRATION LOAD CELL");
  Serial.println("=========================================\n");
  
  scale.begin(DT_PIN, SCK_PIN);
  
  delay(1000);  // Délai plus long
  
  if (!scale.is_ready()) {
    Serial.println("❌ HX711 non detecte!");
    Serial.println("Verifier branchements DT et SCK");
    while(1);
  }
  
  Serial.println("✅ HX711 pret!\n");
  
  delay(500);
  
  // Étape 1: TARE (mise à zéro)
  Serial.println("ETAPE 1: MISE A ZERO");
  Serial.println("➤ Enlevez TOUT de la load cell");
  Serial.println("➤ Tapez 't' puis ENTREE quand pret\n");
  
  waitForCommand('t');
  
  Serial.println("Tare en cours...");
  scale.set_scale();
  scale.tare();
  
  long zero_value = scale.read_average(10);
  Serial.print("✅ Valeur ZERO: ");
  Serial.println(zero_value);
  Serial.println("✅ Tare effectuee!\n");
  
  delay(2000);
  
  // Étape 2: CALIBRATION avec poids connu
  Serial.println("ETAPE 2: CALIBRATION");
  Serial.println("➤ Mettez un poids CONNU sur la load cell");
  Serial.println("➤ (Ex: boite de 100g, telephone 200g, etc.)");
  Serial.println("➤ Tapez 'c' puis ENTREE quand poids pose\n");
  
  waitForCommand('c');
  
  Serial.println("\nCombien de GRAMMES avez-vous pose?");
  Serial.println("(Tapez le nombre puis ENTREE)");
  
  float known_weight = waitForNumber();
  Serial.print("Poids saisi: ");
  Serial.print(known_weight);
  Serial.println(" grammes\n");
  
  Serial.println("Lecture valeur avec poids...");
  long reading_with_weight = scale.get_units(10);
  
  Serial.print("Valeur lue: ");
  Serial.println(reading_with_weight);
  
  // Calculer facteur d'échelle
  float calibration_factor = reading_with_weight / known_weight;
  
  Serial.println("\n=========================================");
  Serial.println("✅ CALIBRATION TERMINEE!");
  Serial.println("=========================================");
  Serial.print("FACTEUR D'ECHELLE: ");
  Serial.println(calibration_factor, 2);
  Serial.println("\n⚠️  NOTEZ CE NOMBRE! Vous en aurez besoin.\n");
  
  // Appliquer calibration
  scale.set_scale(calibration_factor);
  
  Serial.println("Test avec calibration appliquee:");
  Serial.println("(Enlevez et remettez le poids pour tester)\n");
}

void loop() {
  if (scale.is_ready()) {
    float weight = scale.get_units(5);
    
    Serial.print("Poids: ");
    Serial.print(abs(weight), 1);  // abs() pour avoir valeur positive
    Serial.println(" g");
    
    delay(1000);
  }
}

void waitForCommand(char cmd) {
  while (true) {
    if (Serial.available() > 0) {
      char c = Serial.read();
      if (c == cmd || c == toupper(cmd)) {
        // Vider buffer
        while(Serial.available()) Serial.read();
        return;
      }
    }
    delay(100);
  }
}

float waitForNumber() {
  String input = "";
  
  while (true) {
    if (Serial.available() > 0) {
      char c = Serial.read();
      
      if (c == '\n' || c == '\r') {
        if (input.length() > 0) {
          return input.toFloat();
        }
      } else if (isDigit(c) || c == '.') {
        input += c;
        Serial.print(c);  // Echo
      }
    }
    delay(10);
  }
}
