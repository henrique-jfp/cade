import React from 'react';
import { getPdfPreviewUrl } from '../api';

export function PdfViewer({ pdfUrl, pdfTitle, onClose }) {
  if (!pdfUrl) return null;

  const proxiedUrl = getPdfPreviewUrl(pdfUrl);

  return (
    <section className="player-box pdf-viewer-box" aria-label="Leitor de PDF">
      <div className="player-header">
        <div>
          <strong>📄 {pdfTitle || 'Visualizador de PDF'}</strong>
        </div>
        <div className="pdf-viewer-actions">
          <a
            href={pdfUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="btn-secondary-link"
          >
            ↗ Abrir em nova aba
          </a>
          <button type="button" onClick={onClose}>
            Fechar
          </button>
        </div>
      </div>

      <iframe
        src={proxiedUrl}
        title={pdfTitle || 'Leitor de PDF'}
        className="pdf-iframe"
      />
    </section>
  );
}
