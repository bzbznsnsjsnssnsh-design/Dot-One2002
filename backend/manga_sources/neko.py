import httpx
from .base import MangaSource, Work, Chapter

# Neko is a MangaDex-based Android app
BASE = "https://api.mangadex.org"


class NekoSource(MangaSource):
    name = "neko"
    label = "Neko"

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
                    "limit": 10,
                    "includes[]": ["cover_art"],
                    "originalLanguage[]": ["ja"],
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
                    or next(iter(titles.values()), "Unknown")
                )
                cover_url = None
                for rel in item.get("relationships", []):
                    if rel["type"] == "cover_art":
                        fname = rel.get("attributes", {}).get("fileName", "")
                        if fname:
                            cover_url = f"https://uploads.mangadex.org/covers/{item['id']}/{fname}.256.jpg"
                results.append(Work(
                    id=item["id"],
                    title=name,
                    source=self.name,
                    cover_url=cover_url,
                    work_type="مانجا",
                ))
            return results
        except Exception:
            return []

    async def get_chapters(self, work_id: str) -> list[Chapter]:
        try:
            async with httpx.AsyncClient(timeout=20) as c:
                r = await c.get(f"{BASE}/manga/{work_id}/feed", params={
                    "limit": 100,
                    "order[chapter]": "asc",
                    "translatedLanguage[]": ["en"],
                })
                r.raise_for_status()
                data = r.json()
            chapters = []
            seen = {}
            for item in data.get("data", []):
                attrs = item.get("attributes", {})
                ch_num = attrs.get("chapter") or "0"
                try:
                    num = float(ch_num)
                except Exception:
                    num = 0.0
                if num not in seen:
                    title = attrs.get("title") or f"فصل {ch_num}"
                    seen[num] = Chapter(
                        id=item["id"],
                        title=title,
                        number=num,
                        published_at=attrs.get("publishAt"),
                    )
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
