import { useEffect, useMemo, useState, type FormEvent } from "react";
import { listAreas, type Area } from "../api/areas";
import { ApiError } from "../api/client";
import { getOrgChart, updateOrganization, type OrgNode } from "../api/people";
import { getMyPermissions } from "../api/permissions";
import { buildTree, countDescendants, descendantsOf, type TreeNode } from "./orgTree";
import "./OrgChartPage.css";

type Notice = { type: "success" | "error"; text: string } | null;

// Uma cor por área, na ordem em que as áreas chegam.
const AREA_COLORS = ["#2f8f6b", "#3b6fb6", "#b5672b", "#8a4fb0", "#b83f5c", "#4a8a96", "#7a7f2a"];

function initials(name: string) {
  return name.split(/\s+/).filter(Boolean).slice(0, 2).map((part) => part[0].toUpperCase()).join("");
}

function errorMessage(error: unknown, fallback: string) {
  return error instanceof ApiError ? error.message : fallback;
}

interface BranchProps {
  node: TreeNode;
  areaColor: (areaId: string | null) => string;
  areaFilter: string;
  selectedId: string | null;
  collapsed: Set<string>;
  canEdit: boolean;
  onSelect: (id: string) => void;
  onToggle: (id: string) => void;
}

function Branch({ node, areaColor, areaFilter, selectedId, collapsed, canEdit, onSelect, onToggle }: BranchProps) {
  const { person, children } = node;
  const isCollapsed = collapsed.has(person.id);
  const team = countDescendants(node);
  const dimmed = Boolean(areaFilter) && person.area_id !== areaFilter;
  const card = (
    <>
      <span className="org-node__avatar" style={{ background: areaColor(person.area_id) }}>{initials(person.full_name)}</span>
      <span className="org-node__text">
        <strong>{person.full_name}</strong>
        <small>{person.position || "Cargo não informado"}</small>
        <span className="org-node__area" style={{ color: areaColor(person.area_id) }}>{person.area_name ?? "Sem área"}</span>
      </span>
    </>
  );

  return (
    <li>
      <div className={`org-node${dimmed ? " org-node--dimmed" : ""}${selectedId === person.id ? " org-node--selected" : ""}`}>
        {canEdit ? (
          <button type="button" className="org-node__card" onClick={() => onSelect(person.id)}
            aria-label={`Editar ${person.full_name}`} aria-pressed={selectedId === person.id}>
            {card}
          </button>
        ) : (
          <div className="org-node__card">{card}</div>
        )}
        {children.length > 0 && (
          <button type="button" className="org-node__toggle" onClick={() => onToggle(person.id)}
            aria-expanded={!isCollapsed}
            aria-label={`${isCollapsed ? "Mostrar" : "Recolher"} a equipe de ${person.full_name}`}>
            {isCollapsed ? `+${team}` : `−`} <span>{team === 1 ? "1 pessoa" : `${team} pessoas`}</span>
          </button>
        )}
      </div>
      {children.length > 0 && !isCollapsed && (
        <ul>
          {children.map((child) => (
            <Branch key={child.person.id} node={child} areaColor={areaColor} areaFilter={areaFilter}
              selectedId={selectedId} collapsed={collapsed} canEdit={canEdit} onSelect={onSelect} onToggle={onToggle} />
          ))}
        </ul>
      )}
    </li>
  );
}

interface EditorProps {
  person: OrgNode;
  people: OrgNode[];
  areas: Area[];
  onSaved: (person: OrgNode) => void;
  onClose: () => void;
  onNotice: (notice: Notice) => void;
}

function OrganizationEditor({ person, people, areas, onSaved, onClose, onNotice }: EditorProps) {
  const [areaId, setAreaId] = useState(person.area_id ?? "");
  const [managerId, setManagerId] = useState(person.manager_id ?? "");
  const [saving, setSaving] = useState(false);

  const below = descendantsOf(people, person.id);
  const managers = people.filter((item) => item.id !== person.id && !below.has(item.id));
  const unchanged = areaId === (person.area_id ?? "") && managerId === (person.manager_id ?? "");

  async function submit(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    onNotice(null);
    try {
      const saved = await updateOrganization(person.id, { area_id: areaId || null, manager_id: managerId || null });
      onSaved(saved);
      onNotice({ type: "success", text: `Organização de ${person.full_name} atualizada.` });
    } catch (error) {
      onNotice({ type: "error", text: errorMessage(error, "Não foi possível salvar.") });
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="org-editor" onSubmit={submit} aria-label={`Organização de ${person.full_name}`}>
      <div className="org-editor__title">
        <h2>{person.full_name}</h2>
        <small>{person.email}</small>
      </div>
      <label>
        Área
        <select value={areaId} onChange={(event) => setAreaId(event.target.value)}>
          <option value="">Sem área</option>
          {areas.map((area) => <option key={area.id} value={area.id}>{area.name}</option>)}
        </select>
      </label>
      <label>
        Supervisor direto
        <select value={managerId} onChange={(event) => setManagerId(event.target.value)}>
          <option value="">Sem supervisor (topo da árvore)</option>
          {managers.map((item) => <option key={item.id} value={item.id}>{item.full_name}</option>)}
        </select>
      </label>
      <div className="org-editor__actions">
        <button type="submit" disabled={saving || unchanged}>{saving ? "Salvando..." : "Salvar"}</button>
        <button type="button" className="org-editor__secondary" onClick={onClose}>Fechar</button>
      </div>
    </form>
  );
}

export function OrgChartPage() {
  const [people, setPeople] = useState<OrgNode[]>([]);
  const [areas, setAreas] = useState<Area[]>([]);
  const [canEdit, setCanEdit] = useState(false);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [attempt, setAttempt] = useState(0);
  const [notice, setNotice] = useState<Notice>(null);
  const [areaFilter, setAreaFilter] = useState("");
  const [historyDate, setHistoryDate] = useState("");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [collapsed, setCollapsed] = useState<Set<string>>(new Set());

  useEffect(() => {
    let active = true;
    Promise.all([getOrgChart(historyDate || undefined), listAreas(), getMyPermissions()])
      .then(([chart, areaList, permissions]) => {
        if (!active) return;
        setPeople(chart);
        setAreas(areaList);
        setCanEdit(!historyDate && permissions.includes("employees.update"));
        setLoadError("");
      })
      .catch((error: unknown) => {
        if (active) setLoadError(errorMessage(error, "Não foi possível carregar o organograma."));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, [attempt, historyDate]);

  const tree = useMemo(() => buildTree(people), [people]);
  const colors = useMemo(() => new Map(areas.map((area, index) => [area.id, AREA_COLORS[index % AREA_COLORS.length]])), [areas]);
  const areaColor = (areaId: string | null) => (areaId && colors.get(areaId)) || "#7b8794";
  const selected = people.find((person) => person.id === selectedId) ?? null;
  const withoutArea = people.filter((person) => !person.area_id).length;
  const withoutManager = tree.length;

  function retry() {
    setLoading(true);
    setAttempt((value) => value + 1);
  }

  function toggle(id: string) {
    setCollapsed((current) => {
      const next = new Set(current);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  function saved(updated: OrgNode) {
    setPeople((current) => current.map((person) => (person.id === updated.id ? updated : person)));
  }

  return (
    <main className="org-page">
      <span className="org-page__eyebrow">GESTÃO DE PESSOAS</span>
      <h1>Organograma</h1>
      <p className="org-page__intro">
        Estrutura da empresa por supervisor direto. A cor mostra a área de cada pessoa.
        {canEdit && " Clique em alguém para mudar a área ou o supervisor."}
      </p>

      {loading && <p role="status">Carregando organograma...</p>}

      {!loading && loadError && (
        <div className="org-page__notice org-page__notice--error" role="alert">
          <span>{loadError}</span>
          <button type="button" onClick={retry}>Tentar novamente</button>
        </div>
      )}

      {notice && (
        <p className={`org-page__notice org-page__notice--${notice.type}`} role={notice.type === "error" ? "alert" : "status"}>
          {notice.text}
        </p>
      )}

      {!loading && !loadError && (
        <>
          <div className="org-toolbar">
            <label>
              Ver organograma na data
              <input type="date" value={historyDate} onChange={(event) => {
                setLoading(true);
                setHistoryDate(event.target.value);
              }} />
            </label>
            <label>
              Destacar área
              <select value={areaFilter} onChange={(event) => setAreaFilter(event.target.value)}>
                <option value="">Todas as áreas</option>
                {areas.map((area) => <option key={area.id} value={area.id}>{area.name}</option>)}
              </select>
            </label>
            <ul className="org-toolbar__legend" aria-label="Áreas">
              {areas.map((area) => (
                <li key={area.id}><span style={{ background: areaColor(area.id) }} />{area.name}</li>
              ))}
            </ul>
            <p className="org-toolbar__summary">
              {people.length} pessoas · {withoutManager} no topo · {withoutArea} sem área
            </p>
          </div>

          {selected && canEdit && (
            <OrganizationEditor key={selected.id} person={selected} people={people} areas={areas}
              onSaved={saved} onClose={() => setSelectedId(null)} onNotice={setNotice} />
          )}

          {people.length === 0 ? (
            <p className="org-page__empty">Nenhum colaborador ativo ainda.</p>
          ) : (
            <section className="org-tree" aria-label="Árvore do organograma">
              <ul>
                {tree.map((node) => (
                  <Branch key={node.person.id} node={node} areaColor={areaColor} areaFilter={areaFilter}
                    selectedId={selectedId} collapsed={collapsed} canEdit={canEdit}
                    onSelect={(id) => { setSelectedId(id); setNotice(null); }} onToggle={toggle} />
                ))}
              </ul>
            </section>
          )}
        </>
      )}
    </main>
  );
}
