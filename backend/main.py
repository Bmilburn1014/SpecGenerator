from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.requests import Request
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime
import pandas as pd
import json
import os
import shutil
from typing import List, Optional, Dict, Any
import uuid

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
STATIC_DIR = os.path.join(BASE_DIR, "static")
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(TEMPLATES_DIR, exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)

# Database
DATABASE_URL = f"sqlite:///{os.path.join(DATA_DIR, 'specgenerator.db')}"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Template(Base):
    __tablename__ = "templates"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    filename = Column(String)
    columns = Column(JSON)
    data = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)

class LogicGraph(Base):
    __tablename__ = "logic_graphs"
    id = Column(Integer, primary_key=True, index=True)
    template_id = Column(Integer, index=True)
    name = Column(String)
    graph_data = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)

class GenerationLog(Base):
    __tablename__ = "generation_logs"
    id = Column(Integer, primary_key=True, index=True)
    template_id = Column(Integer)
    logic_id = Column(Integer)
    user_type = Column(String)
    inputs = Column(JSON)
    outputs = Column(JSON)
    status = Column(String)
    message = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="SpecGenerator", description="Automated Spec Creation System")

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "frontend"))

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/api/templates/upload")
async def upload_template(name: str = Form(...), file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(400, "Only Excel files allowed")
    filename = f"{uuid.uuid4()}_{file.filename}"
    filepath = os.path.join(TEMPLATES_DIR, filename)
    with open(filepath, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    try:
        df = pd.read_excel(filepath)
        columns = df.columns.tolist()
        records = df.fillna("").to_dict(orient="records")
    except Exception as e:
        os.remove(filepath)
        raise HTTPException(400, f"Failed to parse Excel: {str(e)}")
    template = Template(name=name, filename=filename, columns=columns, data=records)
    db.add(template)
    db.commit()
    db.refresh(template)
    log = GenerationLog(template_id=template.id, user_type="engineer", status="template_uploaded", message=f"Uploaded parts matrix '{name}' with {len(records)} rows")
    db.add(log)
    db.commit()
    return {"id": template.id, "name": name, "columns": columns, "row_count": len(records)}

@app.get("/api/templates")
async def list_templates(db: Session = Depends(get_db)):
    templates = db.query(Template).all()
    return [{"id": t.id, "name": t.name, "columns": t.columns, "created_at": t.created_at} for t in templates]

@app.get("/api/templates/{template_id}")
async def get_template(template_id: int, db: Session = Depends(get_db)):
    t = db.query(Template).filter(Template.id == template_id).first()
    if not t:
        raise HTTPException(404, "Template not found")
    return {"id": t.id, "name": t.name, "columns": t.columns, "filename": t.filename, "row_count": len(t.data or [])}

@app.post("/api/logic/save")
async def save_logic(template_id: int = Form(...), name: str = Form(...), graph_data: str = Form(...), db: Session = Depends(get_db)):
    try:
        graph = json.loads(graph_data)
    except:
        raise HTTPException(400, "Invalid graph data")
    logic = LogicGraph(template_id=template_id, name=name, graph_data=graph)
    db.add(logic)
    db.commit()
    db.refresh(logic)
    log = GenerationLog(template_id=template_id, logic_id=logic.id, user_type="engineer", status="logic_saved", message=f"Saved logic graph '{name}'")
    db.add(log)
    db.commit()
    return {"id": logic.id, "name": name}

@app.get("/api/logic/{template_id}")
async def get_logics(template_id: int, db: Session = Depends(get_db)):
    logics = db.query(LogicGraph).filter(LogicGraph.template_id == template_id).all()
    return [{"id": l.id, "name": l.name, "created_at": l.created_at} for l in logics]

@app.get("/api/logic/detail/{logic_id}")
async def get_logic_detail(logic_id: int, db: Session = Depends(get_db)):
    l = db.query(LogicGraph).filter(LogicGraph.id == logic_id).first()
    if not l:
        raise HTTPException(404, "Logic not found")
    return {"id": l.id, "name": l.name, "graph_data": l.graph_data, "template_id": l.template_id}

@app.post("/api/generate")
async def generate_spec(logic_id: int = Form(...), inputs: str = Form(...), db: Session = Depends(get_db)):
    logic = db.query(LogicGraph).filter(LogicGraph.id == logic_id).first()
    if not logic:
        raise HTTPException(404, "Logic not found")
    template = db.query(Template).filter(Template.id == logic.template_id).first()
    if not template:
        raise HTTPException(404, "Template not found")
    try:
        input_data = json.loads(inputs)
    except:
        raise HTTPException(400, "Invalid inputs")
    outputs = evaluate_logic(logic.graph_data, input_data, template.columns, template.data or [])
    spec_filename = f"spec_{uuid.uuid4()}.xlsx"
    spec_path = os.path.join(DATA_DIR, spec_filename)
    result_df = pd.DataFrame([outputs.get("selected_parts", {})])
    result_df.to_excel(spec_path, index=False)
    log = GenerationLog(template_id=template.id, logic_id=logic_id, user_type="spec_user", inputs=input_data, outputs=outputs, status="generated", message="Spec generated successfully")
    db.add(log)
    db.commit()
    return {"spec_url": f"/api/download/{spec_filename}", "outputs": outputs, "log_id": log.id}

def evaluate_logic(graph_data: Dict, inputs: Dict, columns: List[str], records: List[Dict]) -> Dict:
    """
    Progressive part selection from the Excel catalog.
    - Start with empty selected_parts.
    - Group match adds all non-empty part columns from matching group rows.
    - Model match adds/overrides with parts from the specific model row.
    - Other criteria (e.g. lubrication) filter columns.
    Spec user supplies the search values; engineer rules determine how they accumulate.
    """
    result = {
        "status": "generated_by_logic",
        "timestamp": datetime.utcnow().isoformat(),
        "user_inputs": inputs,
        "notes": [],
        "selected_parts": {},
        "steps": []
    }
    if not records:
        result["notes"].append("No data in parts matrix")
        return result
    id_cols = {"model", "Model", "model_name", "group", "Group", "group_type"}
    part_cols = [c for c in columns if c not in id_cols]
    selected = {}
    group = inputs.get("group") or inputs.get("Group") or inputs.get("group_type")
    if group:
        group_rows = [r for r in records if str(r.get("group") or r.get("Group") or r.get("group_type") or "").lower() == str(group).lower()]
        result["steps"].append(f"Group '{group}' matched {len(group_rows)} rows")
        for row in group_rows:
            for col in part_cols:
                val = row.get(col)
                if val and str(val).strip():
                    selected[col] = val
        result["notes"].append(f"Added {len(selected)} group-level parts")
    model = inputs.get("model") or inputs.get("Model") or inputs.get("model_name")
    if model:
        model_rows = [r for r in records if str(r.get("model") or r.get("Model") or r.get("model_name") or "").lower() == str(model).lower()]
        result["steps"].append(f"Model '{model}' matched {len(model_rows)} rows")
        for row in model_rows:
            for col in part_cols:
                val = row.get(col)
                if val and str(val).strip():
                    selected[col] = val
        result["notes"].append(f"Model additions applied; total parts now {len(selected)}")
    lub = str(inputs.get("lubrication") or inputs.get("lubrication_type") or inputs.get("lube") or "").lower()
    if lub:
        filtered = {}
        for col, val in selected.items():
            col_l = str(col).lower()
            if "grease" in col_l and "oil" in lub:
                continue
            if "oil" in col_l and "grease" in lub:
                continue
            filtered[col] = val
        removed = len(selected) - len(filtered)
        selected = filtered
        result["steps"].append(f"Lubrication '{lub}' removed {removed} incompatible parts")
        result["notes"].append(f"After lubrication filter: {len(selected)} parts")
    result["selected_parts"] = selected
    result["final_output"] = selected
    result["notes"].append(f"Final accumulated part count: {len(selected)}")
    return result

@app.get("/api/download/{filename}")
async def download_spec(filename: str):
    path = os.path.join(DATA_DIR, filename)
    if not os.path.exists(path):
        raise HTTPException(404, "File not found")
    return FileResponse(path, filename=filename, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

@app.get("/api/logs")
async def get_logs(db: Session = Depends(get_db), limit: int = 50):
    logs = db.query(GenerationLog).order_by(GenerationLog.created_at.desc()).limit(limit).all()
    return [{"id": l.id, "template_id": l.template_id, "logic_id": l.logic_id, "user_type": l.user_type, "status": l.status, "message": l.message, "created_at": l.created_at, "inputs": l.inputs, "outputs": l.outputs} for l in logs]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
