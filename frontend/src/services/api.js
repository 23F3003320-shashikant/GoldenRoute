export async function fetchPresets() {
  const res = await fetch("/api/presets");
  return res.json();
}

export async function fetchHospitals() {
  const res = await fetch("/api/hospitals");
  return res.json();
}

export async function computeTriageRoute(payload) {
  const res = await fetch("/api/triage-route", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || "Routing failed");
  return data;
}

export async function dispatchEmergency(payload) {
  const res = await fetch("/api/dispatch", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || "Dispatch failed");
  return data;
}

export async function acknowledgeDispatch(dispatchId) {
  const res = await fetch(`/api/dispatches/${dispatchId}/acknowledge`, {
    method: "POST",
  });
  return res.json();
}

export async function updateHospitalLoad(hospitalId, loadStatus) {
  const res = await fetch(`/api/hospitals/${hospitalId}/load`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ load_status: loadStatus }),
  });
  return res.json();
}

export function createERWebSocket(onMessage, onStatusChange) {
  const proto = window.location.protocol === "https:" ? "wss" : "ws";
  const wsUrl = `${proto}://${window.location.host}/ws/er`;
  const ws = new WebSocket(wsUrl);

  ws.onopen = () => onStatusChange(true);
  ws.onclose = () => onStatusChange(false);
  ws.onerror = () => onStatusChange(false);
  ws.onmessage = (evt) => {
    try {
      onMessage(JSON.parse(evt.data));
    } catch {
      // Ignore malformed frames
    }
  };
  return ws;
}