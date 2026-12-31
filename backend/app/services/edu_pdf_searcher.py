import asyncio
import hashlib
import logging
import re
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup

from app.core.config import settings
from app.models.schemas import TorrentResult
from app.services.edu_query_builder import (
    EduQueryPlan,
    build_edu_queries,
    detect_grade,
    detect_subject,
    extract_domain,
    is_official_domain,
    is_paywall_domain,
)

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def _hash_url(url: str) -> str:
    return hashlib.sha1(url.strip().encode("utf-8")).hexdigest()


GENERIC_TITLES = (
    "pdf apresentacao do powerpoint",
    "apresentacao do powerpoint",
    "pdf material dos professores",
    "sem titulo",
)


def _humanize_pdf_title(title: str, url: str) -> str:
    clean_title = " ".join((title or "").split())
    lower_norm = clean_title.lower().replace("ã", "a").replace("ç", "c").replace("í", "i").replace("ú", "u")
    filename = url.split("?")[0].rstrip("/").split("/")[-1]
    if filename.lower().endswith(".pdf"):
        stem = filename[:-4].replace("_", " ").replace("-", " ")
        stem = re.sub(r"([0-9])(ANO)", r"\1º \2", stem, flags=re.IGNORECASE)
        stem = re.sub(r"MATERIALDOPROFESSOR", "Material do Professor", stem, flags=re.IGNORECASE)
        stem = re.sub(r"MATERIALDOALUNO", "Material do Aluno", stem, flags=re.IGNORECASE)
        stem = re.sub(r"INTEGRADO", "Integrado", stem, flags=re.IGNORECASE)
        stem = " ".join(stem.split())
        if not clean_title or any(g in lower_norm for g in GENERIC_TITLES) or len(clean_title) < 12:
            if stem and len(stem) >= 4:
                return f"{stem} ({clean_title})" if clean_title else stem
    return clean_title or filename or "Documento PDF"


YEAR_MONTH_RE = re.compile(r"/(20[12]\d)/(0[1-9]|1[0-2])(?:/|$)")
YEAR_RE = re.compile(r"\b(20[12]\d)\b")


def _extract_date_hint(published_date: str | None, url: str, title: str) -> str | None:
    if published_date:
        cleaned = str(published_date).strip()
        if len(cleaned) >= 10 and cleaned[4] == "-":
            return cleaned[:10]
        if len(cleaned) >= 4 and cleaned[:4].isdigit():
            return cleaned[:4]

    ym = YEAR_MONTH_RE.search(url or "")
    if ym:
        return f"{ym.group(1)}-{ym.group(2)}-01"

    m = YEAR_RE.search(f"{title or ''} {url or ''}")
    if m:
        return f"{m.group(1)}-01-01"

    return None


def _make_edu_result(
    title: str,
    url: str,
    source: str,
    snippet: str | None = None,
    plan: EduQueryPlan | None = None,
    size_bytes: int | None = None,
    size_label: str | None = None,
) -> TorrentResult | None:
    if not url or not (url.startswith("http://") or url.startswith("https://")):
        return None

    domain = extract_domain(url)
    if is_paywall_domain(domain):
        return None

    clean_title = _humanize_pdf_title(title, url)
    is_pdf_url = url.lower().split("?")[0].endswith(".pdf")
    official = is_official_domain(domain)

    combined_text = f"{clean_title} {snippet or ''} {url}"
    subject = detect_subject(combined_text)
    grade_level = detect_grade(combined_text)

    return TorrentResult(
        title=clean_title,
        infohash=None,
        item_id=_hash_url(url),
        result_type="direct_pdf" if is_pdf_url else "edu_page",
        magnet=url,
        direct_url=url,
        source=source,
        source_domain=domain,
        seeders=0,
        leechers=0,
        size_bytes=size_bytes,
        size_label=size_label,
        category="PDF Educacional",
        is_official=official,
        is_verified_pdf=False,
        subject=subject,
        grade_level=grade_level,
        snippet=" ".join((snippet or "").split())[:280] or None,
    )


async def search_searxng_pdf(
    query: str,
    plan: EduQueryPlan | None = None,
    limit: int = 25,
    time_range: str | None = None,
) -> list[TorrentResult]:
    if not settings.searxng_base_url:
        return []

    url = f"{settings.searxng_base_url.rstrip('/')}/search"
    params = {"q": query, "format": "json", "language": "pt-BR"}
    if time_range in {"day", "week", "month", "year"}:
        params["time_range"] = time_range
    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
            resp = await client.get(
                url,
                params=params,
                headers={"User-Agent": USER_AGENT},
            )
            if resp.status_code != 200:
                return []
            data = resp.json()
            items: list[TorrentResult] = []
            for raw in (data.get("results") or [])[:limit]:
                res_url = raw.get("url") or ""
                res_title = raw.get("title") or ""
                item = _make_edu_result(
                    title=res_title,
                    url=res_url,
                    source="searxng",
                    snippet=raw.get("content"),
                    plan=plan,
                )
                if item:
                    item.uploaded_at = _extract_date_hint(raw.get("publishedDate"), res_url, res_title)
                    items.append(item)
            return items
    except Exception as exc:
        logging.warning(f"SearXNG PDF search failed for '{query}': {exc}")
        return []


async def search_serper_pdf(
    query: str,
    plan: EduQueryPlan | None = None,
    limit: int = 20,
) -> list[TorrentResult]:
    if not settings.serper_api_key:
        return []

    url = "https://google.serper.dev/search"
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                url,
                headers={
                    "X-API-KEY": settings.serper_api_key,
                    "Content-Type": "application/json",
                },
                json={"q": query, "gl": "br", "hl": "pt-br", "num": limit},
            )
            if resp.status_code != 200:
                return []
            data = resp.json()
            items: list[TorrentResult] = []
            for raw in (data.get("organic") or [])[:limit]:
                item = _make_edu_result(
                    title=raw.get("title") or "",
                    url=raw.get("link") or "",
                    source="serper_google",
                    snippet=raw.get("snippet"),
                    plan=plan,
                )
                if item:
                    items.append(item)
            return items
    except Exception as exc:
        logging.warning(f"Serper PDF search failed for '{query}': {exc}")
        return []


async def search_educapes(
    query: str,
    plan: EduQueryPlan | None = None,
    limit: int = 15,
) -> list[TorrentResult]:
    base_url = "https://educapes.capes.gov.br"
    search_url = f"{base_url}/simple-search"
    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
            resp = await client.get(
                search_url,
                params={"query": query, "rpp": limit},
                headers={"User-Agent": USER_AGENT},
            )
            if resp.status_code != 200:
                return []

            soup = BeautifulSoup(resp.text, "html.parser")
            items: list[TorrentResult] = []
            seen_hrefs: set[str] = set()
            for link in soup.find_all("a", href=True):
                href = link["href"]
                if "/handle/" not in href or href in seen_hrefs:
                    continue
                seen_hrefs.add(href)
                title = link.get_text(" ", strip=True)
                if not title or len(title) < 3:
                    continue
                full_url = urljoin(base_url, href)
                item = _make_edu_result(
                    title=title,
                    url=full_url,
                    source="educapes",
                    snippet="Repositório oficial eduCAPES (CAPES/MEC)",
                    plan=plan,
                )
                if item:
                    items.append(item)
                if len(items) >= limit:
                    break
            return items
    except Exception as exc:
        logging.warning(f"eduCAPES search failed for '{query}': {exc}")
        return []


async def search_internet_archive_pdf(
    query: str,
    plan: EduQueryPlan | None = None,
    limit: int = 15,
) -> list[TorrentResult]:
    url = "https://archive.org/advancedsearch.php"
    ia_query = f"({query}) AND mediatype:texts"
    params = {
        "q": ia_query,
        "fl[]": ["identifier", "title", "description", "year", "language"],
        "rows": limit,
        "page": 1,
        "output": "json",
    }
    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
            resp = await client.get(url, params=params, headers={"User-Agent": USER_AGENT})
            if resp.status_code != 200:
                return []

            docs = (resp.json().get("response") or {}).get("docs") or []
            items: list[TorrentResult] = []
            for doc in docs:
                identifier = doc.get("identifier")
                if not identifier:
                    continue
                pdf_url = f"https://archive.org/download/{identifier}/{identifier}.pdf"
                title = doc.get("title") or identifier
                if isinstance(title, list):
                    title = title[0]
                desc = doc.get("description")
                if isinstance(desc, list):
                    desc = desc[0]
                year = doc.get("year")
                item = _make_edu_result(
                    title=str(title),
                    url=pdf_url,
                    source="internet_archive",
                    snippet=str(desc) if desc else "Acervo digital Internet Archive",
                    plan=plan,
                )
                if item:
                    if year:
                        item.uploaded_at = str(year)
                    items.append(item)
            return items
    except Exception as exc:
        logging.warning(f"Internet Archive PDF search failed for '{query}': {exc}")
        return []


async def search_openalex_pdf(
    query: str,
    plan: EduQueryPlan | None = None,
    limit: int = 15,
) -> list[TorrentResult]:
    url = "https://api.openalex.org/works"
    params = {
        "search": query,
        "filter": "is_oa:true",
        "per-page": limit,
    }
    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
            resp = await client.get(url, params=params, headers={"User-Agent": USER_AGENT})
            if resp.status_code != 200:
                return []

            results = resp.json().get("results") or []
            items: list[TorrentResult] = []
            for work in results:
                best_oa = work.get("best_oa_location") or {}
                oa_info = work.get("open_access") or {}
                target_url = best_oa.get("pdf_url") or oa_info.get("oa_url") or best_oa.get("landing_page_url")
                title = work.get("title") or work.get("display_name")
                if not target_url or not title:
                    continue

                pub_year = work.get("publication_year")
                source_name = ((best_oa.get("source") or {}).get("display_name")) or "OpenAlex OA"
                item = _make_edu_result(
                    title=str(title),
                    url=str(target_url),
                    source="openalex",
                    snippet=f"Material acadêmico aberto • {source_name}",
                    plan=plan,
                )
                if item:
                    if pub_year:
                        item.uploaded_at = str(pub_year)
                    items.append(item)
            return items
    except Exception as exc:
        logging.warning(f"OpenAlex PDF search failed for '{query}': {exc}")
        return []


async def search_all_edu_pdfs(
    query: str,
    subject: str | None = None,
    grade: str | None = None,
    official_only: bool = False,
    time_range: str | None = None,
    max_results: int = 60,
) -> tuple[list[TorrentResult], EduQueryPlan]:
    plan = build_edu_queries(query=query, subject=subject, grade=grade, official_only=official_only)

    tasks_spec = [
        search_educapes(plan.repo_query, plan=plan, limit=15),
    ]

    if not official_only:
        tasks_spec.append(search_internet_archive_pdf(plan.repo_query, plan=plan, limit=15))
        tasks_spec.append(search_openalex_pdf(plan.repo_query, plan=plan, limit=15))

    if settings.searxng_base_url:
        tasks_spec.append(search_searxng_pdf(plan.web_pdf_query, plan=plan, limit=25, time_range=time_range))
        tasks_spec.append(search_searxng_pdf(plan.official_pdf_query, plan=plan, limit=20, time_range=time_range))
    if settings.serper_api_key:
        tasks_spec.append(search_serper_pdf(plan.web_pdf_query, plan=plan, limit=20))
        tasks_spec.append(search_serper_pdf(plan.official_pdf_query, plan=plan, limit=15))

    async def _run_with_timeout(coro):
        try:
            return await asyncio.wait_for(coro, timeout=9.0)
        except Exception as exc:
            logging.warning(f"Edu PDF provider timed out or failed: {exc}")
            return []

    results_lists = await asyncio.gather(*[_run_with_timeout(c) for c in tasks_spec])

    unique: dict[str, TorrentResult] = {}
    for res_list in results_lists:
        for item in res_list:
            key = item.item_id or _hash_url(item.direct_url or item.title)
            if key not in unique:
                item.item_id = key
                unique[key] = item
            else:
                existing = unique[key]
                if not existing.snippet and item.snippet:
                    existing.snippet = item.snippet

    items = list(unique.values())
    if official_only:
        items = [i for i in items if i.is_official]

    return items[:max_results], plan
