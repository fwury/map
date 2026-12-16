# World Map

An interactive, physically derived map of an invented world, explorable from the whole
planet down to valley scale. See **[PLAN.md](PLAN.md)** for the full design and the stage
plan, and `docs/reports/` for the stage-by-stage reports.

- `world/`: the source of truth (planet constants, design intents, your notes and edits)
- `pipeline/`: Python world generator (`python -m worldgen.run`)
- `viewer/`: web viewer (TypeScript + CesiumJS); `npm run dev`
- `docs/lore/`: worldbuilding lore the map has to support

## Run locally
```bash
python3 -m venv .venv && . .venv/bin/activate && pip install -r pipeline/requirements.txt
cd pipeline && python -m worldgen.run && cd ../viewer && npm ci && npm run dev
```
