# SpecGenerator

Automated specification generation system.

## Goal
Allow engineers to define logic for automated spec creation via a graphical interface, and allow non-engineer users to access generated specs based on that logic.

## Expected Excel structure (parts matrix)
- Rows: one per model (or group)
- Recommended identifier columns: `model` (or `Model` / `model_name`) and `group` (or `Group` / `group_type`)
- Remaining columns: part number categories (e.g. `grease_seal`, `oil_seal`, `impeller`, ...)
- Some part columns apply at the group level, others at the model level

## Progressive part selection
The Excel is the full catalog of part numbers.
- Spec user supplies search criteria (group, model, lubrication, etc.).
- Rules accumulate results:
  1. Group match adds all applicable group-level parts.
  2. Model match adds or overrides with model-specific parts.
  3. Other criteria (e.g. lubrication type) filter or add further part numbers.
The final output is the combined set of part numbers that match the search.

## Features
- Excel parts-matrix upload
- Graphical flowchart with Data Input, User Input, logic blocks, and Data Output
- Automatic progressive selection of part numbers
- Full logging and tracking of processes

## Setup
1. Install dependencies: `pip install -r requirements.txt`
2. Run: `uvicorn backend.main:app --reload --port 8000`
3. Open http://localhost:8000
