# SpecGenerator

Automated specification generation system.

## Goal
Allow engineers to define logic for automated spec creation via a graphical interface, and allow non-engineer users to access generated specs based on that logic.

## Expected Excel structure (parts matrix)
- Rows: one per model (or group)
- Recommended identifier columns: `model` (or `Model` / `model_name`) and `group` (or `Group` / `group_type`)
- Remaining columns: part number categories (e.g. `grease_seal`, `oil_seal`, `impeller`, `bearing_grease`, `bearing_oil`, ...)
- Some part columns apply at the group level, others at the model level

## How rules work
Engineer-defined User Inputs (e.g. lubrication = grease/oil) plus the matched model/group row determine which part-number columns are included in the generated spec.

## Features
- Excel parts-matrix upload
- Graphical flowchart with Data Input, User Input, logic blocks, and Data Output
- Automatic selection of part numbers based on model/group + user rules
- Full logging and tracking of processes

## Setup
1. Install dependencies: `pip install -r requirements.txt`
2. Run: `uvicorn backend.main:app --reload --port 8000`
3. Open http://localhost:8000

## Structure
- backend/: FastAPI application
- templates/: Excel templates and logic graphs
- data/: SQLite database and generated specs
- static/: Frontend assets
