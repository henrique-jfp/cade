from typing import Literal
from pydantic import BaseModel, Field


class TorrentResult(BaseModel):
    title: str
    infohash: str | None = None
    item_id: str | None = None
    result_type: Literal["torrent", "direct_pdf", "edu_page"] = "torrent"
    magnet: str | None = None
    direct_url: str | None = None
    source: str
    source_domain: str | None = None
    seeders: int = 0
    leechers: int = 0
    size_bytes: int | None = None
    size_label: str | None = None
    resolution: str | None = None
    category: str | None = None
    uploaded_at: str | None = None
    imdb_rating: float | None = None
    is_official: bool = False
    is_verified_pdf: bool = False
    subject: str | None = None
    grade_level: str | None = None
    snippet: str | None = None
    edu_score: float = 0.0


class Metadata(BaseModel):
    title: str | None = None
    year: str | None = None
    synopsis: str | None = None
    poster_url: str | None = None
    rating: float | None = None
    genres: list[str] = Field(default_factory=list)


class SearchResultItem(BaseModel):
    title: str
    source: str
    item_id: str = ""
    infohash: str | None = None
    result_type: Literal["torrent", "direct_pdf", "edu_page"] = "torrent"
    magnet: str | None = None
    direct_url: str | None = None
    source_domain: str | None = None
    seeders: int = 0
    leechers: int = 0
    size_bytes: int | None = None
    size_label: str | None = None
    resolution: str | None = None
    category: str | None = None
    uploaded_at: str | None = None
    instant_available: bool = True
    is_official: bool = False
    is_verified_pdf: bool = False
    subject: str | None = None
    grade_level: str | None = None
    snippet: str | None = None
    edu_score: float = 0.0
    metadata: Metadata = Field(default_factory=Metadata)


class SearchResponse(BaseModel):
    query: str
    total_found: int
    total_instant: int
    items: list[SearchResultItem]
    warning: str | None = None


class ResolveRequest(BaseModel):
    magnet: str


class ResolveResponse(BaseModel):
    success: bool
    stream_url: str | None = None
    download_url: str | None = None
    filename: str | None = None
    message: str | None = None
