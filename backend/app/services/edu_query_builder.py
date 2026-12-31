import re
import unicodedata
from dataclasses import dataclass
from urllib.parse import urlparse


SUBJECT_KEYWORDS: dict[str, list[str]] = {
    "Matemática": ["matematica", "algebra", "geometria", "calculo", "trigonometria", "aritmetica"],
    "Português": ["portugues", "lingua portuguesa", "gramatica", "redacao", "literatura"],
    "Geografia": ["geografia", "cartografia", "geopolitica"],
    "História": ["historia", "historia do brasil", "historia geral"],
    "Ciências": ["ciencias", "ciencias da natureza"],
    "Física": ["fisica", "mecanica", "termodinamica", "eletromagnetismo", "optica"],
    "Química": ["quimica", "quimica organica", "estequiometria"],
    "Biologia": ["biologia", "genetica", "ecologia", "citologia"],
    "Inglês": ["ingles", "lingua inglesa", "english"],
    "Filosofia": ["filosofia"],
    "Sociologia": ["sociologia"],
    "Artes": ["artes", "arte", "educacao artistica"],
}

GRADE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("1º Ano EF", re.compile(r"\b1[oº]?\s*ano\b", re.IGNORECASE)),
    ("2º Ano EF", re.compile(r"\b2[oº]?\s*ano\b", re.IGNORECASE)),
    ("3º Ano EF", re.compile(r"\b3[oº]?\s*ano\b", re.IGNORECASE)),
    ("4º Ano EF", re.compile(r"\b4[oº]?\s*ano\b", re.IGNORECASE)),
    ("5º Ano EF", re.compile(r"\b5[oº]?\s*ano\b", re.IGNORECASE)),
    ("6º Ano EF", re.compile(r"\b6[oº]?\s*ano\b", re.IGNORECASE)),
    ("7º Ano EF", re.compile(r"\b7[oº]?\s*ano\b", re.IGNORECASE)),
    ("8º Ano EF", re.compile(r"\b8[oº]?\s*ano\b", re.IGNORECASE)),
    ("9º Ano EF", re.compile(r"\b9[oº]?\s*ano\b", re.IGNORECASE)),
    ("Ensino Médio", re.compile(r"\b(ensino\s*m[eé]dio|1[aª]\s*s[eé]rie|2[aª]\s*s[eé]rie|3[aª]\s*s[eé]rie)\b", re.IGNORECASE)),
    ("ENEM / Vestibular", re.compile(r"\b(enem|vestibular|fuvest|unicamp)\b", re.IGNORECASE)),
    ("EJA", re.compile(r"\b(eja|educacao de jovens e adultos)\b", re.IGNORECASE)),
]

OFFICIAL_DOMAIN_SUFFIXES = (".gov.br", ".edu.br", ".leg.br", ".org.br")
OFFICIAL_EXACT_DOMAINS = (
    "multirio.rj.gov.br",
    "rioeduca.net",
    "rio.rj.gov.br",
    "educapes.capes.gov.br",
    "portal.mec.gov.br",
    "dominiopublico.gov.br",
)
TRUSTED_REPO_DOMAINS = (
    "archive.org",
    "scielo.br",
    "openlibrary.org",
    "usp.br",
    "unicamp.br",
    "ufrj.br",
    "uff.br",
    "unesp.br",
    "ufmg.br",
)
PAYWALL_DOMAINS = (
    "passeidireto.com",
    "scribd.com",
    "pt.scribd.com",
    "studocu.com",
    "brainliest.com",
    "brainly.com.br",
)


def normalize_text(text: str) -> str:
    if not text:
        return ""
    nfkd = unicodedata.normalize("NFKD", text)
    ascii_str = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", ascii_str).strip().lower()


def extract_domain(url: str) -> str:
    try:
        host = (urlparse(url).hostname or "").lower()
        return host[4:] if host.startswith("www.") else host
    except Exception:
        return ""


def is_official_domain(domain: str) -> bool:
    if not domain:
        return False
    if domain in OFFICIAL_EXACT_DOMAINS or any(domain.endswith(f".{d}") for d in OFFICIAL_EXACT_DOMAINS):
        return True
    return domain.endswith(".gov.br") or domain.endswith(".edu.br")


def is_trusted_repo_domain(domain: str) -> bool:
    if not domain:
        return False
    return any(domain == d or domain.endswith(f".{d}") for d in TRUSTED_REPO_DOMAINS)


def is_paywall_domain(domain: str) -> bool:
    if not domain:
        return False
    return any(domain == d or domain.endswith(f".{d}") for d in PAYWALL_DOMAINS)


def detect_subject(text: str, explicit_subject: str | None = None) -> str | None:
    if explicit_subject and explicit_subject.strip() and explicit_subject.lower() != "all":
        return explicit_subject.strip()
    norm = normalize_text(text)
    for subject, keywords in SUBJECT_KEYWORDS.items():
        if any(kw in norm for kw in keywords):
            return subject
    return None


def detect_grade(text: str, explicit_grade: str | None = None) -> str | None:
    if explicit_grade and explicit_grade.strip() and explicit_grade.lower() != "all":
        return explicit_grade.strip()
    for label, pattern in GRADE_PATTERNS:
        if pattern.search(text or ""):
            return label
    return None


@dataclass
class EduQueryPlan:
    base_query: str
    web_pdf_query: str
    official_pdf_query: str
    repo_query: str
    subject: str | None
    grade_level: str | None


def build_edu_queries(
    query: str,
    subject: str | None = None,
    grade: str | None = None,
    official_only: bool = False,
) -> EduQueryPlan:
    parts = [query.strip()]
    detected_subject = detect_subject(query, subject)
    detected_grade = detect_grade(query, grade)

    norm_q = normalize_text(query)
    if subject and subject.lower() != "all" and normalize_text(subject) not in norm_q:
        parts.append(subject.strip())
    if grade and grade.lower() != "all" and normalize_text(grade) not in norm_q:
        parts.append(grade.strip())

    combined = " ".join(p for p in parts if p).strip()

    # Quote specific educational series names so search engines don't split them (e.g. "Rio" + "educa")
    quoted_combined = combined
    if "rioeduca" in norm_q and '"rioeduca"' not in norm_q:
        quoted_combined = re.sub(r"\brioeduca\b", '"Rioeduca"', combined, flags=re.IGNORECASE)

    if "rioeduca" in norm_q:
        official_site_filter = "(site:rio.rj.gov.br OR site:prefeitura.rio OR site:multirio.rj.gov.br)"
    else:
        official_site_filter = "(site:gov.br OR site:edu.br)"

    web_pdf_query = f"{quoted_combined} filetype:pdf"
    official_pdf_query = f"{quoted_combined} {official_site_filter} filetype:pdf"

    if official_only:
        web_pdf_query = official_pdf_query

    return EduQueryPlan(
        base_query=combined,
        web_pdf_query=web_pdf_query,
        official_pdf_query=official_pdf_query,
        repo_query=combined,
        subject=detected_subject,
        grade_level=detected_grade,
    )
