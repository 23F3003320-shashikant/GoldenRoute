from concurrent.futures import ThreadPoolExecutor
import math
import requests

from backend.triage_engine import (
    LOAD_BUFFERS_MIN,
    REQUIRED_CAPABILITIES,
    SECONDARY_TRANSFER_PENALTY_MIN,
)

OSRM_BASE = "https://router.project-osrm.org/route/v1/driving"


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * r * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def fetch_osrm_route(crash_lat: float, crash_lon: float, hosp_lat: float, hosp_lon: float) -> dict:
    """
    Fetches real road travel time and GeoJSON polyline from OSRM.
    Automatically falls back to deterministic road-factored Haversine if OSRM times out.
    """
    url = f"{OSRM_BASE}/{crash_lon},{crash_lat};{hosp_lon},{hosp_lat}"
    params = {"overview": "full", "geometries": "geojson"}
    try:
        resp = requests.get(url, params=params, timeout=3.5)
        resp.raise_for_status()
        data = resp.json()
        if data.get("routes"):
            route = data["routes"][0]
            coords = [[pt[1], pt[0]] for pt in route["geometry"]["coordinates"]]
            return {
                "drive_time_min": round(route["duration"] / 60.0, 1),
                "distance_km": round(route["distance"] / 1000.0, 2),
                "polyline": coords,
                "routing_source": "Live OSRM Road Network",
            }
    except Exception:
        pass

    # Deterministic fallback (1.35 rural road winding factor, 42 km/h rural avg)
    straight_km = haversine_km(crash_lat, crash_lon, hosp_lat, hosp_lon)
    road_km = round(max(0.8, straight_km * 1.35), 2)
    drive_min = round((road_km / 42.0) * 60.0, 1)
    return {
        "drive_time_min": drive_min,
        "distance_km": road_km,
        "polyline": [[crash_lat, crash_lon], [hosp_lat, hosp_lon]],
        "routing_source": "Offline Deterministic Road Fallback",
    }


def evaluate_hospital_candidates(
    crash_lat: float,
    crash_lon: float,
    tier: str,
    hospitals: list[dict],
) -> dict:
    """
    Ranks candidate hospitals by:
        T_effective(h) = T_drive(h) + P_capability(h, tier) + B_load(h)
    """
    required_tags = REQUIRED_CAPABILITIES.get(tier, [])

    # Select top 4 closest overall + top 3 closest fully capable hospitals to keep API latency < 2s
    by_dist = sorted(hospitals, key=lambda h: haversine_km(crash_lat, crash_lon, h["lat"], h["lon"]))
    capable_pool = [
        h for h in by_dist
        if all(h["capabilities"].get(tag, False) for tag in required_tags)
    ]
    selected_ids = set()
    shortlist = []
    for h in by_dist[:4] + capable_pool[:3]:
        if h["id"] not in selected_ids:
            selected_ids.add(h["id"])
            shortlist.append(h)

    def _score_one(hosp: dict) -> dict:
        route_info = fetch_osrm_route(crash_lat, crash_lon, hosp["lat"], hosp["lon"])
        missing_caps = [tag for tag in required_tags if not hosp["capabilities"].get(tag, False)]
        cap_penalty = SECONDARY_TRANSFER_PENALTY_MIN if missing_caps else 0.0
        load_status = hosp.get("load_status", "GREEN")
        load_buffer = LOAD_BUFFERS_MIN.get(load_status, 0.0)
        effective_min = round(route_info["drive_time_min"] + cap_penalty + load_buffer, 1)

        return {
            "id": hosp["id"],
            "name": hosp["name"],
            "type": hosp["type"],
            "corridor": hosp["corridor"],
            "lat": hosp["lat"],
            "lon": hosp["lon"],
            "phone": hosp["phone"],
            "capabilities": hosp["capabilities"],
            "load_status": load_status,
            "drive_time_min": route_info["drive_time_min"],
            "distance_km": route_info["distance_km"],
            "missing_capabilities": missing_caps,
            "capability_penalty_min": cap_penalty,
            "load_buffer_min": load_buffer,
            "effective_time_min": effective_min,
            "routing_source": route_info["routing_source"],
            "polyline": route_info["polyline"],
        }

    with ThreadPoolExecutor(max_workers=6) as pool:
        evaluated = list(pool.map(_score_one, shortlist))

    evaluated.sort(key=lambda x: (x["effective_time_min"], x["drive_time_min"]))
    recommended = evaluated[0]

    # Identify closer under-equipped clinics that GoldenRoute intentionally skipped
    skipped_closer = [
        c for c in evaluated[1:]
        if c["drive_time_min"] < recommended["drive_time_min"] and c["capability_penalty_min"] > 0
    ]
    skipped_closer.sort(key=lambda x: x["drive_time_min"])

    nearest_skipped = skipped_closer[0] if skipped_closer else None
    transfer_saved_min = (
        round(nearest_skipped["effective_time_min"] - recommended["effective_time_min"], 1)
        if nearest_skipped
        else 0.0
    )

    return {
        "recommended": recommended,
        "nearest_skipped": nearest_skipped,
        "skipped_closer": skipped_closer,
        "transfer_saved_min": max(0.0, transfer_saved_min),
        "candidates": evaluated,
    }