"""FastAPI app: REST API + the web/PWA front end.

Run with ``python serve.py`` (see README).
"""

import os
import tempfile
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import jobs, recordings, separation, transcribe

WEB_DIR = os.path.join(jobs.BASE_DIR, "web")
# Upload size cap. WAV/FLAC files of a few minutes are easily 50-100 MB, so be generous;
# set TABAND_MAX_UPLOAD_MB (or serve.py --max-upload-mb) to change it, 0 = no limit.
MAX_UPLOAD_MB = int(os.environ.get("TABAND_MAX_UPLOAD_MB", "1024"))
ALLOWED_EXT = {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac"}



@asynccontextmanager
async def lifespan(_app):
    os.makedirs(jobs.JOBS_DIR, exist_ok=True)
    jobs.WORKER.resume_pending()
    yield


app = FastAPI(title="TaBand", version="2.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def no_stale_shell(request, call_next):
    # The UI files change with each update; make browsers revalidate (cheap 304 via ETag)
    # instead of heuristically reusing an old app.js/index.html.
    response = await call_next(request)
    if not request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-cache")
    return response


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
        "engines": {**transcribe.available_engines(), "whisper": jobs.lyrics_mod.available()},
        "instruments": list(jobs.INSTRUMENTS),
        "max_upload_mb": MAX_UPLOAD_MB,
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
            if MAX_UPLOAD_MB and size > MAX_UPLOAD_MB << 20:
                out.close()
                os.remove(tmp)
                raise HTTPException(413, f"File larger than {MAX_UPLOAD_MB} MB. Restart the server with --max-upload-mb <MB> (or TABAND_MAX_UPLOAD_MB) to allow bigger files.")
            out.write(chunk)
    job_id = jobs.WORKER.submit(tmp, name, instrument, method)
    return {"id": job_id}


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    meta = _meta_or_404(job_id)
    if meta.get("status") == "done":
        meta["instruments"] = jobs.available_instruments(meta)
    return meta


class JobInfoIn(BaseModel):
    title: Optional[str] = None
    memo: Optional[str] = None


@app.patch("/api/jobs/{job_id}")
def update_job(job_id: str, body: JobInfoIn):
    _meta_or_404(job_id)
    try:
        meta = jobs.update_info(job_id, title=body.title, memo=body.memo)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    return {"id": job_id, "title": meta.get("title"), "memo": meta.get("memo", "")}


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


@app.get("/api/jobs/{job_id}/chords")
def get_chords(job_id: str):
    _ready(job_id)
    try:
        return jobs.get_chords(job_id)
    except (ValueError, OSError) as exc:
        raise HTTPException(422, str(exc))


class LyricsIn(BaseModel):
    text: str


def _lyrics_call(fn, *args):
    try:
        return fn(*args)
    except (ValueError, KeyError) as exc:
        raise HTTPException(400, str(exc))


@app.get("/api/jobs/{job_id}/lyrics")
def get_lyrics(job_id: str):
    _ready(job_id)
    return _lyrics_call(jobs.get_lyrics, job_id)


@app.put("/api/jobs/{job_id}/lyrics")
def put_lyrics(job_id: str, body: LyricsIn):
    _ready(job_id)
    return _lyrics_call(jobs.set_lyrics, job_id, body.text)


class RecogniseIn(BaseModel):
    language: Optional[str] = None


@app.post("/api/jobs/{job_id}/lyrics/recognise")
def recognise_lyrics(job_id: str, body: RecogniseIn):
    _ready(job_id)
    lang = (body.language or "").strip().lower() or None
    if lang and (len(lang) > 3 or not lang.isalpha()):
        raise HTTPException(400, "language must be a code like ko, en, ja")
    return _lyrics_call(jobs.recognise_lyrics, job_id, lang)


@app.delete("/api/jobs/{job_id}/lyrics")
def reset_lyrics(job_id: str):
    _ready(job_id)
    return _lyrics_call(jobs.reset_lyrics, job_id)


@app.get("/api/jobs/{job_id}/lyrics.txt", response_class=PlainTextResponse)
def download_lyrics(job_id: str):
    _ready(job_id)
    return _lyrics_call(jobs.get_lyrics, job_id, False)["text"] + "\n"


@app.get("/api/jobs/{job_id}/tabtext/{instrument}", response_class=PlainTextResponse)
def download_tab(job_id: str, instrument: str):
    _ready(job_id)
    try:
        return jobs.get_tab(job_id, instrument)["text"]
    except ValueError as exc:
        raise HTTPException(400, str(exc))


# ---------------------------------------------------------------- recordings

@app.get("/api/jobs/{job_id}/recordings")
def list_recordings(job_id: str):
    _ready(job_id)
    return recordings.list_takes(job_id)


@app.post("/api/jobs/{job_id}/recordings")
def add_recording(job_id: str, mix: Optional[UploadFile] = File(None), mic: Optional[UploadFile] = File(None),
                  instrument: str = Form(""), start: float = Form(0.0), duration: float = Form(0.0)):
    _ready(job_id)
    files = {k: (f.filename, f.file) for k, f in (("mix", mix), ("mic", mic)) if f is not None}
    if not files:
        raise HTTPException(400, "no audio")
    try:
        return recordings.add_take(job_id, files, instrument, start, duration)
    except ValueError as exc:
        raise HTTPException(400, str(exc))


class TakeIn(BaseModel):
    name: str


@app.patch("/api/jobs/{job_id}/recordings/{take_id}")
def rename_recording(job_id: str, take_id: str, body: TakeIn):
    _ready(job_id)
    try:
        return recordings.rename_take(job_id, take_id, body.name)
    except KeyError:
        raise HTTPException(404, "recording not found")


@app.get("/api/jobs/{job_id}/recordings/{take_id}/{kind}")
def get_recording(job_id: str, take_id: str, kind: str, download: bool = False):
    _ready(job_id)
    try:
        path, meta = recordings.take_file(job_id, take_id, kind)
    except KeyError:
        raise HTTPException(404, "recording not found")
    filename = None
    if download:
        song = os.path.splitext(jobs.read_meta(job_id).get("title", "song"))[0]
        label = meta.get("name") or f"take {meta.get('number', 1)}"
        filename = f"{song} - {label} ({kind}){os.path.splitext(path)[1]}"
    return FileResponse(path, filename=filename)


@app.delete("/api/jobs/{job_id}/recordings/{take_id}")
def delete_recording(job_id: str, take_id: str):
    _ready(job_id)
    try:
        recordings.delete_take(job_id, take_id)
    except KeyError:
        raise HTTPException(404, "recording not found")
    return {"ok": True}


@app.get("/sw.js")
def service_worker():
    # served from the root so its scope covers the whole app
    return FileResponse(os.path.join(WEB_DIR, "sw.js"), media_type="application/javascript",
                        headers={"Cache-Control": "no-cache"})


app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
