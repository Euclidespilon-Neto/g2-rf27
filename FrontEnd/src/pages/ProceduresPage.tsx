import { useEffect, useRef, useState, type FormEvent } from "react";
import { listAreas, type Area } from "../api/areas";
import { ApiError } from "../api/client";
import { getOrgChart, type OrgNode } from "../api/people";
import { listProcedureCategories, type ProcedureCategory } from "../api/procedureCategories";
import { getMyPermissions } from "../api/permissions";
import {
  PROCEDURE_STATUS_LABELS,
  approveProcedure,
  createProcedure,
  deleteProcedure,
  listAwaitingMyReview,
  listProcedures,
  rejectProcedure,
  submitProcedure,
  updateProcedure,
  type Procedure,
  type ProcedureFilters,
  type ProcedureInput,
} from "../api/procedures";
import { Icon, type IconName } from "../components/Icon";
import { ProcedureMarkdown } from "../components/ProcedureMarkdown/ProcedureMarkdown";
import { useCurrentUser } from "../hooks/useCurrentUser";
import { ProcedureCategoryManager } from "./ProcedureCategoryManager";
import "./ProceduresPage.css";

type Notice = { type: "success" | "error"; text: string } | null;
// "awaiting_me" mostra o que espera a minha aprovação.
type StatusFilter = ProcedureFilters["status"] | "awaiting_me";
type Draft = ProcedureInput & { id?: string };
type View = "write" | "preview" | "split";
type Edit = (value: string, start: number, end: number) => { value: string; start: number; end: number };

const EMPTY_DRAFT: Draft = { title: "", summary: "", category_id: null, area_id: null, content: "" };
const REVIEW_LABELS = { submitted: "Enviado para aprovação", approved: "Aprovado", rejected: "Devolvido" } as const;
const VIEWS: { id: View; label: string }[] = [
  { id: "write", label: "Escrever" },
  { id: "preview", label: "Pré-visualizar" },
  { id: "split", label: "Lado a lado" },
];
const POP_TEMPLATE = `# Objetivo
Descreva para que serve este procedimento.

## Responsáveis
- Quem executa:
- Quem aprova:

## Passo a passo
1. Primeiro passo
2. Segundo passo

## Checklist
- [ ] Conferir o resultado

> [!ATENÇÃO] Pontos de cuidado e exceções.
`;

function wrap(marker: string): Edit {
  return (value, start, end) => {
    const selected = value.slice(start, end) || "texto";
    const from = start + marker.length;
    return { value: value.slice(0, start) + marker + selected + marker + value.slice(end), start: from, end: from + selected.length };
  };
}

function prefixLines(prefix: (index: number) => string): Edit {
  return (value, start, end) => {
    const lineStart = value.lastIndexOf("\n", start - 1) + 1;
    const nextBreak = value.indexOf("\n", end);
    const lineEnd = nextBreak === -1 ? value.length : nextBreak;
    const block = value.slice(lineStart, lineEnd).split("\n").map((line, index) => prefix(index) + line).join("\n");
    return { value: value.slice(0, lineStart) + block + value.slice(lineEnd), start: lineStart, end: lineStart + block.length };
  };
}

const insertTemplate: Edit = (value, start, end) => ({
  value: value.slice(0, start) + POP_TEMPLATE + value.slice(end), start, end: start + POP_TEMPLATE.length,
});

const TOOLBAR: { label: string; icon: IconName; edit: Edit }[] = [
  { label: "Título 1", icon: "h1", edit: prefixLines(() => "# ") },
  { label: "Título 2", icon: "h2", edit: prefixLines(() => "## ") },
  { label: "Negrito", icon: "bold", edit: wrap("**") },
  { label: "Itálico", icon: "italic", edit: wrap("*") },
  { label: "Lista", icon: "list", edit: prefixLines(() => "- ") },
  { label: "Passos numerados", icon: "list-ordered", edit: prefixLines((index) => `${index + 1}. `) },
  { label: "Checklist", icon: "checklist", edit: prefixLines(() => "- [ ] ") },
  { label: "Bloco de atenção", icon: "alert", edit: prefixLines((index) => (index === 0 ? "> [!ATENÇÃO] " : "> ")) },
];

function errorMessage(error: unknown, fallback: string) {
  return error instanceof ApiError ? error.message : fallback;
}

function toDraft(procedure: Procedure): Draft {
  return {
    id: procedure.id,
    title: procedure.title,
    summary: procedure.summary ?? "",
    category_id: procedure.category_id ?? null,
    area_id: procedure.area_id,
    content: procedure.content,
  };
}

function StatusBadge({ status }: { status: Procedure["status"] }) {
  if (status === "published") return null;
  return <span className={`procedures-badge procedures-badge--${status}`}>{PROCEDURE_STATUS_LABELS[status]}</span>;
}

function downloadMarkdown(procedure: Procedure) {
  const blob = new Blob([`# ${procedure.title}\n\n${procedure.content}\n`], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `${procedure.title.replace(/[\\/:*?"<>|]+/g, "-")}.md`;
  link.click();
  URL.revokeObjectURL(url);
}

export function ProceduresPage() {
  const [procedures, setProcedures] = useState<Procedure[]>([]);
  const [areas, setAreas] = useState<Area[]>([]);
  const [mine, setMine] = useState<Set<string>>(new Set());
  const [filters, setFilters] = useState<ProcedureFilters>({ q: "", area_id: "", category_id: "", status: "" });
  const [categories, setCategories] = useState<ProcedureCategory[]>([]);
  const [managingCategories, setManagingCategories] = useState(false);
  const [categoriesKey, setCategoriesKey] = useState(0);
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("");
  const [people, setPeople] = useState<OrgNode[]>([]);
  const [awaitingIds, setAwaitingIds] = useState<Set<string>>(new Set());
  const [reloadKey, setReloadKey] = useState(0);
  const [rejecting, setRejecting] = useState(false);
  const [reason, setReason] = useState("");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [view, setView] = useState<View>("split");
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [notice, setNotice] = useState<Notice>(null);
  const [saving, setSaving] = useState(false);
  const editorRef = useRef<HTMLTextAreaElement>(null);
  const user = useCurrentUser();

  const canCreate = mine.has("procedures.create");
  const canCategories = {
    create: mine.has("procedure_categories.create"),
    update: mine.has("procedure_categories.update"),
    delete: mine.has("procedure_categories.delete"),
  };
  const managesCategories = canCategories.create || canCategories.update || canCategories.delete;
  // O RH (procedures.view) escolhe qualquer área e revisa qualquer etapa.
  const isHr = mine.has("procedures.view");
  const myArea = people.find((person) => person.id === user?.id) ?? null;
  const selected = procedures.find((procedure) => procedure.id === selectedId) ?? procedures[0] ?? null;
  const isAuthor = (procedure: Procedure) => procedure.created_by_id === user?.id;
  const canEdit = (procedure: Procedure) => mine.has("procedures.update") && (isHr || isAuthor(procedure));

  useEffect(() => {
    let active = true;
    Promise.all([listAreas(), getMyPermissions(), getOrgChart()])
      .then(([areaList, permissions, chart]) => {
        if (!active) return;
        setAreas(areaList);
        setMine(new Set(permissions));
        setPeople(chart);
      })
      .catch(() => undefined);
    return () => { active = false; };
  }, []);

  useEffect(() => {
    let active = true;
    const status = statusFilter === "awaiting_me" ? "" : statusFilter;
    Promise.all([
      statusFilter === "awaiting_me" ? listAwaitingMyReview() : listProcedures({ ...filters, status }),
      listAwaitingMyReview(),
    ])
      .then(([items, awaiting]) => {
        if (!active) return;
        setProcedures(items);
        setAwaitingIds(new Set(awaiting.map((item) => item.id)));
        setLoadError("");
      })
      .catch((error: unknown) => {
        if (active) setLoadError(errorMessage(error, "Não foi possível carregar os procedimentos."));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, [filters, statusFilter, reloadKey]);

  useEffect(() => {
    let active = true;
    listProcedureCategories()
      .then((items) => { if (active) setCategories(items); })
      .catch(() => undefined);
    return () => { active = false; };
  }, [categoriesKey]);

  function categoriesChanged(message: string) {
    setNotice({ type: "success", text: message });
    setCategoriesKey((value) => value + 1);
    setReloadKey((value) => value + 1);
  }

  function applyEdit(edit: Edit) {
    const textarea = editorRef.current;
    if (!textarea || !draft) return;
    const next = edit(draft.content, textarea.selectionStart, textarea.selectionEnd);
    setDraft({ ...draft, content: next.value });
    requestAnimationFrame(() => {
      textarea.focus();
      textarea.setSelectionRange(next.start, next.end);
    });
  }

  function openEditor(next: Draft) {
    setNotice(null);
    setManagingCategories(false);
    // Colaborador escreve sempre para a própria área.
    setDraft(isHr ? next : { ...next, area_id: myArea?.area_id ?? null });
  }

  function replace(saved: Procedure) {
    setProcedures((current) => [saved, ...current.filter((procedure) => procedure.id !== saved.id)]);
    setSelectedId(saved.id);
  }

  function statusMessage(saved: Procedure) {
    return saved.status === "published"
      ? `"${saved.title}" publicado.`
      : `"${saved.title}" enviado. ${PROCEDURE_STATUS_LABELS[saved.status]}${saved.current_reviewer_name ? `: ${saved.current_reviewer_name}` : ""}.`;
  }

  async function save(event: FormEvent, submit = false) {
    event.preventDefault();
    if (!draft) return;
    const { id, ...input } = draft;
    setSaving(true);
    setNotice(null);
    try {
      const payload = { ...input, title: input.title.trim() };
      let saved = id ? await updateProcedure(id, payload) : await createProcedure(payload);
      if (submit) saved = await submitProcedure(saved.id);
      replace(saved);
      setDraft(null);
      setNotice({ type: "success", text: submit ? statusMessage(saved) : `"${saved.title}" salvo como rascunho (v${saved.version}).` });
    } catch (error) {
      setNotice({ type: "error", text: errorMessage(error, "Não foi possível salvar o procedimento.") });
    } finally {
      setSaving(false);
    }
  }

  async function run(action: () => Promise<Procedure>, message: (saved: Procedure) => string) {
    setNotice(null);
    try {
      const saved = await action();
      replace(saved);
      setRejecting(false);
      setReason("");
      setReloadKey((value) => value + 1);
      setNotice({ type: "success", text: message(saved) });
    } catch (error) {
      setNotice({ type: "error", text: errorMessage(error, "Não foi possível concluir.") });
    }
  }

  async function remove(procedure: Procedure) {
    if (!window.confirm(`Excluir "${procedure.title}"? Esta ação não pode ser desfeita.`)) return;
    setNotice(null);
    try {
      await deleteProcedure(procedure.id);
      setProcedures((current) => current.filter((item) => item.id !== procedure.id));
      setSelectedId(null);
      setNotice({ type: "success", text: `"${procedure.title}" excluído.` });
    } catch (error) {
      setNotice({ type: "error", text: errorMessage(error, "Não foi possível excluir o procedimento.") });
    }
  }

  return (
    <main className="procedures-page">
      <span className="procedures-page__eyebrow">PROCEDIMENTOS INTERNOS</span>
      <h1>Procedimentos</h1>
      <p className="procedures-page__intro">
        Escreva como as coisas são feitas na sua área. Cada procedimento passa pelo seu gestor e depois pelo gerente antes de ser publicado.
      </p>

      {notice && (
        <p className={`procedures-page__notice procedures-page__notice--${notice.type}`}
          role={notice.type === "error" ? "alert" : "status"}>
          {notice.text}
        </p>
      )}

      <div className="procedures-page__layout">
        <aside className="procedures-panel procedures-sidebar">
          {canCreate && (
            <button type="button" className="procedures-page__primary" onClick={() => openEditor(EMPTY_DRAFT)}>
              <Icon name="plus" size={18} /> Novo procedimento
            </button>
          )}
          {managesCategories && (
            <button type="button" className="procedures-page__secondary"
              onClick={() => { setDraft(null); setManagingCategories(true); }}>
              Categorias
            </button>
          )}
          <label className="procedures-sidebar__search">
            <Icon name="search" size={16} />
            <input type="search" aria-label="Buscar procedimentos" placeholder="Buscar procedimentos"
              value={filters.q} onChange={(event) => setFilters({ ...filters, q: event.target.value })} />
          </label>
          <div className="procedures-sidebar__filters">
            <select aria-label="Filtrar por área" value={filters.area_id}
              onChange={(event) => setFilters({ ...filters, area_id: event.target.value })}>
              <option value="">Todas as áreas</option>
              {areas.map((area) => <option key={area.id} value={area.id}>{area.name}</option>)}
            </select>
            <select aria-label="Filtrar por categoria" value={filters.category_id ?? ""}
              onChange={(event) => setFilters({ ...filters, category_id: event.target.value })}>
              <option value="">Todas as categorias</option>
              {categories.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}
            </select>
            <select aria-label="Filtrar por status" value={statusFilter}
              onChange={(event) => setStatusFilter(event.target.value as StatusFilter)}>
              <option value="">Todos</option>
              <option value="awaiting_me">Aguardando minha aprovação{awaitingIds.size ? ` (${awaitingIds.size})` : ""}</option>
              {(Object.keys(PROCEDURE_STATUS_LABELS) as Procedure["status"][]).map((status) => (
                <option key={status} value={status}>{PROCEDURE_STATUS_LABELS[status]}</option>
              ))}
            </select>
          </div>

          {loading && <p role="status">Carregando procedimentos...</p>}
          {!loading && loadError && <p className="procedures-page__empty" role="alert">{loadError}</p>}
          {!loading && !loadError && procedures.length === 0 && (
            <p className="procedures-page__empty">Nenhum procedimento encontrado.</p>
          )}
          {procedures.length > 0 && (
            <ul className="procedures-list" aria-label="Procedimentos">
              {procedures.map((procedure) => (
                <li key={procedure.id}>
                  <button type="button" className="procedures-list__item"
                    aria-current={!draft && procedure.id === selected?.id ? "true" : undefined}
                    onClick={() => { setDraft(null); setSelectedId(procedure.id); }}>
                    <strong>{procedure.title}</strong>
                    <span className="procedures-badges">
                      {procedure.category && <span className="procedures-badge">{procedure.category}</span>}
                      <span className="procedures-badge">{procedure.area_name ?? "Geral"}</span>
                      <StatusBadge status={procedure.status} />
                      <span className="procedures-badge procedures-badge--version">v{procedure.version}</span>
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </aside>

        {managingCategories && !draft ? (
          <ProcedureCategoryManager categories={categories} can={canCategories}
            onChanged={categoriesChanged} onClose={() => setManagingCategories(false)} />
        ) : draft ? (
          <form className="procedures-panel procedures-editor" onSubmit={save}
            aria-label={draft.id ? "Editar procedimento" : "Novo procedimento"}>
            <div className="procedures-editor__fields">
              <label className="procedures-editor__wide">
                Título
                <input value={draft.title} maxLength={180} required
                  onChange={(event) => setDraft({ ...draft, title: event.target.value })} />
              </label>
              <label className="procedures-editor__wide">
                Resumo / objetivo curto
                <input value={draft.summary} maxLength={300}
                  onChange={(event) => setDraft({ ...draft, summary: event.target.value })} />
              </label>
              <label>
                Categoria
                <select value={draft.category_id ?? ""}
                  onChange={(event) => setDraft({ ...draft, category_id: event.target.value || null })}>
                  <option value="">Sem categoria</option>
                  {categories.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}
                </select>
              </label>
              <label>
                Área
                {isHr ? (
                  <select value={draft.area_id ?? ""}
                    onChange={(event) => setDraft({ ...draft, area_id: event.target.value || null })}>
                    <option value="">Geral (toda a organização)</option>
                    {areas.map((area) => <option key={area.id} value={area.id}>{area.name}</option>)}
                  </select>
                ) : (
                  <input value={myArea?.area_name ?? "Você ainda não está em nenhuma área"} readOnly
                    title="Você só pode escrever procedimentos da sua área." />
                )}
              </label>
            </div>

            <div className="procedures-editor__bar">
              {view !== "preview" && (
                <div className="procedures-editor__toolbar" role="toolbar" aria-label="Formatação">
                  {TOOLBAR.map((tool) => (
                    <button key={tool.label} type="button" aria-label={tool.label} title={tool.label}
                      onClick={() => applyEdit(tool.edit)}>
                      <Icon name={tool.icon} size={18} />
                    </button>
                  ))}
                  <button type="button" className="procedures-editor__template" onClick={() => applyEdit(insertTemplate)}>
                    <Icon name="file-plus" size={16} /> Inserir modelo de POP
                  </button>
                </div>
              )}
              <div className="procedures-editor__views">
                {VIEWS.map((option) => (
                  <button key={option.id} type="button" aria-pressed={view === option.id}
                    onClick={() => setView(option.id)}>
                    {option.label}
                  </button>
                ))}
              </div>
            </div>

            <div className={`procedures-editor__body procedures-editor__body--${view}`}>
              {view !== "preview" && (
                <label className="procedures-editor__content">
                  <span>Conteúdo</span>
                  <textarea ref={editorRef} value={draft.content} required spellCheck
                    placeholder="Escreva livremente. Use a barra acima para formatar."
                    onChange={(event) => setDraft({ ...draft, content: event.target.value })} />
                </label>
              )}
              {view !== "write" && (
                <section className="procedures-editor__preview" aria-label="Pré-visualização">
                  {draft.content.trim() ? <ProcedureMarkdown source={draft.content} />
                    : <p className="procedures-page__empty">A pré-visualização aparece aqui.</p>}
                </section>
              )}
            </div>

            <div className="procedures-editor__actions">
              <button type="submit" className="procedures-page__secondary"
                disabled={saving || !draft.title.trim() || !draft.content.trim()}>
                {saving ? "Salvando..." : "Salvar rascunho"}
              </button>
              <button type="button" className="procedures-page__primary"
                disabled={saving || !draft.title.trim() || !draft.content.trim()}
                onClick={(event) => void save(event, true)}>
                Enviar para aprovação
              </button>
              <button type="button" className="procedures-page__secondary" onClick={() => setDraft(null)}>
                Cancelar
              </button>
            </div>
          </form>
        ) : selected ? (
          <article className="procedures-panel procedures-reader" aria-labelledby="procedure-title">
            <header className="procedures-reader__header">
              <div>
                {selected.category && <span className="procedures-page__eyebrow">{selected.category}</span>}
                <h2 id="procedure-title">{selected.title}</h2>
                {selected.summary && <p className="procedures-reader__summary">{selected.summary}</p>}
                <div className="procedures-badges">
                  <span className="procedures-badge">{selected.area_name ?? "Geral"}</span>
                  <StatusBadge status={selected.status} />
                  <span className="procedures-badge procedures-badge--version">v{selected.version}</span>
                </div>
                <small className="procedures-reader__meta">
                  Atualizado {selected.updated_by_name ? `por ${selected.updated_by_name} ` : ""}
                  em {new Date(selected.updated_at).toLocaleDateString("pt-BR")}
                </small>
              </div>
              <div className="procedures-reader__actions">
                {canEdit(selected) && (
                  <button type="button" onClick={() => openEditor(toDraft(selected))}>
                    <Icon name="edit" size={16} /> Editar
                  </button>
                )}
                <button type="button" onClick={() => downloadMarkdown(selected)}>
                  <Icon name="download" size={16} /> Baixar .md
                </button>
                {canCreate && (
                  <button type="button"
                    onClick={() => openEditor({ ...toDraft(selected), id: undefined, title: `Cópia de ${selected.title}` })}>
                    <Icon name="copy" size={16} /> Duplicar
                  </button>
                )}
                {(mine.has("procedures.delete") || selected.created_by_id === user?.id) && (
                  <button type="button" className="procedures-reader__danger" onClick={() => void remove(selected)}>
                    <Icon name="trash" size={16} /> Excluir
                  </button>
                )}
              </div>
            </header>

            {(selected.status === "pending_supervisor" || selected.status === "pending_manager") && (
              <p className="procedures-flow procedures-flow--pending" role="status">
                {PROCEDURE_STATUS_LABELS[selected.status]}: {selected.current_reviewer_name ?? "RH"}.
                {" "}Depois do gestor, o gerente aprova, e então o procedimento é publicado.
              </p>
            )}
            {selected.status === "rejected" && (
              <p className="procedures-flow procedures-flow--rejected">
                <strong>Devolvido:</strong> {selected.rejection_reason}
              </p>
            )}
            {(selected.status === "draft" || selected.status === "rejected") && (isAuthor(selected) || isHr) && (
              <div className="procedures-flow__actions">
                <button type="button" className="procedures-page__primary"
                  onClick={() => void run(() => submitProcedure(selected.id), statusMessage)}>
                  {selected.status === "rejected" ? "Enviar de novo" : "Enviar para aprovação"}
                </button>
              </div>
            )}
            {awaitingIds.has(selected.id) && (
              <div className="procedures-flow procedures-flow--review" aria-label="Sua aprovação">
                <strong>Este procedimento espera a sua aprovação.</strong>
                {rejecting ? (
                  <>
                    <label>
                      Motivo da devolução
                      <textarea value={reason} rows={2} maxLength={500} onChange={(event) => setReason(event.target.value)} />
                    </label>
                    <div className="procedures-flow__actions">
                      <button type="button" className="procedures-reader__danger" disabled={reason.trim().length < 3}
                        onClick={() => void run(() => rejectProcedure(selected.id, reason.trim()), (saved) => `"${saved.title}" devolvido ao autor.`)}>
                        Confirmar devolução
                      </button>
                      <button type="button" className="procedures-page__secondary" onClick={() => setRejecting(false)}>Voltar</button>
                    </div>
                  </>
                ) : (
                  <div className="procedures-flow__actions">
                    <button type="button" className="procedures-page__primary"
                      onClick={() => void run(() => approveProcedure(selected.id), (saved) => saved.status === "published"
                        ? `"${saved.title}" aprovado e publicado.`
                        : `"${saved.title}" aprovado. Agora: ${PROCEDURE_STATUS_LABELS[saved.status]}${saved.current_reviewer_name ? ` (${saved.current_reviewer_name})` : ""}.`)}>
                      Aprovar
                    </button>
                    <button type="button" className="procedures-page__secondary" onClick={() => setRejecting(true)}>Devolver</button>
                  </div>
                )}
              </div>
            )}

            <ProcedureMarkdown source={selected.content} />

            {selected.reviews && selected.reviews.length > 0 && (
              <section className="procedures-history" aria-label="Histórico de aprovação">
                <h3>Histórico</h3>
                <ol>
                  {selected.reviews.map((review, index) => (
                    <li key={index}>
                      <strong>{REVIEW_LABELS[review.action]}</strong> por {review.reviewer_name ?? "—"}
                      {" "}em {new Date(review.created_at).toLocaleDateString("pt-BR")}
                      {review.comment && <span>: “{review.comment}”</span>}
                    </li>
                  ))}
                </ol>
              </section>
            )}
          </article>
        ) : (
          !loading && (
            <section className="procedures-panel procedures-page__placeholder">
              <Icon name="file-text" size={32} />
              <p>{statusFilter === "awaiting_me" ? "Nada esperando a sua aprovação."
                : canCreate ? "Crie o primeiro procedimento da sua área." : "Ainda não há procedimentos para consultar."}</p>
            </section>
          )
        )}
      </div>
    </main>
  );
}
