import os
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, Header, HTTPException, Depends, Request, WebSocket
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from recognition import identify_driver, enroll_driver, revoke_driver
from database import SessionLocal, Driver
import shutil, uuid
import json

load_dotenv()
API_KEY = os.getenv("API_KEY")

templates = Jinja2Templates(directory="templates")

def verify_api_key(x_api_key: str = Header(...)):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Cle API invalide")

app = FastAPI(title="Driver Recognition API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def dashboard(request: Request):
    return templates.TemplateResponse(request, "index.html", {"api_key": API_KEY})

@app.post("/identify")
async def identify(file: UploadFile = File(...)):
    os.makedirs("temp", exist_ok=True)
    temp_path = f"temp/{uuid.uuid4()}.jpg"
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    result = identify_driver(temp_path)
    os.remove(temp_path)
    return JSONResponse(result)

@app.post("/enroll/{driver_name}", dependencies=[Depends(verify_api_key)])
async def enroll(driver_name: str, file: UploadFile = File(...)):
    os.makedirs("temp", exist_ok=True)
    temp_path = f"temp/{uuid.uuid4()}.jpg"
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    result = enroll_driver(driver_name, temp_path)
    os.remove(temp_path)
    return JSONResponse(result)

@app.delete("/revoke/{driver_name}", dependencies=[Depends(verify_api_key)])
async def revoke(driver_name: str):
    result = revoke_driver(driver_name)
    return JSONResponse(result)

@app.get("/drivers", dependencies=[Depends(verify_api_key)])
async def list_drivers():
    db = SessionLocal()
    drivers = db.query(Driver).all()
    db.close()
    return {"drivers": [{"id": d.id, "name": d.name, "authorized": d.authorized} for d in drivers]}

# ═══════════════════════════════════════════════════════════════
#  WEBSOCKET TEMPS RÉEL - VERSION FINALE AVEC THREADING
# ═══════════════════════════════════════════════════════════════

@app.websocket("/ws/realtime")
async def websocket_realtime(websocket: WebSocket):
    await websocket.accept()
    print("[WebSocket] Client connecté")
    
    try:
        from realtime_websocket_final import run_websocket_recognition
        await run_websocket_recognition(websocket)
    except Exception as e:
        print(f"[WebSocket] Erreur: {e}")
        import traceback
        traceback.print_exc()
