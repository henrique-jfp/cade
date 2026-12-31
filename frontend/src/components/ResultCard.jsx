import React from 'react';

export function ResultCard({ item, onWatch, onDownload, onCopyMagnet, onReadPdf, isResolving }) {
  const isEduPdf =
    item.result_type === 'direct_pdf' ||
    item.result_type === 'edu_page' ||
    item.category === 'PDF Educacional';
  const isBook = (item.category || '').toLowerCase() === 'books' || item.title.toLowerCase().includes('epub');

  if (isEduPdf) {
    const targetUrl = item.direct_url || item.magnet;

    return (
      <article className="card card-edu">
        <div className="card-top">
          <div className={`poster placeholder placeholder-pdf ${item.is_official ? 'placeholder-official' : ''}`}>
            <span className="pdf-icon-big">PDF</span>
            <span className="pdf-icon-sub">{item.subject || 'Aula'}</span>
          </div>

          <div className="meta">
            <h3>{item.title}</h3>

            <div className="badges">
              {item.is_verified_pdf ? (
                <span className="badge verified-pdf">📄 PDF Verificado</span>
              ) : item.result_type === 'direct_pdf' ? (
                <span className="badge direct-pdf">📎 Link PDF</span>
              ) : (
                <span className="badge edu-page">🌐 Página / Repositório</span>
              )}

              {item.is_official && <span className="badge official">🏛️ Oficial</span>}
              {item.subject && <span className="badge category">{item.subject}</span>}
              {item.grade_level && <span className="badge grade">{item.grade_level}</span>}
            </div>

            <p className="info-line">
              📍 {item.source_domain || item.source}
              {item.size_label && ` • 📦 ${item.size_label}`}
              {item.uploaded_at && ` • 📅 ${item.uploaded_at}`}
            </p>

            {item.snippet && <p className="synopsis">{item.snippet}</p>}
          </div>
        </div>

        <div className="actions">
          <button
            type="button"
            onClick={() => onReadPdf(item)}
            className="btn-read-pdf"
            title="Abrir PDF no leitor integrado"
          >
            👁️ Ler PDF
          </button>
          <button
            type="button"
            onClick={() => onDownload(item)}
            className="btn-primary-download"
            title="Baixar ou abrir arquivo PDF"
          >
            📥 Baixar PDF
          </button>
          <button
            type="button"
            onClick={() => onCopyMagnet(targetUrl)}
            className="btn-icon"
            title="Copiar link do PDF"
          >
            🔗 Copiar Link
          </button>
        </div>
      </article>
    );
  }

  return (
    <article className="card">
      <div className="card-top">
        {item.metadata?.poster_url ? (
          <img src={item.metadata.poster_url} alt={item.title} className="poster" />
        ) : (
          <div className={`poster placeholder placeholder-${(item.category || 'other').toLowerCase()}`}>
            {item.category || 'N/A'}
          </div>
        )}

        <div className="meta">
          <h3>{item.title}</h3>

          <div className="badges">
            {item.instant_available ? (
              <span className="badge instant">⚡ Instant RD</span>
            ) : (
              <span className="badge unverified">🧲 Torrent</span>
            )}
            {item.category && item.category !== 'Cam' && <span className="badge category">{item.category}</span>}
            {item.category === 'Cam' && <span className="badge cam-replay">📷 Cam Replay</span>}
          </div>

          <p className="info-line">
            {item.resolution || 'N/A'} • {item.size_label || 'N/A'}
          </p>

          <p className="info-line">
            ⬆ {item.seeders} seeders • ⬇ {item.leechers || 0} leechers
            {item.uploaded_at && ` • 📅 ${item.uploaded_at}`}
          </p>

          {item.metadata?.rating && (
            <p className="info-line">⭐ {item.metadata.rating.toFixed(1)}/10</p>
          )}

          {item.metadata?.genres && item.metadata.genres.length > 0 && (
            <p className="genres">{item.metadata.genres.join(', ')}</p>
          )}

          {item.metadata?.synopsis && <p className="synopsis">{item.metadata.synopsis}</p>}
        </div>
      </div>

      <div className="actions">
        {!isBook && (
          <button onClick={() => onWatch(item)} disabled={isResolving}>
            {item.instant_available ? '▶ Assistir' : '📥 Reproduzir'}
          </button>
        )}
        <button
          onClick={() => onDownload(item)}
          disabled={isResolving}
          className="btn-primary-download"
          title="Baixar arquivo ou obter link"
        >
          {isResolving ? '⏳ Processando...' : '📥 Baixar / Obter Link'}
        </button>
        <button
          onClick={() => onCopyMagnet(item.magnet)}
          disabled={isResolving}
          className="btn-icon"
          title="Copiar Link Magnet"
        >
          📋 Magnet
        </button>
      </div>
    </article>
  );
}
