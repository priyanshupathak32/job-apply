"""
FastAPI backend.

Endpoints:
  POST /tailor        -> {base_resume, job_description} => tailored JSON
  POST /generate-docx -> {candidate_name, contact_line, tailored} => file path

Run:
  uvicorn main:app --reload --port 8000
"""
import os
import uuid
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from tailor import tailor_resume
from build_docx import build_resume_docx

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

OUTPUT_DIR = "generated_resumes"
os.makedirs(OUTPUT_DIR, exist_ok=True)


class TailorRequest(BaseModel):
    base_resume: str
    job_description: str


class DocxRequest(BaseModel):
    candidate_name: str
    contact_line: str
    tailored: dict


@app.post("/tailor")
def tailor(req: TailorRequest):
    return tailor_resume(req.base_resume, req.job_description)


@app.post("/generate-docx")
def generate_docx(req: DocxRequest):
    filename = f"{uuid.uuid4().hex}.docx"
    path = os.path.join(OUTPUT_DIR, filename)
    build_resume_docx(req.candidate_name, req.contact_line, req.tailored, path)
    return {"file_id": filename}


@app.get("/download/{file_id}")
def download(file_id: str):
    path = os.path.join(OUTPUT_DIR, file_id)
    return FileResponse(
        path,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename="tailored_resume.docx",
    )
