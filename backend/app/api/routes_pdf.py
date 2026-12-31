import ipaddress
import socket
from urllib.parse import urlparse

import httpx
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse

router = APIRouter(prefix="/api/pdf", tags=["pdf"])

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def _validate_public_http_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise HTTPException(status_code=400, detail="URL inválida para preview de PDF.")

    hostname = parsed.hostname
    if hostname in {"localhost", "127.0.0.1", "::1"}:
        raise HTTPException(status_code=403, detail="Host não permitido.")

    try:
        addr_infos = socket.getaddrinfo(hostname, None)
        for info in addr_infos:
            ip_str = info[4][0]
            ip_obj = ipaddress.ip_address(ip_str)
            if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_reserved:
                raise HTTPException(status_code=403, detail="Endereço IP privado não permitido.")
    except HTTPException:
        raise
    except Exception:
        pass

    return url


@router.get("/preview")
async def preview_pdf(url: str = Query(..., min_length=8)):
    target_url = _validate_public_http_url(url)

    async def _stream_pdf():
        async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
            async with client.stream("GET", target_url, headers={"User-Agent": USER_AGENT}) as resp:
                if resp.status_code >= 400:
                    raise HTTPException(status_code=502, detail=f"Falha ao carregar PDF (status {resp.status_code}).")
                async for chunk in resp.aiter_bytes(chunk_size=65536):
                    yield chunk

    return StreamingResponse(
        _stream_pdf(),
        media_type="application/pdf",
        headers={
            "Content-Disposition": "inline",
            "Cache-Control": "public, max-age=3600",
        },
    )
