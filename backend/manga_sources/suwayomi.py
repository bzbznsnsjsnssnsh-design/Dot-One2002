import httpx
from .base import MangaSource, Work, Chapter

BASE = "http://localhost:4567"


class SuwayomiSource(MangaSource):
    name = "suwayomi"
    label = "Suwayomi"

    async def check_online(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r = await c.get(f"{BASE}/api/v1/manga/")
                return r.status_code < 500
        except Exception:
            return False

    async def search(self, title: str) -> list[Work]:
        try:
            async with httpx.AsyncClient(timeout=15) as c:
                r = await c.get(f"{BASE}/api/v1/manga/", params={"search": title})
                r.raise_for_status()
                data = r.json()
            results = []
            for item in data:
                results.append(Work(
                    id=str(item.get("id", "")),
                    title=item.get("title", ""),
                    source=self.name,
                    cover_url=f"{BASE}{item.get('thumbnailUrl', '')}",
                    work_type="مانجا",
                ))
            return results
        except Exception:
            return []

    async def get_chapters(self, work_id: str) -> list[Chapter]:
        try:
            async with httpx.AsyncClient(timeout=15) as c:
                r = await c.get(f"{BASE}/api/v1/manga/{work_id}/chapters")
                r.raise_for_status()
                data = r.json()
            chapters = []
            for item in data:
                try:
                    num = float(item.get("chapterNumber", 0))
                except Exception:
                    num = 0.0
                chapters.append(Chapter(
                    id=str(item.get("id", "")),
                    title=item.get("name", f"فصل {num}"),
                    number=num,
                ))
            return sorted(chapters, key=lambda x: x.number)
        except Exception:
            return []

    async def get_pages(self, chapter_id: str) -> list[str]:
        try:
            async with httpx.AsyncClient(timeout=15) as c:
                r = await c.get(f"{BASE}/api/v1/chapter/{chapter_id}/page/list")
                r.raise_for_status()
                data = r.json()
            return [f"{BASE}{p.get('imageUrl', '')}" for p in data]
        except Exception:
            return []
