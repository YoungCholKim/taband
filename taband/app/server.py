"""FastAPI app: REST API + the web/PWA front end.

Run with ``python serve.py`` (see README).
"""

import importlib.util
import os
import tempfile
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import jobs, separation

WEB_DIR = os.path.join(jobs.BASE_DIR, "web")
MAX_UPLOAD_MB = int(os.environ.get("TABAND_MAX_UPLOAD_MB", "80"))
ALLOWED_EXT = {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac"}



@asynccontextmanager
async def lifespan(_app):
    os.makedirs(jobs.JOBS_DIR, exist_ok=True)
    jobs.WORKER.resume_pending()
    yield


app = FastAPI(title="TaBand", version="2.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def _meta_or_404(job_id):
    try:
        return jobs.read_meta(job_id)
    except KeyError:
        raise HTTPException(404, "job not found")


@app.get("/api/health")
def health():
    return {
        "ok": True,
        "demucs": separation.demucs_available(),
        "demucs_model": separation.DEMUCS_MODEL,
        "basic_pitch": importlib.util.find_spec("basic_pitch") is not None,
        "instruments": list(jobs.INSTRUMENTS),
    }


@app.get("/api/jobs")
def list_jobs():
    return jobs.list_jobs()


@app.post("/api/jobs")
def create_job(file: UploadFile = File(...), instrument: str = Form("bass"), method: str = Form("auto")):
    if instrument not in jobs.INSTRUMENTS:
        raise HTTPException(400, "unknown instrument")
    if method not in ("auto", "demucs", "hpss"):
        raise HTTPException(400, "unknown method")
    name = os.path.basename(file.filename or "song.mp3")
    if os.path.splitext(name)[1].lower() not in ALLOWED_EXT:
        raise HTTPException(400, "Unsupported file type. Use MP3, WAV, FLAC, OGG or M4A.")
    fd, tmp = tempfile.mkstemp(suffix=os.path.splitext(name)[1], dir=jobs.DATA_DIR)
    size = 0
    with os.fdopen(fd, "wb") as out:
        while True:
            chunk = file.file.read(1 << 20)
            if not chunk:
                break
            size += len(chunk)
            if size > MAX_UPLOAD_MB << 20:
                out.close()
                os.remove(tmp)
                raise HTTPException(413, f"File larger than {MAX_UPLOAD_MB} MB")
            out.write(chunk)
    job_id = jobs.WORKER.submit(tmp, name, instrument, method)
    return {"id": job_id}


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    meta = _meta_or_404(job_id)
    if meta.get("status") == "done":
        meta["instruments"] = jobs.available_instruments(meta)
    return meta


@app.delete("/api/jobs/{job_id}")
def delete_job(job_id: str):
    _meta_or_404(job_id)
    jobs.delete_job(job_id)
    return {"ok": True}


@app.get("/api/jobs/{job_id}/audio/{name}")
def get_audio(job_id: str, name: str):
    _meta_or_404(job_id)
    if "/" in name or "\\" in name or name.startswith("."):
        raise HTTPException(400, "bad name")
    path = os.path.join(jobs.job_dir(job_id), "audio", name)
    if not os.path.exists(path):
        raise HTTPException(404, "audio not found")
    return FileResponse(path, headers={"Cache-Control": "public, max-age=86400"})


def _ready(job_id):
    meta = _meta_or_404(job_id)
    if meta.get("status") != "done":
        raise HTTPException(409, "job is not finished")
    return meta


@app.get("/api/jobs/{job_id}/tab/{instrument}")
def get_tab(job_id: str, instrument: str):
    _ready(job_id)
    try:
        return jobs.get_tab(job_id, instrument)
    except ValueError as exc:
        raise HTTPException(400, str(exc))


class TabIn(BaseModel):
    text: str
    offset_steps: int = 0


@app.put("/api/jobs/{job_id}/tab/{instrument}")
def put_tab(job_id: str, instrument: str, body: TabIn):
    _ready(job_id)
    try:
        return jobs.set_custom_tab(job_id, instrument, body.text, body.offset_steps)
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@app.delete("/api/jobs/{job_id}/tab/{instrument}")
def reset_tab(job_id: str, instrument: str):
    _ready(job_id)
    try:
        return jobs.reset_tab(job_id, instrument)
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@app.get("/api/jobs/{job_id}/tabtext/{instrument}", response_class=PlainTextResponse)
def download_tab(job_id: str, instrument: str):
    _ready(job_id)
    try:
        return jobs.get_tab(job_id, instrument)["text"]
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@app.get("/sw.js")
def service_worker():
    # served from the root so its scope covers the whole app
    return FileResponse(os.path.join(WEB_DIR, "sw.js"), media_type="application/javascript",
                        headers={"Cache-Control": "no-cache"})


app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
