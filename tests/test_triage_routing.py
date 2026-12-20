import copy
import json
from pathlib import Path
from backend.triage_engine import evaluate_triage
from backend.router_engine import evaluate_hospital_candidates

HOSPITALS_PATH = Path(__file__).resolve().parent.parent / "backend" / "hospitals_nh16.json"
with open(HOSPITALS_PATH, "r", encoding="utf-8") as fh:
    BASE_HOSPITALS = json.load(fh)


def test_panic_skip_uses_conservative_red_default():
    res = evaluate_triage(skipped_in_panic=True)
    assert res["tier"] == "RED"
    assert "ct_scan" in res["required_capabilities"]
    assert "icu" in res["required_capabilities"]


def test_red_head_trauma_skips_closer_rural_chc():
    # NH-16 Pitapalli/Jatni crash: Jatni CHC is closer, but lacks CT/ICU/Blood Bank
    hospitals = copy.deepcopy(BASE_HOSPITALS)
    routing = evaluate_hospital_candidates(
        crash_lat=20.1950,
        crash_lon=85.7020,
        tier="RED",
        hospitals=hospitals,
    )
    rec = routing["recommended"]
    assert rec["capabilities"]["ct_scan"] is True
    assert rec["capabilities"]["icu"] is True
    assert rec["capabilities"]["blood_bank"] is True
    assert routing["nearest_skipped"] is not None
    assert routing["nearest_skipped"]["id"] == "HOSP-CHC-JATNI"
    assert routing["transfer_saved_min"] > 30.0


def test_er_divert_status_reroutes_to_next_trauma_centre():
    hospitals = copy.deepcopy(BASE_HOSPITALS)
    for h in hospitals:
        if h["id"] == "HOSP-AIIMS-BBSR":
            h["load_status"] = "DIVERT"  # +45 min buffer

    routing = evaluate_hospital_candidates(
        crash_lat=20.1950,
        crash_lon=85.7020,
        tier="RED",
        hospitals=hospitals,
    )
    assert routing["recommended"]["id"] != "HOSP-AIIMS-BBSR"
    assert routing["recommended"]["capabilities"]["ct_scan"] is True