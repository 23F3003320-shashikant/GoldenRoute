# GoldenRoute

**Pure-software Golden Hour Trauma Triage, Capability-Matched Hospital Routing, and Live Pre-Arrival ER Handshake** (Team CodeTrial — Theme 3: Emergency Care After Crashes, IIT Madras Road Safety Innovation Challenge & Hackathon 2027).

GoldenRoute minimises **Total Time to Definitive Care** instead of routing to the nearest under-equipped clinic, preventing the 45–90 minute secondary transfer delay ("Hospital Ping-Pong").

## Deterministic Routing Formula
For every candidate hospital $h$:
$$T_{\text{effective}}(h) = T_{\text{drive}}(h) + P_{\text{capability}}(h, \text{tier}) + B_{\text{load}}(h)$$
- **$T_{\text{drive}}(h)$**: Real road travel time from OSRM (with deterministic rural road-factored fallback if offline).
- **$P_{\text{capability}}(h, \text{tier})$**: $+60\text{ min}$ secondary-transfer penalty if the facility lacks mandatory trauma tags (`ct_scan`, `icu`, `blood_bank` for RED; `emergency_24x7`, `xray_ortho` for AMBER).
- **$B_{\text{load}}(h)$**: Live ER load buffer toggled by hospital staff (`GREEN` = 0 min, `BUSY` = +10 min, `DIVERT` = +45 min).

## Quick Start (3 Commands)

### Terminal 1 — Backend (FastAPI + WebSockets)
```bash
git clone [https://github.com/23F3003320-shashikant/GoldenRoute.git](https://github.com/23F3003320-shashikant/GoldenRoute.git)
cd GoldenRoute
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -v
uvicorn backend.main:app --reload


## Live Demo
- **Web App (Split-Screen & Mobile PWA):** https://goldenroute-30v7.onrender.com/
- **API Docs (FastAPI Swagger):** https://goldenroute-30v7.onrender.com/docs
> *Note: Hosted on Render Free Tier — the first load after inactivity may take 30–45 seconds to wake up.*