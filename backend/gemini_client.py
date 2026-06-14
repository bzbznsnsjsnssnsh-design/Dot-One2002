import json
import os
import re
import asyncio
import base64
import httpx
from pathlib import Path

COOKIES_FILE = Path(__file__).parent / "cookies_store.json"


def parse_netscape_cookies(text: str) -> dict:
    cookies = {}
    for line in text.strip().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) >= 7:
            name = parts[5]
            value = parts[6]
            cookies[name] = value
        elif "=" in line:
            key, _, val = line.partition("=")
            cookies[key.strip()] = val.strip()
    return cookies


def save_cookies(text: str) -> bool:
    try:
        cookies = parse_netscape_cookies(text)
        psid = cookies.get("__Secure-1PSID") or cookies.get("SID", "")
        psidts = cookies.get("__Secure-1PSIDTS", "")
        if not psid:
            return False
        data = {
            "__Secure-1PSID": psid,
            "__Secure-1PSIDTS": psidts,
            "raw": cookies,
        }
        COOKIES_FILE.write_text(json.dumps(data, indent=2))
        return True
    except Exception:
        return False


def load_cookies() -> dict | None:
    if not COOKIES_FILE.exists():
        return None
    try:
        return json.loads(COOKIES_FILE.read_text())
    except Exception:
        return None


def delete_cookies() -> bool:
    if COOKIES_FILE.exists():
        COOKIES_FILE.unlink()
    return True


async def validate_cookies() -> tuple[bool, str]:
    data = load_cookies()
    if not data:
        return False, "لا توجد كوكيز محفوظة"
    try:
        from gemini_webapi import GeminiClient
        psid = data.get("__Secure-1PSID", "")
        psidts = data.get("__Secure-1PSIDTS", "")
        client = GeminiClient(psid, psidts)
        await client.init(timeout=20, verbose=False)
        response = await client.generate_content("مرحبا")
        await client.close()
        if response and response.text:
            return True, "الكوكيز صالحة"
        return False, "لم يتم الحصول على رد من Gemini"
    except Exception as e:
        return False, f"فشل التحقق: {str(e)}"


async def analyze_pages_with_gemini(
    page_paths: list[str],
    work_name: str,
    chapter: str,
) -> list[dict]:
    data = load_cookies()
    if not data:
        raise ValueError("لا توجد كوكيز محفوظة")

    from gemini_webapi import GeminiClient
    psid = data.get("__Secure-1PSID", "")
    psidts = data.get("__Secure-1PSIDTS", "")
    client = GeminiClient(psid, psidts)
    await client.init(timeout=30, verbose=False)

    batch_size = 5
    all_narrations = []
    total_pages = len(page_paths)
    total_batches = (total_pages + batch_size - 1) // batch_size

    for batch_idx in range(total_batches):
        start = batch_idx * batch_size
        end = min(start + batch_size, total_pages)
        batch_paths = page_paths[start:end]
        n = len(batch_paths)
        b = batch_idx + 1

        prompt = f"""أنت ناشر يوتيوب محترف.
{n} صفحات من المانجا/المانهوا/المانهوا — الجزء {b}/{total_batches} — إجمالي {total_pages} صفحة.
اسم العمل: {work_name}   الفصل: {chapter}

أرجع JSON فقط (بدون نص خارجه):
{{
  "title": "اسم القصة",
  "script": [
    {{"page": {start+1}, "narration": "سرد درامي سينمائي باللغة العربية 40-60 كلمة", "duration": 9}},
    {{"page": {start+2}, "narration": "...", "duration": 9}}
  ]
}}

القواعد: 40-60 كلمة/صفحة، المدة 7-12، نبرة درامية. JSON فقط."""

        images = []
        for path in batch_paths:
            with open(path, "rb") as f:
                images.append(f.read())

        try:
            response = await client.generate_content(prompt, images=images)
            text = response.text.strip()
            text = re.sub(r"```json\s*", "", text)
            text = re.sub(r"```\s*", "", text)
            parsed = json.loads(text)
            all_narrations.extend(parsed.get("script", []))
        except Exception as e:
            for i, _ in enumerate(batch_paths):
                all_narrations.append({
                    "page": start + i + 1,
                    "narration": f"الصفحة {start + i + 1} من فصل {chapter}.",
                    "duration": 9,
                })

        if batch_idx < total_batches - 1:
            await asyncio.sleep(2)

    await client.close()
    return all_narrations
