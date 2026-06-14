import asyncio
import os
from pathlib import Path

ARABIC_VOICES = [
    {"id": "ar-SA-ZariyahNeural", "label": "زارية", "dialect": "سعودية", "gender": "أنثى"},
    {"id": "ar-SA-HamedNeural", "label": "حامد", "dialect": "سعودي", "gender": "ذكر"},
    {"id": "ar-EG-SalmaNeural", "label": "سلمى", "dialect": "مصرية", "gender": "أنثى"},
    {"id": "ar-EG-ShakirNeural", "label": "شاكر", "dialect": "مصري", "gender": "ذكر"},
    {"id": "ar-AE-FatimaNeural", "label": "فاطمة", "dialect": "إماراتية", "gender": "أنثى"},
    {"id": "ar-AE-HamdanNeural", "label": "حمدان", "dialect": "إماراتي", "gender": "ذكر"},
    {"id": "ar-IQ-BasselNeural", "label": "باسل", "dialect": "عراقي", "gender": "ذكر"},
    {"id": "ar-IQ-RanaNeural", "label": "رنا", "dialect": "عراقية", "gender": "أنثى"},
]


async def generate_tts(text: str, voice_id: str, output_path: str) -> float:
    import edge_tts
    communicate = edge_tts.Communicate(text, voice_id, rate="+10%")
    await communicate.save(output_path)
    return await get_audio_duration(output_path)


async def get_audio_duration(path: str) -> float:
    proc = await asyncio.create_subprocess_exec(
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        path,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, _ = await proc.communicate()
    try:
        return float(stdout.decode().strip())
    except Exception:
        return 9.0


async def generate_all_tts(
    narrations: list[dict],
    voice_id: str,
    job_dir: str,
) -> list[tuple[int, str, float]]:
    tts_dir = Path(job_dir) / "tts"
    tts_dir.mkdir(parents=True, exist_ok=True)

    async def gen_one(item: dict, idx: int) -> tuple[int, str, float]:
        text = item.get("narration", "")
        page = item.get("page", idx + 1)
        out_path = str(tts_dir / f"page_{idx:03d}.mp3")
        if not text.strip():
            text = f"الصفحة {page}"
        duration = await generate_tts(text, voice_id, out_path)
        return (idx, out_path, duration)

    results = await asyncio.gather(*[gen_one(n, i) for i, n in enumerate(narrations)])
    return sorted(results, key=lambda x: x[0])
