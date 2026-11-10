import { useEffect, useRef, useState } from "react";
import { ApiError } from "../api/client";
import { readDocument, type DocumentItem, type DocumentText } from "../api/documents";
import { DocumentMarkdown } from "../components/DocumentMarkdown/DocumentMarkdown";

interface ReaderProps {
  document: DocumentItem;
  onDownload: (item: DocumentItem) => void;
  onClose: () => void;
}

/** Janela para ler o documento na tela, sem baixar o arquivo. */
export function DocumentReader({ document: item, onDownload, onClose }: ReaderProps) {
  const [text, setText] = useState<DocumentText | null>(null);
  const [error, setError] = useState("");
  const closeButton = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    let active = true;
    readDocument(item.id)
      .then((result) => { if (active) setText(result); })
      .catch((err: unknown) => {
        if (active) setError(err instanceof ApiError ? err.message : "Não foi possível abrir o documento.");
      });
    return () => { active = false; };
  }, [item.id]);

  useEffect(() => {
    closeButton.current?.focus();
    const onKey = (event: KeyboardEvent) => { if (event.key === "Escape") onClose(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div className="document-reader__backdrop" onClick={onClose}>
      <div className="document-reader" role="dialog" aria-modal="true" aria-labelledby="document-reader-title"
        onClick={(event) => event.stopPropagation()}>
        <header className="document-reader__header">
          <div>
            <h2 id="document-reader-title">{item.name}</h2>
            <small>{item.file_name} · {item.area_name}</small>
          </div>
          <div className="document-reader__actions">
            <button type="button" onClick={() => onDownload(item)}>Baixar</button>
            <button type="button" ref={closeButton} className="document-reader__close" onClick={onClose}>Fechar</button>
          </div>
        </header>
        <div className="document-reader__body">
          {error ? (
            <p role="alert" className="documents-page__notice documents-page__notice--error">{error}</p>
          ) : !text ? (
            <p role="status">Abrindo documento...</p>
          ) : text.format === "markdown" ? (
            <DocumentMarkdown source={text.content} />
          ) : (
            <div className="document-reader__text">
              {text.content.split(/\n+/).filter((line) => line.trim()).map((line, index) => <p key={index}>{line}</p>)}
            </div>
          )}
          {text?.file_name.toLowerCase().endsWith(".docx") && (
            <p className="document-reader__hint">Texto do DOCX sem a formatação original. Para ver o layout, baixe o arquivo.</p>
          )}
        </div>
      </div>
    </div>
  );
}
