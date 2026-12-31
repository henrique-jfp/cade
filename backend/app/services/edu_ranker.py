from app.models.schemas import TorrentResult
from app.services.edu_query_builder import (
    EduQueryPlan,
    is_paywall_domain,
    is_trusted_repo_domain,
    normalize_text,
)


def score_edu_result(item: TorrentResult, plan: EduQueryPlan) -> float:
    score = 0.0

    if item.is_verified_pdf:
        score += 40.0
    elif item.result_type == "direct_pdf":
        score += 20.0

    if item.is_official:
        score += 35.0
    elif is_trusted_repo_domain(item.source_domain or ""):
        score += 15.0

    if is_paywall_domain(item.source_domain or ""):
        score -= 50.0

    query_tokens = [t for t in normalize_text(plan.base_query).split() if len(t) >= 2]
    haystack = normalize_text(f"{item.title} {item.direct_url or ''} {item.snippet or ''}")

    if query_tokens:
        matched = sum(1 for tok in query_tokens if tok in haystack)
        ratio = matched / len(query_tokens)
        score += ratio * 25.0

    if plan.subject and item.subject and normalize_text(plan.subject) == normalize_text(item.subject):
        score += 15.0

    if plan.grade_level and item.grade_level and normalize_text(plan.grade_level) == normalize_text(item.grade_level):
        score += 15.0

    if item.size_bytes and item.size_bytes > 50_000:
        score += 5.0

    return round(score, 2)


def rank_edu_results(items: list[TorrentResult], plan: EduQueryPlan) -> list[TorrentResult]:
    for item in items:
        item.edu_score = score_edu_result(item, plan)

    return sorted(
        items,
        key=lambda x: (x.edu_score, 1 if x.is_verified_pdf else 0, 1 if x.is_official else 0),
        reverse=True,
    )
