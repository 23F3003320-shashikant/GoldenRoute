import json
from datetime import datetime, timezone
from pathlib import Path
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.triage_engine import evaluate_triage, generate_good_samaritan_receipt
from backend.router_engine import evaluate_hospital_candidates
from backend.ws_manager import ws_manager

BASE_DIR = Path(__file__).resolve().parent.parent
HOSPITALS_FILE = Path(__file__).resolve().parent / "hospitals_nh16.json"
FRONTEND_DIST = BASE_DIR / "frontend" / "dist"

with open(HOSPITALS_FILE, "r", encoding="utf-8") as fh:
    HOSPITALS_DB: list[dict] = json.load(fh)

ACTIVE_DISPATCHES: list[dict] = []

CRASH_PRESETS = [
    {
        "id": "nh16_pitapalli",
        "label": "NH-16 Pitapalli / Jatni Rural Stretch (Jatni CHC nearby, no CT/ICU)",
        "lat": 20.1950,
        "lon": 85.7020,
    },
    {
        "id": "nh16_phulnakhara",
        "label": "NH-16 Phulnakhara Highway (Rural PHC 2 km away -> Skips to Trauma Centre)",
        "lat": 20.3820,
        "lon": 85.8890,
    },
    {
        "id": "nh16_khordha",
        "label": "NH-16 Khordha Bypass (DHH nearby: AMBER -> DHH, RED -> AIIMS)",
        "lat": 20.1780,
        "lon": 85.6450,
    },
]

app = FastAPI(title="GoldenRoute API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class TriageRouteRequest(BaseModel):
    lat: float
    lon: float
    unconscious: bool = False
    heavy_bleeding: bool = False
    head_neck_chest: bool = False
    breathing_trouble: bool = False
    deep_wound_or_fracture: bool = False
    skipped_in_panic: bool = False


class DispatchRequest(TriageRouteRequest):
    caller_note: str = Field(default="Highway bystander / 108 responder")


class LoadStatusUpdate(BaseModel):
    load_status: str = Field(pattern="^(GREEN|BUSY|DIVERT)$")


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "GoldenRoute", "hospitals_loaded": len(HOSPITALS_DB)}


@app.get("/api/presets")
def get_presets():
    return CRASH_PRESETS


@app.get("/api/hospitals")
def list_hospitals():
    return HOSPITALS_DB


@app.get("/api/dispatches")
def list_dispatches():
    return ACTIVE_DISPATCHES


@app.post("/api/triage-route")
def triage_and_route(req: TriageRouteRequest):
    triage = evaluate_triage(
        unconscious=req.unconscious,
        heavy_bleeding=req.heavy_bleeding,
        head_neck_chest=req.head_neck_chest,
        breathing_trouble=req.breathing_trouble,
        deep_wound_or_fracture=req.deep_wound_or_fracture,
        skipped_in_panic=req.skipped_in_panic,
    )
    routing = evaluate_hospital_candidates(
        crash_lat=req.lat,
        crash_lon=req.lon,
        tier=triage["tier"],
        hospitals=HOSPITALS_DB,
    )
    receipt = generate_good_samaritan_receipt(
        lat=req.lat,
        lon=req.lon,
        tier=triage["tier"],
        hospital_name=routing["recommended"]["name"],
    )
    sms_body = (
        f"GOLDENROUTE 108 SOS | TIER:{triage['tier']} | "
        f"GPS:{req.lat:.5f},{req.lon:.5f} | "
        f"TARGET:{routing['recommended']['name']} (ETA {routing['recommended']['drive_time_min']}m)"
    )
    return {
        "crash": {"lat": req.lat, "lon": req.lon},
        "triage": triage,
        "routing": routing,
        "good_samaritan_receipt": receipt,
        "offline_sms_payload": sms_body,
    }


@app.post("/api/dispatch")
async def dispatch_to_er(req: DispatchRequest):
    result = triage_and_route(req)
    rec = result["routing"]["recommended"]
    skipped = result["routing"]["nearest_skipped"]

    dispatch_record = {
        "dispatch_id": result["good_samaritan_receipt"]["incident_id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "EN_ROUTE",
        "hospital_id": rec["id"],
        "hospital_name": rec["name"],
        "tier": result["triage"]["tier"],
        "eta_min": rec["drive_time_min"],
        "distance_km": rec["distance_km"],
        "symptoms": result["triage"]["symptoms"],
        "er_prep_checklist": result["triage"]["er_prep_checklist"],
        "crash": result["crash"],
        "caller_note": req.caller_note,
        "skipped_clinic_name": skipped["name"] if skipped else None,
        "transfer_saved_min": result["routing"]["transfer_saved_min"],
    }
    ACTIVE_DISPATCHES.insert(0, dispatch_record)

    await ws_manager.broadcast({"event": "NEW_DISPATCH", "dispatch": dispatch_record})
    return {**result, "dispatch": dispatch_record}


@app.post("/api/dispatches/{dispatch_id}/acknowledge")
async def acknowledge_dispatch(dispatch_id: str):
    for d in ACTIVE_DISPATCHES:
        if d["dispatch_id"] == dispatch_id:
            d["status"] = "ER_BAY_READY"
            await ws_manager.broadcast({"event": "DISPATCH_ACK", "dispatch": d})
            return d
    raise HTTPException(status_code=404, detail="Dispatch ID not found")


@app.patch("/api/hospitals/{hospital_id}/load")
async def update_hospital_load(hospital_id: str, payload: LoadStatusUpdate):
    for hosp in HOSPITALS_DB:
        if hosp["id"] == hospital_id:
            hosp["load_status"] = payload.load_status
            await ws_manager.broadcast({
                "event": "HOSPITAL_LOAD_UPDATED",
                "hospital_id": hospital_id,
                "load_status": payload.load_status,
                "hospitals": HOSPITALS_DB,
            })
            return hosp
    raise HTTPException(status_code=404, detail="Hospital not found")


@app.websocket("/ws/er")
async def er_websocket(websocket: WebSocket):
    await ws_manager.connect(websocket)
    await websocket.send_json({
        "event": "INIT_STATE",
        "dispatches": ACTIVE_DISPATCHES,
        "hospitals": HOSPITALS_DB,
    })
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)


if FRONTEND_DIST.exists() and (FRONTEND_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/")
    def serve_spa():
        return FileResponse(FRONTEND_DIST / "index.html")