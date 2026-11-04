import { useEffect, useRef, useState, type FormEvent } from "react";
import { listAreas, type Area } from "../api/areas";
import { ApiError } from "../api/client";
import {
  ACCEPTED_EXTENSIONS,
  MAX_FILE_BYTES,
  deleteDocument,
  downloadDocument,
  listDocuments,
  uploadDocument,
  type DocumentItem,
} from "../api/documents";
import { getMyPermissions } from "../api/permissions";
import "./DocumentsPage.css";

type Notice = { type: "success" | "error"; text: string } | null;

function errorMessage(error: unknown, fallback: string) {
  return error instanceof ApiError ? error.message : fallback;
}

function formatSize(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / (1024 * 1024)).toLocaleString("pt-BR", { maximumFractionDigits: 1 })} MB`;
}

function formatDate(value: string) {
  return new Date(value).toLocaleDateString("pt-BR");
}

function fileProblem(file: File | null) {
  if (!file) return "Escolha o arquivo do documento.";
  const extension = file.name.slice(file.name.lastIndexOf(".")).toLowerCase();
  if (!ACCEPTED_EXTENSIONS.includes(extension)) return "Envie um arquivo DOCX, TXT ou MD.";
  if (file.size > MAX_FILE_BYTES) return "O arquivo deve ter no máximo 10 MB.";
  return "";
}

function saveBlob(blob: Blob, fileName: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = fileName;
  link.click();
  URL.revokeObjectURL(url);
}

export function DocumentsPage() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [areas, setAreas] = useState<Area[]>([]);
  const [mine, setMine] = useState<Set<string>>(new Set());
  const [areaFilter, setAreaFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [attempt, setAttempt] = useState(0);
  const [notice, setNotice] = useState<Notice>(null);
  const [name, setName] = useState("");
  const [areaId, setAreaId] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);

  const canUpload = mine.has("documents.create");
  const canDelete = mine.has("documents.delete");
  const seesAll = mine.has("documents.view");

  useEffect(() => {
    let active = true;
    Promise.all([listDocuments(), listAreas(), getMyPermissions()])
      .then(([docs, areaList, permissions]) => {
        if (!active) return;
        setDocuments(docs);
        setAreas(areaList);
        setMine(new Set(permissions));
        setLoadError("");
      })
      .catch((error: unknown) => {
        if (active) setLoadError(errorMessage(error, "Não foi possível carregar a documentação."));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, [attempt]);

  function retry() {
    setLoading(true);
    setAttempt((value) => value + 1);
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    const problem = fileProblem(file);
    if (problem || !file) {
      setNotice({ type: "error", text: problem });
      return;
    }
    setUploading(true);
    setNotice(null);
    try {
      const created = await uploadDocument({ name: name.trim(), areaId, file });
      setDocuments((current) => [created, ...current]);
      setName("");
      setFile(null);
      if (fileInput.current) fileInput.current.value = "";
      const chunks = created.chunk_count === 1 ? "1 trecho" : `${created.chunk_count} trechos`;
      setNotice({ type: "success", text: `"${created.name}" enviado e dividido em ${chunks} para a busca.` });
    } catch (error) {
      setNotice({ type: "error", text: errorMessage(error, "Não foi possível enviar o documento.") });
    } finally {
      setUploading(false);
    }
  }

  async function download(item: DocumentItem) {
    setBusyId(item.id);
    setNotice(null);
    try {
      saveBlob(await downloadDocument(item.id), item.file_name);
    } catch (error) {
      setNotice({ type: "error", text: errorMessage(error, "Não foi possível baixar o arquivo.") });
    } finally {
      setBusyId(null);
    }
  }

  async function remove(item: DocumentItem) {
    if (!window.confirm(`Excluir "${item.name}"? Ele sai da base de conhecimento.`)) return;
    setBusyId(item.id);
    setNotice(null);
    try {
      await deleteDocument(item.id);
      setDocuments((current) => current.filter((doc) => doc.id !== item.id));
      setNotice({ type: "success", text: `"${item.name}" excluído.` });
    } catch (error) {
      setNotice({ type: "error", text: errorMessage(error, "Não foi possível excluir o documento.") });
    } finally {
      setBusyId(null);
    }
  }

  const visible = areaFilter ? documents.filter((doc) => doc.area_id === areaFilter) : documents;

  return (
    <main className="documents-page">
      <span className="documents-page__eyebrow">BASE DE CONHECIMENTO</span>
      <h1>Documentação</h1>
      <p className="documents-page__intro">
        {seesAll
          ? "Documentos de todas as áreas. Cada envio é dividido em trechos e passa pelo modelo de embeddings para a busca."
          : "Documentos da sua área."}
      </p>

      {loading && <p role="status">Carregando documentação...</p>}

      {!loading && loadError && (
        <div className="documents-page__notice documents-page__notice--error" role="alert">
          <span>{loadError}</span>
          <button type="button" onClick={retry}>Tentar novamente</button>
        </div>
      )}

      {notice && (
        <p className={`documents-page__notice documents-page__notice--${notice.type}`}
          role={notice.type === "error" ? "alert" : "status"}>
          {notice.text}
        </p>
      )}

      {!loading && !loadError && (
        <div className={canUpload ? "documents-page__layout" : undefined}>
          {canUpload && (
            <form className="documents-panel documents-form" onSubmit={submit} aria-label="Enviar documento">
              <h2>Enviar documento</h2>
              {areas.length === 0 ? (
                <p className="documents-page__empty">
                  Cadastre uma área antes de enviar documentos. <a href="/areas">Ir para Áreas</a>
                </p>
              ) : (
                <>
                  <label>
                    Nome do documento
                    <input value={name} onChange={(event) => setName(event.target.value)}
                      minLength={2} maxLength={150} required placeholder="Ex.: Política de férias" />
                  </label>
                  <label>
                    Área
                    <select value={areaId} onChange={(event) => setAreaId(event.target.value)} required>
                      <option value="">Selecione a área</option>
                      {areas.map((area) => <option key={area.id} value={area.id}>{area.name}</option>)}
                    </select>
                  </label>
                  <label>
                    Arquivo
                    <input ref={fileInput} type="file" accept={ACCEPTED_EXTENSIONS.join(",")}
                      onChange={(event) => setFile(event.target.files?.[0] ?? null)} />
                    <small>DOCX, TXT ou MD, até 10 MB.</small>
                  </label>
                  <button type="submit" disabled={uploading || name.trim().length < 2 || !areaId || !file}>
                    {uploading ? "Gerando embeddings..." : "Enviar documento"}
                  </button>
                </>
              )}
            </form>
          )}

          <section className="documents-panel" aria-label="Documentos">
            <div className="documents-panel__header">
              <h2>Documentos</h2>
              {seesAll && areas.length > 0 && (
                <label>
                  Filtrar por área
                  <select value={areaFilter} onChange={(event) => setAreaFilter(event.target.value)}>
                    <option value="">Todas as áreas</option>
                    {areas.map((area) => <option key={area.id} value={area.id}>{area.name}</option>)}
                  </select>
                </label>
              )}
            </div>

            {visible.length === 0 ? (
              <p className="documents-page__empty">
                {seesAll || canUpload ? "Nenhum documento enviado ainda." : "Ainda não há documentos da sua área."}
              </p>
            ) : (
              <div className="documents-table__wrapper">
                <table className="documents-table">
                  <thead>
                    <tr>
                      <th scope="col">Documento</th>
                      <th scope="col">Área</th>
                      <th scope="col">Tamanho</th>
                      <th scope="col">Trechos</th>
                      <th scope="col">Enviado em</th>
                      <th scope="col"><span className="documents-table__sr">Ações</span></th>
                    </tr>
                  </thead>
                  <tbody>
                    {visible.map((item) => (
                      <tr key={item.id}>
                        <th scope="row">
                          <strong>{item.name}</strong>
                          <small>{item.file_name}</small>
                        </th>
                        <td>{item.area_name}</td>
                        <td>{formatSize(item.size_bytes)}</td>
                        <td>{item.chunk_count}</td>
                        <td>{formatDate(item.created_at)}</td>
                        <td className="documents-table__actions">
                          <button type="button" disabled={busyId === item.id}
                            aria-label={`Baixar ${item.name}`} onClick={() => void download(item)}>
                            Baixar
                          </button>
                          {canDelete && (
                            <button type="button" className="documents-table__danger" disabled={busyId === item.id}
                              aria-label={`Excluir ${item.name}`} onClick={() => void remove(item)}>
                              Excluir
                            </button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </div>
      )}
    </main>
  );
}
