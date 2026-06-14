from .base import MangaSource, Work, Chapter
from .mangadex import MangaDexSource
from .suwayomi import SuwayomiSource
from .mihon import MihonSource
from .tachiyomiSY import TachiyomiSYSource
from .kotatsu import KotatsuSource
from .komikku import KomikkuSource
from .mangayomi import MangayomiSource
from .neko import NekoSource
from .extensions import ExtensionsSource

ALL_SOURCES: dict[str, MangaSource] = {
    "mangadex": MangaDexSource(),
    "suwayomi": SuwayomiSource(),
    "mihon": MihonSource(),
    "tachiyomiSY": TachiyomiSYSource(),
    "kotatsu": KotatsuSource(),
    "komikku": KomikkuSource(),
    "mangayomi": MangayomiSource(),
    "neko": NekoSource(),
    "extensions": ExtensionsSource(),
}

SOURCE_LABELS = {
    "mangadex": "MangaDex",
    "suwayomi": "Suwayomi",
    "mihon": "Mihon",
    "tachiyomiSY": "TachiyomiSY",
    "kotatsu": "Kotatsu",
    "komikku": "Komikku",
    "mangayomi": "Mangayomi",
    "neko": "Neko",
    "extensions": "Extensions",
}
