import asyncio
import time
from manga_sources import ALL_SOURCES, SOURCE_LABELS
from manga_sources.base import Work, Chapter

# Cache source status for 5 minutes
_status_cache: dict[str, tuple[bool, float]] = {}
STATUS_TTL = 300


async def check_source_status(name: str) -> bool:
    now = time.time()
    if name in _status_cache:
        online, ts = _status_cache[name]
        if now - ts < STATUS_TTL:
            return online
    source = ALL_SOURCES.get(name)
    if not source:
        return False
    try:
        online = await asyncio.wait_for(source.check_online(), timeout=8)
    except Exception:
        online = False
    _status_cache[name] = (online, now)
    return online


async def get_all_source_statuses() -> list[dict]:
    names = list(ALL_SOURCES.keys())
    results = await asyncio.gather(*[check_source_status(n) for n in names])
    return [
        {
            "name": n,
            "label": SOURCE_LABELS.get(n, n),
            "online": online,
            "description": None,
        }
        for n, online in zip(names, results)
    ]


def _dedup(results: list[Work]) -> list[Work]:
    seen: dict[str, Work] = {}
    for w in results:
        key = w.title.strip().lower()
        if key not in seen:
            seen[key] = w
    return list(seen.values())


async def search_all_sources(query: str, source_names: list[str]) -> list[Work]:
    sources_to_search = [ALL_SOURCES[n] for n in source_names if n in ALL_SOURCES]
    if not sources_to_search:
        sources_to_search = [ALL_SOURCES["mangadex"]]

    async def safe_search(source):
        try:
            return await asyncio.wait_for(source.search(query), timeout=15)
        except Exception:
            return []

    batches = await asyncio.gather(*[safe_search(s) for s in sources_to_search])
    all_results = []
    for batch in batches:
        all_results.extend(batch)

    deduped = _dedup(all_results)
    if not deduped:
        try:
            mangadex = ALL_SOURCES["mangadex"]
            deduped = await asyncio.wait_for(mangadex.search(query), timeout=15)
        except Exception:
            pass
    return deduped


async def get_chapters(source_name: str, work_id: str) -> list[Chapter]:
    source = ALL_SOURCES.get(source_name)
    if not source:
        source = ALL_SOURCES["mangadex"]
    try:
        return await asyncio.wait_for(source.get_chapters(work_id), timeout=20)
    except Exception:
        return []


async def get_pages(source_name: str, chapter_id: str) -> list[str]:
    source = ALL_SOURCES.get(source_name)
    if not source:
        source = ALL_SOURCES["mangadex"]
    try:
        return await asyncio.wait_for(source.get_pages(chapter_id), timeout=20)
    except Exception:
        return []
