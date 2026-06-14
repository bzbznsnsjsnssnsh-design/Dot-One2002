from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Work:
    id: str
    title: str
    source: str
    cover_url: Optional[str] = None
    work_type: Optional[str] = None  # manga / manhwa / manhua


@dataclass
class Chapter:
    id: str
    title: str
    number: float
    published_at: Optional[str] = None


class MangaSource(ABC):
    name: str = ""
    label: str = ""

    @abstractmethod
    async def search(self, title: str) -> list[Work]:
        pass

    @abstractmethod
    async def get_chapters(self, work_id: str) -> list[Chapter]:
        pass

    @abstractmethod
    async def get_pages(self, chapter_id: str) -> list[str]:
        pass

    async def download_page(self, url: str, headers: dict | None = None) -> bytes:
        import httpx
        h = {"User-Agent": "Mozilla/5.0 (compatible; MangaBot/1.0)", **(headers or {})}
        async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
            r = await client.get(url, headers=h)
            r.raise_for_status()
            return r.content

    async def check_online(self) -> bool:
        return False
