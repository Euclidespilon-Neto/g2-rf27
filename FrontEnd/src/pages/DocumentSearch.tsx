import { useEffect, useRef, useState, type FormEvent } from "react";
import { ApiError } from "../api/client";
import { searchDocuments, type DocumentSearchResult } from "../api/documents";
import "./DocumentSearch.css";

interface DocumentSearchProps {
  /** Filtro de área escolhido na tela; vazio busca em todas as que a pessoa vê. */
  areaId?: string;
  onRead: (result: DocumentSearchResult) => void;
}

const MIN_QUESTION = 3;

function similarityText(value: number) {
  return `${Math.round(value * 100)}% parecido`;
}

/** Pergunta em linguagem natural e mostra os trechos mais parecidos dos documentos publicados. */
export function DocumentSearch({ areaId, onRead }: DocumentSearchProps) {
  const [question, setQuestion] = useState("");
  const [results, setResults] = useState<DocumentSearchResult[] | null>(null);
  const [searching, setSearching] = useState(false);
  const [error, setError] = useState("");
  const [searchedArea, setSearchedArea] = useState(areaId);
  // Número da busca que ainda vale; respostas de buscas anteriores são ignoradas.
  const latestSearch = useRef(0);

  // Trocou o filtro de área: os trechos da busca anterior não valem mais.
  if (searchedArea !== areaId) {
    setSearchedArea(areaId);
    setResults(null);
    setError("");
    setSearching(false);
  }

  useEffect(() => {
    // Uma busca que ainda estava carregando era da área anterior.
    latestSearch.current += 1;
  }, [areaId]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    const text = question.trim();
    if (text.length < MIN_QUESTION) return;
    const search = ++latestSearch.current;
    setSearching(true);
    setError("");
    try {
      const found = await searchDocuments(text, areaId);
      if (search === latestSearch.current) setResults(found);
    } catch (err) {
      if (search !== latestSearch.current) return;
      setResults(null);
      setError(err instanceof ApiError ? err.message : "Não foi possível buscar na documentação.");
    } finally {
      if (search === latestSearch.current) setSearching(false);
    }
  }

  function clear() {
    latestSearch.current += 1;
    setSearching(false);
    setQuestion("");
    setResults(null);
    setError("");
  }

  return (
    <section className="documents-panel document-search" aria-label="Pergunte à documentação">
      <h2>Pergunte à documentação</h2>
      <p className="document-search__hint">
        Escreva a dúvida do seu jeito. A busca compara o sentido da pergunta com os documentos publicados,
        sem sair do servidor da empresa.
      </p>
      <form className="document-search__form" role="search" aria-label="Buscar na documentação" onSubmit={submit}>
        <label>
          Sua pergunta
          <input value={question} onChange={(event) => setQuestion(event.target.value)}
            maxLength={4000} placeholder="Ex.: como faço o deploy?" />
        </label>
        <button type="submit" disabled={searching || question.trim().length < MIN_QUESTION}>
          {searching ? "Buscando..." : "Perguntar"}
        </button>
        {(results || error) && (
          <button type="button" className="document-search__clear" onClick={clear}>Limpar</button>
        )}
      </form>

      {error && <p className="documents-page__notice documents-page__notice--error" role="alert">{error}</p>}

      {results && (results.length === 0 ? (
        <p className="documents-page__empty" role="status">Nenhum trecho encontrado. Tente com outras palavras.</p>
      ) : (
        <ol className="document-search__results" aria-label="Trechos encontrados">
          {results.map((result, index) => (
            <li key={`${result.document_id}-${index}`}>
              <div className="document-search__meta">
                <strong>{result.document_name}</strong>
                <small>{result.area_name} · {similarityText(result.similarity)}</small>
              </div>
              <p>{result.content}</p>
              <button type="button" aria-label={`Abrir ${result.document_name}`} onClick={() => onRead(result)}>
                Ler documento
              </button>
            </li>
          ))}
        </ol>
      ))}
    </section>
  );
}
