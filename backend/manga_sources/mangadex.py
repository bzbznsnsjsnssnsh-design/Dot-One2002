import httpx
from .base import MangaSource, Work, Chapter

BASE = "https://api.mangadex.org"


class MangaDexSource(MangaSource):
    name = "mangadex"
    label = "MangaDex"

    async def check_online(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=10) as c:
                r = await c.get(f"{BASE}/ping")
                return r.status_code == 200
        except Exception:
            return False

    async def search(self, title: str) -> list[Work]:
        try:
            async with httpx.AsyncClient(timeout=20) as c:
                r = await c.get(f"{BASE}/manga", params={
                    "title": title,
                    "limit": 20,
                    "includes[]": ["cover_art"],
                    "availableTranslatedLanguage[]": ["en", "ar"],
                })
                r.raise_for_status()
                data = r.json()
            results = []
            for item in data.get("data", []):
                attrs = item.get("attributes", {})
                titles = attrs.get("title", {})
                name = (
                    titles.get("en")
                    or titles.get("ja-ro")
                    or titles.get("ja")
                    or next(iter(titles.values()), "Unknown")
                )
                cover_url = None
                for rel in item.get("relationships", []):
                    if rel["type"] == "cover_art":
                        fname = rel.get("attributes", {}).get("fileName", "")
                        if fname:
                            cover_url = f"https://uploads.mangadex.org/covers/{item['id']}/{fname}.256.jpg"
                pub = attrs.get("publicationDemographic", "")
                kind = "مانجا"
                orig = attrs.get("originalLanguage", "")
                if orig in ("ko", "ko-ro"):
                    kind = "مانهوا"
                elif orig in ("zh", "zh-hk", "zh-ro"):
                    kind = "مانهوا"
                results.append(Work(
                    id=item["id"],
                    title=name,
                    source=self.name,
                    cover_url=cover_url,
                    work_type=kind,
                ))
            return results
        except Exception:
            return []

    async def get_chapters(self, work_id: str) -> list[Chapter]:
        try:
            chapters = []
            offset = 0
            limit = 100
            while True:
                async with httpx.AsyncClient(timeout=20) as c:
                    r = await c.get(f"{BASE}/manga/{work_id}/feed", params={
                        "limit": limit,
                        "offset": offset,
                        "order[chapter]": "asc",
                        "translatedLanguage[]": ["en", "ar"],
                    })
                    r.raise_for_status()
                    data = r.json()
                batch = data.get("data", [])
                if not batch:
                    break
                for item in batch:
                    attrs = item.get("attributes", {})
                    ch_num = attrs.get("chapter") or "0"
                    try:
                        num = float(ch_num)
                    except Exception:
                        num = 0.0
                    title = attrs.get("title") or f"فصل {ch_num}"
                    chapters.append(Chapter(
                        id=item["id"],
                        title=title,
                        number=num,
                        published_at=attrs.get("publishAt"),
                    ))
                offset += limit
                if offset >= data.get("total", 0):
                    break
            seen = {}
            for ch in chapters:
                if ch.number not in seen:
                    seen[ch.number] = ch
            return sorted(seen.values(), key=lambda x: x.number)
        except Exception:
            return []

    async def get_pages(self, chapter_id: str) -> list[str]:
        try:
            async with httpx.AsyncClient(timeout=20) as c:
                r = await c.get(f"{BASE}/at-home/server/{chapter_id}")
                r.raise_for_status()
                data = r.json()
            base_url = data["baseUrl"]
            ch = data["chapter"]
            hash_ = ch["hash"]
            pages = ch.get("data", [])
            return [f"{base_url}/data/{hash_}/{p}" for p in pages]
        except Exception:
            return []
