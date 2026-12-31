from fastapi import APIRouter, Depends, Query

from app.clients.google_books_client import GoogleBooksClient
from app.clients.tmdb_client import TmdbClient
from app.core.config import Settings
from app.db.cache_repo import CacheRepository
from app.models.schemas import Metadata, SearchResponse, SearchResultItem, TorrentResult
from app.services.cache_checker import CacheChecker
from app.services.edu_pdf_searcher import search_all_edu_pdfs
from app.services.edu_ranker import rank_edu_results
from app.services.pdf_verifier import verify_pdf_candidates
from app.services.real_deps import (
    get_cache_checker,
    get_cache_repo,
    get_google_books_client,
    get_settings,
    get_tmdb_client,
)
from app.services.result_ranker import rank_results
from app.services.torrent_searcher import search_all

router = APIRouter(prefix="/api", tags=["search"])


@router.get("/search", response_model=SearchResponse)
async def search(
    q: str = Query(..., min_length=1, description="Termo de busca"),
    media_type: str = Query("edu_pdf", description="edu_pdf|all|movie|series|game|music|software|adult|anime|books|epub|sports"),
    subject: str | None = Query(None, description="Disciplina escolar (ex: Matemática, Geografia)"),
    grade: str | None = Query(None, description="Ano/Série escolar (ex: 6º Ano, Ensino Médio)"),
    official_only: bool = Query(False, description="Filtrar apenas domínios oficiais (.gov.br / .edu.br)"),
    verified_only: bool = Query(False, description="Exibir apenas PDFs diretos verificados"),
    time_range: str | None = Query(None, description="Recência: day|week|month|year"),
    app_settings: Settings = Depends(get_settings),
    cache_checker: CacheChecker = Depends(get_cache_checker),
    cache_repo: CacheRepository = Depends(get_cache_repo),
    tmdb_client: TmdbClient = Depends(get_tmdb_client),
    google_books_client: GoogleBooksClient = Depends(get_google_books_client),
):
    normalized_media = (media_type or "edu_pdf").lower()

    if normalized_media == "edu_pdf":
        raw_items, plan = await search_all_edu_pdfs(
            query=q,
            subject=subject,
            grade=grade,
            official_only=official_only,
            time_range=time_range,
            max_results=app_settings.max_search_results,
        )
        verified_items = await verify_pdf_candidates(raw_items, cache_repo=cache_repo, max_verify=25)
        if verified_only:
            verified_items = [item for item in verified_items if item.is_verified_pdf]
        ranked_edu = rank_edu_results(verified_items, plan)

        response_items = [
            SearchResultItem(
                title=t.title,
                source=t.source,
                item_id=t.item_id or (t.direct_url or t.title),
                infohash=t.infohash,
                result_type=t.result_type,
                magnet=t.magnet,
                direct_url=t.direct_url,
                source_domain=t.source_domain,
                seeders=t.seeders,
                leechers=t.leechers,
                size_bytes=t.size_bytes,
                size_label=t.size_label,
                resolution=t.resolution,
                category=t.category,
                uploaded_at=t.uploaded_at,
                instant_available=t.is_verified_pdf,
                is_official=t.is_official,
                is_verified_pdf=t.is_verified_pdf,
                subject=t.subject,
                grade_level=t.grade_level,
                snippet=t.snippet,
                edu_score=t.edu_score,
                metadata=Metadata(
                    title=t.title,
                    year=t.uploaded_at,
                    synopsis=t.snippet,
                    genres=[g for g in [t.subject, t.grade_level, t.source_domain] if g],
                ),
            )
            for t in ranked_edu
        ]

        return SearchResponse(
            query=q,
            total_found=len(response_items),
            total_instant=len([i for i in response_items if i.is_verified_pdf]),
            items=response_items,
            warning=None,
        )

    torrents = await search_all(q, media_type=media_type, max_results=app_settings.max_search_results)
    ranked = rank_results(torrents)

    hashes = [t.infohash for t in ranked if t.infohash]
    cached_hashes: set[str] = set()
    warning: str | None = None

    if app_settings.real_debrid_api_key and hashes:
        try:
            cached_hashes = await cache_checker.filter_cached_hashes(hashes)
        except Exception:
            cached_hashes = set()

    instant_items: list[TorrentResult] = [t for t in ranked if t.infohash in cached_hashes]
    items_to_render = instant_items if instant_items else ranked

    metadata_map: dict[str, Metadata] = {}
    can_enrich_with_tmdb = normalized_media in {"movie", "series", "tv"}
    can_enrich_with_books = normalized_media in {"books", "epub"}

    if can_enrich_with_tmdb and app_settings.tmdb_api_key:
        for item in items_to_render[:5]:
            if item.title in metadata_map:
                continue
            md = await tmdb_client.search_metadata(item.title)
            metadata_map[item.title] = Metadata(**md) if md else Metadata(title=item.title)
    elif can_enrich_with_books:
        for item in items_to_render[:5]:
            if item.title in metadata_map:
                continue
            clean_title = item.title.replace(".epub", "").replace(".pdf", "").replace(".mobi", "")
            md = await google_books_client.search_metadata(clean_title)
            metadata_map[item.title] = Metadata(**md) if md else Metadata(title=item.title)

    response_items = [
        SearchResultItem(
            title=t.title,
            source=t.source,
            item_id=t.item_id or t.infohash or t.title,
            infohash=t.infohash,
            result_type=t.result_type,
            magnet=t.magnet,
            direct_url=t.direct_url,
            source_domain=t.source_domain,
            seeders=t.seeders,
            leechers=t.leechers,
            size_bytes=t.size_bytes,
            size_label=t.size_label,
            resolution=t.resolution,
            category=t.category,
            uploaded_at=t.uploaded_at,
            instant_available=(t.infohash in cached_hashes) if t.infohash else False,
            metadata=metadata_map.get(t.title, Metadata(title=t.title, rating=t.imdb_rating)),
        )
        for t in items_to_render
    ]

    return SearchResponse(
        query=q,
        total_found=len(ranked),
        total_instant=len([i for i in response_items if i.instant_available]),
        items=response_items,
        warning=warning,
    )

