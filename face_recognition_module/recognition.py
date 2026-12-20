from deepface import DeepFace
from database import SessionLocal, Driver
from embedding_cache import load_cache
import numpy as np
import json
import os
import shutil


def enroll_driver(driver_name: str, photo_path: str) -> dict:
    try:
        embedding_obj = DeepFace.represent(
            img_path=photo_path,
            model_name="ArcFace",
            detector_backend="retinaface",
            enforce_detection=False
        )
        embedding = embedding_obj[0]["embedding"]
        db = SessionLocal()
        existing = db.query(Driver).filter(Driver.name == driver_name).first()
        if existing:
            existing.embedding = json.dumps(embedding)
        else:
            driver = Driver(
                name=driver_name,
                embedding=json.dumps(embedding),
                authorized=True
            )
            db.add(driver)
        db.commit()
        db.close()
        # Rafraichir le cache des embeddings
        load_cache()
        return {
            "status": "enrolled",
            "driver": driver_name
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }


def revoke_driver(driver_name: str) -> dict:
    db = SessionLocal()
    driver = db.query(Driver).filter(Driver.name == driver_name).first()
    if driver:
        db.delete(driver)
        db.commit()
        db.close()
        # Rafraichir le cache des embeddings
        load_cache()
        return {
            "status": "revoked",
            "driver": driver_name
        }
    db.close()
    return {
        "status": "not_found",
        "driver": driver_name
    }


def identify_driver(photo_path: str, threshold: float = 0.68) -> dict:
    try:
        embedding_obj = DeepFace.represent(
            img_path=photo_path,
            model_name="ArcFace",
            detector_backend="retinaface",
            enforce_detection=False
        )
        unknown_embedding = np.array(embedding_obj[0]["embedding"])
        db = SessionLocal()
        drivers = db.query(Driver).filter(
            Driver.authorized == True
        ).all()
        db.close()
        for driver in drivers:
            known_embedding = np.array(json.loads(driver.embedding))
            distance = 1 - np.dot(
                unknown_embedding,
                known_embedding
            ) / (
                np.linalg.norm(unknown_embedding) *
                np.linalg.norm(known_embedding)
            )
            if distance < threshold:
                return {
                    "status": "authorized",
                    "driver": driver.name,
                    "confidence": round(1 - distance, 2)
                }
        return {
            "status": "unauthorized",
            "driver": None
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }