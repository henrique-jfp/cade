import { useMemo, useState } from 'react'
import { resolveMagnet, searchInstant } from './api'
import { Header } from './components/Header'
import { SearchForm } from './components/SearchForm'
import { ResultCard } from './components/ResultCard'
import { VideoPlayer } from './components/VideoPlayer'
import { PdfViewer } from './components/PdfViewer'

const EDU_SUGGESTIONS = [
  'Rioeduca Matemática',
  'Rioeduca Geografia',
  'Rioeduca Língua Portuguesa',
  'Ciências 7º Ano',
  'História do Brasil ENEM',
]

function App() {
  const [query, setQuery] = useState('')
  const [mediaType, setMediaType] = useState('edu_pdf')
  const [subject, setSubject] = useState('all')
  const [grade, setGrade] = useState('all')
  const [officialOnly, setOfficialOnly] = useState(false)
  const [verifiedOnly, setVerifiedOnly] = useState(false)
  const [timeRange, setTimeRange] = useState('all')

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [warning, setWarning] = useState('')
  const [results, setResults] = useState([])
  const [sortBy, setSortBy] = useState('relevance')
  const [onlyInstant, setOnlyInstant] = useState(false)

  const [playerUrl, setPlayerUrl] = useState('')
  const [playerTitle, setPlayerTitle] = useState('')
  const [playerMode, setPlayerMode] = useState('video')
  const [pdfViewerUrl, setPdfViewerUrl] = useState('')
  const [pdfViewerTitle, setPdfViewerTitle] = useState('')
  const [resolvingHash, setResolvingHash] = useState('')

  function canUseVideoTag(url) {
    if (!url) return false
    const cleanUrl = url.split('?')[0].toLowerCase()
    return cleanUrl.endsWith('.mp4') || cleanUrl.endsWith('.webm') || cleanUrl.endsWith('.m3u8')
  }

  function getUploadedTimestamp(value) {
    if (!value) return 0
    const str = String(value).trim()
    const normalized = /^\d{4}$/.test(str) ? `${str}-01-01` : str
    const timestamp = Date.parse(normalized)
    return Number.isNaN(timestamp) ? 0 : timestamp
  }

  const filteredResults = useMemo(() => {
    if (mediaType === 'edu_pdf') {
      return results.filter((item) => {
        if (verifiedOnly && !item.is_verified_pdf) return false
        if (officialOnly && !item.is_official) return false
        return true
      })
    }
    if (!onlyInstant) return results
    return results.filter(item => item.instant_available)
  }, [results, onlyInstant, mediaType, verifiedOnly, officialOnly])

  const sortedResults = useMemo(() => {
    const copy = [...filteredResults]

    switch (sortBy) {
      case 'upload_desc':
        return copy.sort((a, b) => getUploadedTimestamp(b.uploaded_at) - getUploadedTimestamp(a.uploaded_at))
      case 'upload_asc':
        return copy.sort((a, b) => getUploadedTimestamp(a.uploaded_at) - getUploadedTimestamp(b.uploaded_at))
      case 'title_asc':
        return copy.sort((a, b) => (a.title || '').localeCompare(b.title || '', 'pt-BR', { sensitivity: 'base' }))
      case 'title_desc':
        return copy.sort((a, b) => (b.title || '').localeCompare(a.title || '', 'pt-BR', { sensitivity: 'base' }))
      case 'seeders_desc':
        return copy.sort((a, b) => (b.seeders || 0) - (a.seeders || 0))
      case 'seeders_asc':
        return copy.sort((a, b) => (a.seeders || 0) - (b.seeders || 0))
      case 'size_desc':
        return copy.sort((a, b) => (b.size_bytes || 0) - (a.size_bytes || 0))
      case 'size_asc':
        return copy.sort((a, b) => (a.size_bytes || 0) - (b.size_bytes || 0))
      default:
        return copy
    }
  }, [filteredResults, sortBy])

  async function executeSearch(searchQuery, overrideMediaType = mediaType, overrideOfficial = officialOnly) {
    if (!searchQuery.trim()) return

    setLoading(true)
    setError('')
    setWarning('')
    setPdfViewerUrl('')
    try {
      const data = await searchInstant(searchQuery, overrideMediaType, {
        subject,
        grade,
        officialOnly: overrideOfficial,
        verifiedOnly,
        timeRange,
      })
      setResults(data.items || [])
      setWarning(data.warning || '')
    } catch (err) {
      setError(err.message || 'Erro inesperado na busca')
    } finally {
      setLoading(false)
    }
  }

  function applyQuickMode(mode) {
    if (mode === 'edu_pdf') {
      setMediaType('edu_pdf')
      setOfficialOnly(false)
      return
    }
    if (mode === 'edu_official') {
      setMediaType('edu_pdf')
      setOfficialOnly(true)
      return
    }
    if (mode === 'books') {
      setMediaType('books')
      setOfficialOnly(false)
      return
    }
    if (mode === 'general') {
      setMediaType('all')
      setOfficialOnly(false)
    }
  }

  function onSuggestionClick(suggestion) {
    setMediaType('edu_pdf')
    setQuery(suggestion)
    executeSearch(suggestion, 'edu_pdf', officialOnly)
  }

  async function onSearch(event) {
    if (event) event.preventDefault()
    await executeSearch(query)
  }

  function onReadPdf(item) {
    const targetUrl = item?.direct_url || item?.magnet
    if (!targetUrl) return
    setPdfViewerTitle(item.title || 'Documento PDF')
    setPdfViewerUrl(targetUrl)
  }

  async function onWatch(item) {
    const magnet = item?.magnet
    if (!magnet) return

    if (magnet.startsWith('http://') || magnet.startsWith('https://')) {
      window.open(magnet, '_blank', 'noopener,noreferrer')
      return
    }

    setResolvingHash(item.item_id || item.infohash)
    try {
      const data = await resolveMagnet(magnet)
      if (data.success && data.stream_url) {
        setPlayerTitle(item?.title || data.filename || 'Player')
        setPlayerUrl(data.stream_url)
        setPlayerMode(canUseVideoTag(data.stream_url) ? 'video' : 'iframe')
        return
      }
    } catch (err) {
      // Ignorar falha RD
    } finally {
      setResolvingHash('')
    }

    await navigator.clipboard.writeText(magnet)
    alert('Link Magnet copiado para a área de transferência! Cole no seu cliente de Torrent.')
  }

  async function onDownload(item) {
    const target = item?.direct_url || item?.magnet
    if (!target) return

    if (target.startsWith('http://') || target.startsWith('https://')) {
      window.open(target, '_blank', 'noopener,noreferrer')
      return
    }

    setResolvingHash(item.item_id || item.infohash)
    try {
      const data = await resolveMagnet(target)
      const downloadTarget = data.download_url || data.stream_url
      if (data.success && downloadTarget) {
        const link = document.createElement('a')
        link.href = downloadTarget
        link.download = ''
        document.body.appendChild(link)
        link.click()
        link.remove()
        return
      }
    } catch (err) {
      // Ignorar falha RD
    } finally {
      setResolvingHash('')
    }

    await navigator.clipboard.writeText(target)
    alert('Link copiado para a área de transferência!')
  }

  async function onCopyMagnet(linkOrMagnet) {
    if (!linkOrMagnet) return
    await navigator.clipboard.writeText(linkOrMagnet)
    alert('Link copiado para a área de transferência!')
  }

  return (
    <main className="container">
      <Header />

      <section className="quick-modes">
        <h2>Modos de Busca</h2>
        <p className="quick-modes-note">Modo principal focado em apostilas, livros didáticos e PDFs de aulas.</p>
        <div className="quick-modes-grid">
          <button
            type="button"
            className={`quick-mode-card ${mediaType === 'edu_pdf' && !officialOnly ? 'active' : ''}`}
            onClick={() => applyQuickMode('edu_pdf')}
          >
            <span className="quick-mode-title">🎓 Aulas & PDFs Didáticos</span>
            <span className="quick-mode-desc">Rioeduca, apostilas, ENEM, livros e repositórios</span>
          </button>
          <button
            type="button"
            className={`quick-mode-card ${mediaType === 'edu_pdf' && officialOnly ? 'active' : ''}`}
            onClick={() => applyQuickMode('edu_official')}
          >
            <span className="quick-mode-title">🏛️ Fontes Oficiais (.gov.br)</span>
            <span className="quick-mode-desc">Somente portais públicos, MultiRio e eduCAPES</span>
          </button>
          <button
            type="button"
            className={`quick-mode-card ${mediaType === 'books' ? 'active' : ''}`}
            onClick={() => applyQuickMode('books')}
          >
            <span className="quick-mode-title">📚 Livros / EPUB</span>
            <span className="quick-mode-desc">E-books em formato EPUB/PDF com capas</span>
          </button>
          <button
            type="button"
            className={`quick-mode-card ${mediaType === 'all' ? 'active' : ''}`}
            onClick={() => applyQuickMode('general')}
          >
            <span className="quick-mode-title">🎬 Mídia / Torrents</span>
            <span className="quick-mode-desc">Busca ampla de filmes, séries, jogos e mídia</span>
          </button>
        </div>

        {mediaType === 'edu_pdf' && (
          <div className="edu-suggestions">
            <span className="suggestions-label">Sugestões rápidas:</span>
            {EDU_SUGGESTIONS.map((item) => (
              <button
                key={item}
                type="button"
                className="suggestion-chip"
                onClick={() => onSuggestionClick(item)}
              >
                {item}
              </button>
            ))}
          </div>
        )}
      </section>

      <SearchForm
        query={query}
        setQuery={setQuery}
        mediaType={mediaType}
        setMediaType={setMediaType}
        loading={loading}
        onSearch={onSearch}
        onlyInstant={onlyInstant}
        setOnlyInstant={setOnlyInstant}
        subject={subject}
        setSubject={setSubject}
        grade={grade}
        setGrade={setGrade}
        officialOnly={officialOnly}
        setOfficialOnly={setOfficialOnly}
        verifiedOnly={verifiedOnly}
        setVerifiedOnly={setVerifiedOnly}
        timeRange={timeRange}
        setTimeRange={setTimeRange}
      />

      {error && <p className="error">{error}</p>}
      {warning && <p className="warning">{warning}</p>}

      {results.length > 0 && (
        <section className="sort-controls" aria-label="Controles de ordenacao">
          <label htmlFor="sort-by">Ordenar por:</label>
          <select id="sort-by" value={sortBy} onChange={(e) => setSortBy(e.target.value)}>
            <option value="relevance">Relevância (padrão)</option>
            <option value="upload_desc">Últimos postados (mais recente)</option>
            <option value="upload_asc">Mais antigos (data)</option>
            <option value="size_desc">Tamanho (maior para menor)</option>
            <option value="size_asc">Tamanho (menor para maior)</option>
            <option value="title_asc">Ordem alfabética (A-Z)</option>
            <option value="title_desc">Ordem alfabética (Z-A)</option>
            {mediaType !== 'edu_pdf' && (
              <>
                <option value="seeders_desc">Seeders (maior para menor)</option>
                <option value="seeders_asc">Seeders (menor para maior)</option>
              </>
            )}
          </select>
          <span style={{ marginLeft: 'auto', fontSize: '12px', color: '#9ca3af' }}>
            Exibindo {sortedResults.length} resultados
          </span>
        </section>
      )}

      <PdfViewer
        pdfUrl={pdfViewerUrl}
        pdfTitle={pdfViewerTitle}
        onClose={() => { setPdfViewerUrl(''); setPdfViewerTitle(''); }}
      />

      <VideoPlayer
        playerUrl={playerUrl}
        playerTitle={playerTitle}
        playerMode={playerMode}
        onClose={() => { setPlayerUrl(''); setPlayerTitle(''); }}
      />

      <section className="results">
        {sortedResults.map((item) => {
          const itemKey = item.item_id || item.infohash || item.direct_url || item.title
          return (
            <ResultCard
              key={itemKey}
              item={item}
              isResolving={resolvingHash === itemKey}
              onWatch={onWatch}
              onDownload={onDownload}
              onCopyMagnet={onCopyMagnet}
              onReadPdf={onReadPdf}
            />
          )
        })}
        {results.length > 0 && sortedResults.length === 0 && (
          <p style={{ textAlign: 'center', padding: '40px', color: '#9ca3af' }}>
            Nenhum resultado corresponde aos filtros ativos. Tente desmarcar os filtros para ver todos os resultados.
          </p>
        )}
      </section>
    </main>
  )
}

export default App
