from contextlib import asynccontextmanager
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

import db
import nlp
from config import AREAS
import service


@asynccontextmanager
async def lifespan(app):
    db.init_db()
    nlp.get_classifier()  # load the model once, at startup
    yield


app = FastAPI(title="CivicPulse API", lifespan=lifespan)


class Complaint(BaseModel):
    text: str = Field(min_length=10, max_length=1000)
    area: str
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)


@app.post("/complaints")
def add_complaint(complaint: Complaint):
    text = complaint.text.strip()
    if complaint.area not in AREAS:
        raise HTTPException(400, "Unknown area")
    if len(text) < 10:
        raise HTTPException(400, "Complaint is too short")
    return service.save_complaint(text, complaint.area, complaint.latitude, complaint.longitude)


class StatusChange(BaseModel):
    status: Literal["Open", "In progress", "Resolved"]


@app.get("/issues")
def list_issues():
    return service.list_issues()


@app.get("/issues/{issue_id}")
def issue_history(issue_id: int):
    return service.history(issue_id)


@app.patch("/issues/{issue_id}")
def change_status(issue_id: int, change: StatusChange):
    if not service.set_status(issue_id, change.status):
        raise HTTPException(404, "Issue not found")
    return {"ok": True}


@app.get("/complaints")
def list_complaints():
    return db.query("SELECT * FROM reports ORDER BY id DESC")
