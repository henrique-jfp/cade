import React from 'react';

export function SearchForm({
  query,
  setQuery,
  mediaType,
  setMediaType,
  loading,
  onSearch,
  onlyInstant,
  setOnlyInstant,
  subject,
  setSubject,
  grade,
  setGrade,
  officialOnly,
  setOfficialOnly,
  verifiedOnly,
  setVerifiedOnly,
  timeRange,
  setTimeRange,
}) {
  const isEduMode = mediaType === 'edu_pdf';

  return (
    <form onSubmit={onSearch} className="search-form">
      <div className="search-row">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder={
            isEduMode
              ? 'Ex: Rioeduca Matemática, Rioeduca Geografia, Física ENEM...'
              : 'Buscar filme, série, livro (epub), game...'
          }
        />
        <select value={mediaType} onChange={(e) => setMediaType(e.target.value)}>
          <option value="edu_pdf">🎓 Aulas & PDFs Didáticos</option>
          <option value="books">📚 Livros (EPUB)</option>
          <option value="all">🌐 Tudo (Torrents)</option>
          <option value="movie">🎬 Filmes</option>
          <option value="series">📺 Séries</option>
          <option value="anime">⛩️ Anime</option>
          <option value="game">🎮 Jogos</option>
          <option value="music">🎵 Música</option>
          <option value="software">💻 Software</option>
          <option value="sports">⚽ Esportes</option>
          <option value="adult">🔞 Cam/Adulto</option>
        </select>
        <button type="submit" disabled={loading}>
          {loading ? 'Buscando...' : 'Buscar'}
        </button>
      </div>

      {isEduMode ? (
        <div className="edu-filters">
          <div className="edu-selects">
            <label>
              <span>Disciplina:</span>
              <select value={subject} onChange={(e) => setSubject(e.target.value)}>
                <option value="all">Todas</option>
                <option value="Matemática">Matemática</option>
                <option value="Português">Português</option>
                <option value="Geografia">Geografia</option>
                <option value="História">História</option>
                <option value="Ciências">Ciências</option>
                <option value="Física">Física</option>
                <option value="Química">Química</option>
                <option value="Biologia">Biologia</option>
                <option value="Inglês">Inglês</option>
                <option value="Filosofia">Filosofia</option>
                <option value="Sociologia">Sociologia</option>
                <option value="Artes">Artes</option>
              </select>
            </label>

            <label>
              <span>Ano / Nível:</span>
              <select value={grade} onChange={(e) => setGrade(e.target.value)}>
                <option value="all">Todos</option>
                <option value="1º ao 5º Ano">1º ao 5º Ano</option>
                <option value="6º Ano">6º Ano</option>
                <option value="7º Ano">7º Ano</option>
                <option value="8º Ano">8º Ano</option>
                <option value="9º Ano">9º Ano</option>
                <option value="Ensino Médio">Ensino Médio</option>
                <option value="ENEM">ENEM / Vestibular</option>
                <option value="EJA">EJA</option>
              </select>
            </label>

            <label>
              <span>Período:</span>
              <select value={timeRange} onChange={(e) => setTimeRange(e.target.value)}>
                <option value="all">Qualquer data</option>
                <option value="week">Última semana</option>
                <option value="month">Último mês</option>
                <option value="year">Último ano</option>
              </select>
            </label>
          </div>

          <div className="search-options">
            <label className="toggle-label">
              <input
                type="checkbox"
                checked={verifiedOnly}
                onChange={(e) => setVerifiedOnly(e.target.checked)}
              />
              <span>Apenas PDFs verificados (📄)</span>
            </label>

            <label className="toggle-label">
              <input
                type="checkbox"
                checked={officialOnly}
                onChange={(e) => setOfficialOnly(e.target.checked)}
              />
              <span>Apenas fontes oficiais (.gov.br / .edu.br)</span>
            </label>
          </div>
        </div>
      ) : (
        <div className="search-options">
          <label className="toggle-label">
            <input
              type="checkbox"
              checked={onlyInstant}
              onChange={(e) => setOnlyInstant(e.target.checked)}
            />
            <span>Mostrar apenas instantâneos (⚡ RD)</span>
          </label>
        </div>
      )}
    </form>
  );
}
