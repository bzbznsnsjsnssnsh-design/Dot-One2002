import httpx
from .base import MangaSource, Work, Chapter

# Mihon uses extensions-source compatible API via local proxy or extension bridge
BASE = "http://localhost:4568"


class MihonSource(MangaSource):
    name = "mihon"
    label = "Mihon"

    async def check_online(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r = await c.get(f"{BASE}/api/manga/search?q=test")
                return r.status_code < 500
        except Exception:
            return False

    async def search(self, title: str) -> list[Work]:
        try:
            async with httpx.AsyncClient(timeout=15) as c:
                r = await c.get(f"{BASE}/api/manga/search", params={"q": title})
                r.raise_for_status()
                data = r.json()
            results = []
            for item in data.get("results", []):
                results.append(Work(
                    id=str(item.get("id", "")),
                    title=item.get("title", ""),
                    source=self.name,
                    cover_url=item.get("cover"),
                    work_type="مانجا",
                ))
            return results
        except Exception:
            return []

    async def get_chapters(self, work_id: str) -> list[Chapter]:
        try:
            async with httpx.AsyncClient(timeout=15) as c:
                r = await c.get(f"{BASE}/api/manga/{work_id}/chapters")
                r.raise_for_status()
                data = r.json()
            chapters = []
            for item in data.get("chapters", []):
                try:
                    num = float(item.get("number", 0))
                except Exception:
                    num = 0.0
                chapters.append(Chapter(
                    id=str(item.get("id", "")),
                    title=item.get("title", f"فصل {num}"),
                    number=num,
                ))
            return sorted(chapters, key=lambda x: x.number)
        except Exception:
            return []

    async def get_pages(self, chapter_id: str) -> list[str]:
        try:
            async with httpx.AsyncClient(timeout=15) as c:
                r = await c.get(f"{BASE}/api/chapter/{chapter_id}/pages")
                r.raise_for_status()
                data = r.json()
            return data.get("pages", [])
        except Exception:
            return []
