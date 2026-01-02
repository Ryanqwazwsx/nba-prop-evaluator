# NBA Prop Evaluator

Production-ready scaffold for a live PrizePicks NBA prop evaluator with ingestion, probability modeling, EV/edge, parlay calculations, and a responsive UI.

## Stack
- FastAPI backend (`app/`)
- PrizePicks ingestion with retry + caching (60s TTL)
- Injury feed hook
- Probability engine blending distribution modeling + projection model
- EV + parlay EV (power/flex) with correlation penalty
- Static UI (Walter Picks style) served via FastAPI

## Run
```bash
cd nba-prop-evaluator
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
Open http://localhost:8000 to view UI.

## Config
Env vars:
- `PRIZEPICKS_URL` (default `https://api.prizepicks.com/projections`)
- `PRIZEPICKS_NBA_LEAGUE_ID` (default `7`)
- `PRIZEPICKS_PER_PAGE` (default `250`)
- `INJURY_FEED_URL` (optional)

## Notes
- Replace `load_history_for_prop` with real historical stats provider for best accuracy.
- Injury feed expected to return objects with `player_id`, `status`, and `impact` fields.

