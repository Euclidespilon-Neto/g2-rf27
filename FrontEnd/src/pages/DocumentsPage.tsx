import { useEffect, useRef, useState, type FormEvent } from "react";
import { listAreas, type Area } from "../api/areas";
import { getCurrentUser } from "../api/auth";
import { ApiError } from "../api/client";
import {
  ACCEPTED_EXTENSIONS,
  DOCUMENT_STATUS_LABELS,
  MAX_FILE_BYTES,
  deleteDocument,
  downloadDocument,
  listDocuments,
  replaceDocumentFile,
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

function sentMessage(item: DocumentItem) {
  const chunks = item.chunk_count === 1 ? "1 trecho" : `${item.chunk_count} trechos`;
  if (item.status === "published") return `"${item.name}" publicado e dividido em ${chunks} para a busca.`;
  return `"${item.name}" enviado para aprovação de ${item.current_reviewer_name ?? "RH"}.`;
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
  const [userId, setUserId] = useState("");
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
  const fixInput = useRef<HTMLInputElement>(null);
  const [fixing, setFixing] = useState<DocumentItem | null>(null);

  // Quem pode enviar para qualquer área escolhe; os outros enviam para a própria.
  const choosesArea = mine.has("documents.create");
  const seesAll = mine.has("documents.view");
  const myArea = areas.find((area) => area.members.some((member) => member.id === userId));
  const canDelete = (item: DocumentItem) =>
    mine.has("documents.delete") || (item.uploaded_by_id === userId && item.status !== "published");

  useEffect(() => {
    let active = true;
    Promise.all([listDocuments(), listAreas(), getMyPermissions(), getCurrentUser()])
      .then(([docs, areaList, permissions, me]) => {
        if (!active) return;
        setDocuments(docs);
        setAreas(areaList);
        setMine(new Set(permissions));
        setUserId(me.user.user_id);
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
      const created = await uploadDocument({ name: name.trim(), areaId: choosesArea ? areaId : undefined, file });
      setDocuments((current) => [created, ...current]);
      setName("");
      setFile(null);
      if (fileInput.current) fileInput.current.value = "";
      setNotice({ type: "success", text: sentMessage(created) });
    } catch (error) {
      setNotice({ type: "error", text: errorMessage(error, "Não foi possível enviar o documento.") });
    } finally {
      setUploading(false);
    }
  }

  function chooseFix(item: DocumentItem) {
    setFixing(item);
    fixInput.current?.click();
  }

  async function sendFix(fixed: File | null) {
    const item = fixing;
    if (fixInput.current) fixInput.current.value = "";
    if (!item || !fixed) return;
    const problem = fileProblem(fixed);
    if (problem) {
      setNotice({ type: "error", text: problem });
      return;
    }
    setBusyId(item.id);
    setNotice(null);
    try {
      const updated = await replaceDocumentFile(item.id, fixed);
      setDocuments((current) => current.map((doc) => (doc.id === updated.id ? updated : doc)));
      setNotice({ type: "success", text: sentMessage(updated) });
    } catch (error) {
      setNotice({ type: "error", text: errorMessage(error, "Não foi possível enviar o arquivo corrigido.") });
    } finally {
      setBusyId(null);
      setFixing(null);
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
          : "Documentos da sua área."}{" "}
        Um documento novo passa pelo gestor e pelo gerente de quem enviou antes de aparecer para a área e entrar na busca.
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
        <div className="documents-page__layout">
            <form className="documents-panel documents-form" onSubmit={submit} aria-label="Enviar documento">
              <h2>Enviar documento</h2>
              {choosesArea && areas.length === 0 ? (
                <p className="documents-page__empty">
                  Cadastre uma área antes de enviar documentos. <a href="/areas">Ir para Áreas</a>
                </p>
              ) : !choosesArea && !myArea ? (
                <p className="documents-page__empty">
                  Você ainda não está em nenhuma área. Fale com o RH para enviar documentos.
                </p>
              ) : (
                <>
                  <label>
                    Nome do documento
                    <input value={name} onChange={(event) => setName(event.target.value)}
                      minLength={2} maxLength={150} required placeholder="Ex.: Política de férias" />
                  </label>
                  {choosesArea ? (
                    <label>
                      Área
                      <select value={areaId} onChange={(event) => setAreaId(event.target.value)} required>
                        <option value="">Selecione a área</option>
                        {areas.map((area) => <option key={area.id} value={area.id}>{area.name}</option>)}
                      </select>
                    </label>
                  ) : (
                    <p className="documents-form__area">Área: <strong>{myArea?.name}</strong></p>
                  )}
                  <label>
                    Arquivo
                    <input ref={fileInput} type="file" accept={ACCEPTED_EXTENSIONS.join(",")}
                      onChange={(event) => setFile(event.target.files?.[0] ?? null)} />
                    <small>DOCX, TXT ou MD, até 10 MB.</small>
                  </label>
                  <button type="submit" disabled={uploading || name.trim().length < 2 || (choosesArea && !areaId) || !file}>
                    {uploading ? "Gerando embeddings..." : "Enviar documento"}
                  </button>
                </>
              )}
            </form>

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
                {seesAll || choosesArea ? "Nenhum documento enviado ainda." : "Ainda não há documentos da sua área."}
              </p>
            ) : (
              <div className="documents-table__wrapper">
                <table className="documents-table">
                  <thead>
                    <tr>
                      <th scope="col">Documento</th>
                      <th scope="col">Área</th>
                      <th scope="col">Situação</th>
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
                        <td className="documents-table__status">
                          <span className={`documents-status documents-status--${item.status}`}>
                            {DOCUMENT_STATUS_LABELS[item.status]}
                          </span>
                          {item.current_reviewer_name && <small>Com {item.current_reviewer_name}</small>}
                          {item.rejection_reason && <small>Motivo: {item.rejection_reason}</small>}
                        </td>
                        <td>{formatSize(item.size_bytes)}</td>
                        <td>{item.chunk_count}</td>
                        <td>{formatDate(item.created_at)}</td>
                        <td className="documents-table__actions">
                          <button type="button" disabled={busyId === item.id}
                            aria-label={`Baixar ${item.name}`} onClick={() => void download(item)}>
                            Baixar
                          </button>
                          {item.status === "rejected" && item.uploaded_by_id === userId && (
                            <button type="button" disabled={busyId === item.id}
                              aria-label={`Enviar arquivo corrigido de ${item.name}`} onClick={() => chooseFix(item)}>
                              Enviar corrigido
                            </button>
                          )}
                          {canDelete(item) && (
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
            <input ref={fixInput} type="file" hidden accept={ACCEPTED_EXTENSIONS.join(",")}
              aria-label="Arquivo corrigido" onChange={(event) => void sendFix(event.target.files?.[0] ?? null)} />
          </section>
        </div>
      )}
    </main>
  );
}
