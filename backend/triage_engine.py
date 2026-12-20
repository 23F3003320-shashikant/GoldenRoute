from datetime import datetime, timezone
import uuid


REQUIRED_CAPABILITIES = {
    "RED": ["ct_scan", "icu", "blood_bank"],
    "AMBER": ["emergency_24x7", "xray_ortho"],
    "GREEN": [],
}

LOAD_BUFFERS_MIN = {
    "GREEN": 0.0,
    "BUSY": 10.0,
    "DIVERT": 45.0,
}

SECONDARY_TRANSFER_PENALTY_MIN = 60.0


def evaluate_triage(
    unconscious: bool = False,
    heavy_bleeding: bool = False,
    head_neck_chest: bool = False,
    breathing_trouble: bool = False,
    deep_wound_or_fracture: bool = False,
    skipped_in_panic: bool = False,
) -> dict:
    """
    Deterministic Golden Hour trauma triage with conservative safety bias.
    """
    symptoms = []
    if unconscious:
        symptoms.append("Unconscious / Unresponsive")
    if heavy_bleeding:
        symptoms.append("Active Heavy Bleeding")
    if head_neck_chest:
        symptoms.append("Suspected Head / Neck / Chest Trauma")
    if breathing_trouble:
        symptoms.append("Severe Breathing Distress")
    if deep_wound_or_fracture:
        symptoms.append("Suspected Fracture / Deep Wound")

    if skipped_in_panic:
        tier = "RED"
        reason = "Conservative Safety Default: Triage skipped under panic; routing to Trauma Centre to avoid fatal under-triage."
        symptoms = ["Triage Skipped (Conservative RED Protocol)"]
    elif unconscious or heavy_bleeding or head_neck_chest or breathing_trouble:
        tier = "RED"
        reason = "Critical life-threatening trauma indicators detected; definitive CT, ICU, and Blood Bank required."
    elif deep_wound_or_fracture:
        tier = "AMBER"
        reason = "Moderate trauma detected; 24x7 emergency surgical and X-ray/orthopaedic facility required."
    else:
        tier = "GREEN"
        reason = "Victim conscious with normal breathing and no severe trauma flags; nearest verified medical facility sufficient."

    first_aid = _build_first_aid_steps(
        unconscious=unconscious,
        heavy_bleeding=heavy_bleeding,
        head_neck_chest=head_neck_chest,
        breathing_trouble=breathing_trouble,
    )

    er_prep_checklist = []
    if tier == "RED":
        er_prep_checklist.append("ACTIVATE TRAUMA BAY & STRETCHER AT GATE")
        if head_neck_chest or unconscious or skipped_in_panic:
            er_prep_checklist.append("KEEP CT SCAN & NEURO TEAM ON STANDBY")
        if heavy_bleeding or skipped_in_panic:
            er_prep_checklist.append("PRE-ALERT BLOOD BANK (O-NEG / CROSSMATCH)")
        if breathing_trouble or unconscious:
            er_prep_checklist.append("PREPARE AIRWAY / INTUBATION & ICU VENTILATOR")
    elif tier == "AMBER":
        er_prep_checklist = [
            "KEEP EMERGENCY TRAUMA BED & X-RAY READY",
            "ALERT ON-CALL ORTHOPAEDIC / SURGICAL OFFICER",
        ]
    else:
        er_prep_checklist = ["PREPARE MINOR INJURY DRESSING & OBSERVATION BAY"]

    return {
        "tier": tier,
        "reason": reason,
        "symptoms": symptoms,
        "required_capabilities": REQUIRED_CAPABILITIES[tier],
        "first_aid_steps": first_aid,
        "er_prep_checklist": er_prep_checklist,
    }


def _build_first_aid_steps(
    unconscious: bool,
    heavy_bleeding: bool,
    head_neck_chest: bool,
    breathing_trouble: bool,
) -> list[str]:
    steps = [
        "Ensure scene safety: switch on hazard lights and move traffic away from the victim.",
    ]
    if head_neck_chest or unconscious:
        steps.append("DO NOT twist or lift the neck/spine. Keep head aligned gently; do not force water into the mouth.")
    if heavy_bleeding:
        steps.append("Apply firm, continuous direct pressure on the bleeding wound using a clean cloth or bandage.")
    if breathing_trouble:
        steps.append("Loosen tight clothing around neck/chest and keep the airway clear of blood or debris.")
    if unconscious and not head_neck_chest:
        steps.append("If breathing normally without suspected spine injury, gently place in the side recovery position.")
    if len(steps) == 1:
        steps.append("Keep the victim calm, shaded, and seated until 108 ambulance or hospital transport arrives.")
    return steps


def generate_good_samaritan_receipt(lat: float, lon: float, tier: str, hospital_name: str) -> dict:
    incident_id = f"GR-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    return {
        "incident_id": incident_id,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "law_reference": "Motor Vehicles (Amendment) Act, 2019 — Section 134A & MoRTH Schemes",
        "protections": [
            "No civil or criminal liability for assisting an accident victim in good faith.",
            "Hospitals and police cannot force you to pay registration fees, deposit money, or stay back.",
            "Official timestamped digital handover receipt for MoRTH Rah-Veer acknowledgement.",
        ],
        "govt_financial_aid": [
            {
                "title": "Cashless Treatment (Up to ₹1.5 Lakh)",
                "badge": "Victim Cover",
                "detail": "MoRTH Cashless Treatment Scheme (MV Act Sec 162): Accident ke 7 din tak designated hospitals mein ₹1.5 Lakh tak free cashless ilaaj.",
            },
            {
                "title": "Rah-Veer Good Samaritan Award (₹25,000)",
                "badge": "Helper Reward",
                "detail": "Golden Hour mein serious victim ko hospital pahunchane wale madadgaar ko MoRTH ki taraf se ₹25,000 cash reward + certificate.",
            },
            {
                "title": "Hit-and-Run Relief (₹50,000 – ₹2 Lakh)",
                "badge": "Emergency Aid",
                "detail": "MV Act Sec 161: Hit-and-run case mein grievous injury par ₹50,000 aur death par ₹2 Lakh tak government compensation.",
            },
        ],
        "gps": f"{lat:.5f}, {lon:.5f}",
        "triage_tier": tier,
        "destination_hospital": hospital_name,
    }