import asyncio
import hashlib
import logging

import httpx

from app.core.config import settings
from app.db.cache_repo import CacheRepository
from app.models.schemas import TorrentResult

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def _format_size(size_bytes: int | None) -> str | None:
    if not size_bytes or size_bytes <= 0:
        return None
    units = ["B", "KB", "MB", "GB"]
    size = float(size_bytes)
    idx = 0
    while size >= 1024 and idx < len(units) - 1:
        size /= 1024
        idx += 1
    return f"{size:.1f} {units[idx]}"


def _url_hash(url: str) -> str:
    return hashlib.sha1(url.strip().encode("utf-8")).hexdigest()


async def _probe_single_pdf(url: str, semaphore: asyncio.Semaphore) -> dict:
    async with semaphore:
        headers = {"User-Agent": USER_AGENT}
        try:
            async with httpx.AsyncClient(timeout=3.5, follow_redirects=True) as client:
                resp = await client.head(url, headers=headers)
                status = resp.status_code
                content_type = (resp.headers.get("content-type") or "").lower()
                content_length = resp.headers.get("content-length")
                final_url = str(resp.url)

                size_bytes = int(content_length) if content_length and content_length.isdigit() else None
                is_pdf = status < 400 and "application/pdf" in content_type

                # Fallback to partial GET if HEAD is blocked or content-type is ambiguous
                if status in {403, 405, 501} or (status < 400 and not is_pdf and "text/html" not in content_type):
                    get_headers = {**headers, "Range": "bytes=0-1023"}
                    get_resp = await client.get(url, headers=get_headers)
                    status = get_resp.status_code
                    final_url = str(get_resp.url)
                    content_type = (get_resp.headers.get("content-type") or "").lower()
                    if not size_bytes:
                        cl = get_resp.headers.get("content-length")
                        if cl and cl.isdigit():
                            size_bytes = int(cl)
                    chunk = get_resp.content[:16]
                    is_pdf = status < 400 and ("application/pdf" in content_type or chunk.startswith(b"%PDF-"))

                return {
                    "url": url,
                    "final_url": final_url,
                    "is_valid_pdf": is_pdf,
                    "content_type": content_type,
                    "size_bytes": size_bytes,
                    "status_code": status,
                }
        except Exception as exc:
            logging.debug(f"PDF probe failed for {url}: {exc}")
            return {
                "url": url,
                "final_url": url,
                "is_valid_pdf": False,
                "content_type": "",
                "size_bytes": None,
                "status_code": 0,
            }


async def verify_pdf_candidates(
    items: list[TorrentResult],
    cache_repo: CacheRepository,
    max_verify: int = 25,
) -> list[TorrentResult]:
    if not items:
        return items

    candidates = items[:max_verify]
    url_map = { _url_hash(item.direct_url): item for item in candidates if item.direct_url }
    if not url_map:
        return items

    cached = cache_repo.get_pdf_many(list(url_map.keys()), ttl_minutes=settings.pdf_cache_ttl_minutes)
    missing_hashes = [h for h in url_map if h not in cached]

    if missing_hashes:
        semaphore = asyncio.Semaphore(10)
        probe_tasks = [_probe_single_pdf(url_map[h].direct_url, semaphore) for h in missing_hashes]
        probe_results = await asyncio.gather(*probe_tasks)
        to_cache = {h: res for h, res in zip(missing_hashes, probe_results)}
        cache_repo.upsert_pdf_many(to_cache)
        cached.update(to_cache)

    verified_items: list[TorrentResult] = []
    for item in items:
        if not item.direct_url:
            verified_items.append(item)
            continue

        h = _url_hash(item.direct_url)
        info = cached.get(h)
        if not info:
            verified_items.append(item)
            continue

        status_code = info.get("status_code") or 0
        # Drop clearly dead 404/410 links when verified
        if status_code in {404, 410}:
            continue

        is_valid = bool(info.get("is_valid_pdf"))
        item.is_verified_pdf = is_valid
        if is_valid:
            item.result_type = "direct_pdf"
            if info.get("size_bytes"):
                item.size_bytes = info["size_bytes"]
                item.size_label = _format_size(info["size_bytes"])
        if info.get("final_url"):
            item.direct_url = info["final_url"]
            item.magnet = info["final_url"]

        verified_items.append(item)

    return verified_items
