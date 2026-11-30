# SpecGenerator

Automated specification generation system.

## Goal
Allow engineers to define logic for automated spec creation via a graphical interface, and allow non-engineer users to access generated specs based on that logic.

## Features
- Excel template upload and column definition
- Graphical flowchart-like logic builder (using Drawflow) for IF, AND, OR, XOR, etc.
- Spec generation interface for end users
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
