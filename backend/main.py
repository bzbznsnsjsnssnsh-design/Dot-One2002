import asyncio
import os
import sys
import uuid
import httpx
import aiofiles
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).parent))

import gemini_client
import manga_aggregator
from tts_generator import ARABIC_VOICES, generate_all_tts
from video_builder import build_video

OUTPUTS_DIR = Path(__file__).parent / "outputs"
TEMP_DIR = Path(__file__).parent / "temp"
OUTPUTS_DIR.mkdir(exist_ok=True)
TEMP_DIR.mkdir(exist_ok=True)

app = FastAPI(title="Manga Summary Video Generator API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

jobs: dict[str, dict] = {}


# ─── Models ───────────────────────────────────────────────────────────────────

class CookieInput(BaseModel):
    cookies: str


class SearchInput(BaseModel):
    query: str
    sources: list[str]


class GenerateInput(BaseModel):
    mangaId: str
    chapterId: str
    source: str
    voice: str
    mangaTitle: Optional[str] = "مانجا"


# ─── Health ────────────────────────────────────────────────────────────────────

@app.get("/api/healthz")
async def health():
    return {"status": "ok"}


# ─── Cookies ──────────────────────────────────────────────────────────────────

@app.post("/api/cookies/save")
async def save_cookies(body: CookieInput):
    ok = gemini_client.save_cookies(body.cookies)
    if not ok:
        return {"success": False, "message": "فشل في تحليل الكوكيز. تأكد من نسخ الكوكيز بالشكل الصحيح."}
    return {"success": True, "message": "تم حفظ الكوكيز بنجاح"}


@app.delete("/api/cookies")
async def delete_cookies():
    gemini_client.delete_cookies()
    return {"success": True, "message": "تم حذف الكوكيز"}


@app.get("/api/cookies/validate")
async def validate_cookies():
    valid, message = await gemini_client.validate_cookies()
    return {"valid": valid, "message": message}


# ─── Sources ──────────────────────────────────────────────────────────────────

@app.get("/api/sources")
async def get_sources():
    return await manga_aggregator.get_all_source_statuses()


@app.get("/api/sources/{name}/status")
async def get_source_status(name: str):
    from manga_sources import ALL_SOURCES, SOURCE_LABELS
    online = await manga_aggregator.check_source_status(name)
    return {
        "name": name,
        "label": SOURCE_LABELS.get(name, name),
        "online": online,
        "description": None,
    }


# ─── Voices ───────────────────────────────────────────────────────────────────

@app.get("/api/voices")
async def get_voices():
    return ARABIC_VOICES


# ─── Search ───────────────────────────────────────────────────────────────────

@app.post("/api/search")
async def search_manga(body: SearchInput):
    results = await manga_aggregator.search_all_sources(body.query, body.sources)
    return [
        {
            "id": w.id,
            "title": w.title,
            "source": w.source,
            "coverUrl": w.cover_url,
            "type": w.work_type,
        }
        for w in results
    ]


# ─── Chapters ─────────────────────────────────────────────────────────────────

@app.get("/api/manga/{source}/{manga_id}/chapters")
async def get_chapters(source: str, manga_id: str):
    chapters = await manga_aggregator.get_chapters(source, manga_id)
    return [
        {
            "id": ch.id,
            "title": ch.title,
            "number": ch.number,
            "publishedAt": ch.published_at,
        }
        for ch in chapters
    ]


# ─── Generate ─────────────────────────────────────────────────────────────────

async def run_generation_job(job_id: str, body: GenerateInput):
    job = jobs[job_id]

    async def update(progress: int, step: str):
        job["progress"] = progress
        job["step"] = step

    try:
        job["status"] = "processing"
        await update(5, "تحميل الصفحات...")

        pages_urls = await manga_aggregator.get_pages(body.source, body.chapterId)
        if not pages_urls:
            raise ValueError("لم يتم العثور على صفحات لهذا الفصل")

        job_dir = OUTPUTS_DIR / job_id
        job_dir.mkdir(parents=True, exist_ok=True)
        pages_dir = job_dir / "pages"
        pages_dir.mkdir(exist_ok=True)

        await update(10, "تحميل الصفحات...")

        async def download_page(url: str, idx: int) -> str:
            ext = url.split("?")[0].rsplit(".", 1)[-1] or "jpg"
            out = str(pages_dir / f"page_{idx:03d}.{ext}")
            try:
                async with httpx.AsyncClient(timeout=30, follow_redirects=True) as c:
                    r = await c.get(url, headers={"User-Agent": "Mozilla/5.0"})
                    r.raise_for_status()
                    async with aiofiles.open(out, "wb") as f:
                        await f.write(r.content)
                return out
            except Exception:
                return ""

        tasks = [download_page(url, i) for i, url in enumerate(pages_urls)]
        page_paths_raw = await asyncio.gather(*tasks)
        page_paths = [p for p in page_paths_raw if p]

        if not page_paths:
            raise ValueError("فشل تحميل الصفحات")

        await update(30, "تحليل الصفحات مع Gemini AI...")

        narrations = await gemini_client.analyze_pages_with_gemini(
            page_paths,
            body.mangaTitle or "مانجا",
            f"الفصل {body.chapterId}",
        )

        await update(55, "توليد الصوت بالعربية...")

        tts_results = await generate_all_tts(
            narrations,
            body.voice,
            str(job_dir),
        )

        await update(70, "بناء الفيديو...")

        async def progress_cb(pct: int, step: str):
            await update(pct, step)

        video_path = await build_video(
            page_paths,
            tts_results,
            str(job_dir),
            progress_callback=progress_cb,
        )

        job["status"] = "done"
        job["progress"] = 100
        job["step"] = "اكتمل الفيديو"
        job["video_path"] = video_path

    except Exception as e:
        job["status"] = "error"
        job["error"] = str(e)
        job["step"] = f"خطأ: {str(e)}"


@app.post("/api/generate")
async def generate_video(body: GenerateInput, background_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4())
    jobs[job_id] = {
        "status": "pending",
        "progress": 0,
        "step": "في الانتظار...",
        "video_path": None,
        "error": None,
    }
    background_tasks.add_task(run_generation_job, job_id, body)
    return {"jobId": job_id}


@app.get("/api/job/{job_id}")
async def get_job_status(job_id: str):
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="الوظيفة غير موجودة")
    j = jobs[job_id]
    return {
        "status": j["status"],
        "progress": j["progress"],
        "step": j.get("step"),
        "videoPath": j.get("video_path"),
        "error": j.get("error"),
    }


@app.get("/api/download/{job_id}")
async def download_video(job_id: str):
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="الوظيفة غير موجودة")
    j = jobs[job_id]
    if j["status"] != "done" or not j.get("video_path"):
        raise HTTPException(status_code=400, detail="الفيديو غير جاهز بعد")
    video_path = j["video_path"]
    if not os.path.exists(video_path):
        raise HTTPException(status_code=404, detail="ملف الفيديو غير موجود")
    return FileResponse(
        video_path,
        media_type="video/mp4",
        filename=f"manga_summary_{job_id[:8]}.mp4",
    )


# ─── Frontend SPA Fallback ─────────────────────────────────────────────────────

FRONTEND_DIST = Path(__file__).parent.parent / "artifacts" / "manga-frontend" / "dist" / "public"


@app.get("/{full_path:path}")
async def serve_frontend(full_path: str):
    if not FRONTEND_DIST.exists():
        return JSONResponse(
            {"error": "Frontend not built yet. Run: PORT=3000 BASE_PATH=/ pnpm --filter @workspace/manga-frontend run build"},
            status_code=503,
        )
    file_path = FRONTEND_DIST / full_path
    if file_path.is_file():
        return FileResponse(str(file_path))
    index = FRONTEND_DIST / "index.html"
    if index.exists():
        return FileResponse(str(index), media_type="text/html")
    return JSONResponse({"error": "Frontend not available"}, status_code=404)
