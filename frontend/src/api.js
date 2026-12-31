const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

async function throwWithApiDetail(response, fallbackMessage) {
  let detail = ''
  try {
    const data = await response.json()
    detail = data?.detail || ''
  } catch {
    detail = ''
  }
  throw new Error(detail || fallbackMessage)
}

export async function searchInstant(query, mediaType = 'edu_pdf', options = {}) {
  const url = new URL(`${API_BASE_URL}/api/search`)
  url.searchParams.set('q', query)
  url.searchParams.set('media_type', mediaType)

  if (options.subject && options.subject !== 'all') {
    url.searchParams.set('subject', options.subject)
  }
  if (options.grade && options.grade !== 'all') {
    url.searchParams.set('grade', options.grade)
  }
  if (options.officialOnly) {
    url.searchParams.set('official_only', 'true')
  }
  if (options.verifiedOnly) {
    url.searchParams.set('verified_only', 'true')
  }
  if (options.timeRange && options.timeRange !== 'all') {
    url.searchParams.set('time_range', options.timeRange)
  }

  const response = await fetch(url)
  if (!response.ok) {
    await throwWithApiDetail(response, 'Falha ao buscar resultados')
  }
  return response.json()
}

export function getPdfPreviewUrl(targetUrl) {
  if (!targetUrl) return ''
  const url = new URL(`${API_BASE_URL}/api/pdf/preview`)
  url.searchParams.set('url', targetUrl)
  return url.toString()
}

export async function resolveMagnet(magnet) {
  const response = await fetch(`${API_BASE_URL}/api/actions/resolve`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ magnet }),
  })

  if (!response.ok) {
    await throwWithApiDetail(response, 'Falha ao resolver link no Real-Debrid')
  }
  return response.json()
}
