import { useEffect, useState, type FormEvent } from "react";
import {
  addAreaMember,
  createArea,
  deleteArea,
  listAreas,
  removeAreaMember,
  updateArea,
  type Area,
} from "../api/areas";
import { ApiError } from "../api/client";
import { listEmployees, type Employee } from "../api/people";
import { getMyPermissions } from "../api/permissions";
// Mesmo layout da tela de permissões: lista à esquerda, editor à direita.
import "./PermissionsPage.css";

type Notice = { type: "success" | "error"; text: string } | null;

function errorMessage(error: unknown, fallback: string) {
  return error instanceof ApiError ? error.message : fallback;
}

function membersLabel(area: Area) {
  return area.members.length === 1 ? "1 pessoa" : `${area.members.length} pessoas`;
}

interface EditorProps {
  area: Area;
  employees: Employee[];
  canUpdate: boolean;
  canDelete: boolean;
  onSaved: (area: Area) => void;
  onMembersChanged: () => Promise<void>;
  onDelete: (area: Area) => void;
  onNotice: (notice: Notice) => void;
}

function AreaEditor({ area, employees, canUpdate, canDelete, onSaved, onMembersChanged, onDelete, onNotice }: EditorProps) {
  const [name, setName] = useState(area.name);
  const [description, setDescription] = useState(area.description ?? "");
  const [newMemberId, setNewMemberId] = useState("");
  const [busy, setBusy] = useState(false);

  const candidates = employees.filter((employee) => employee.area_id !== area.id);

  async function run(action: () => Promise<void>, fallback: string) {
    setBusy(true);
    onNotice(null);
    try {
      await action();
    } catch (error) {
      onNotice({ type: "error", text: errorMessage(error, fallback) });
    } finally {
      setBusy(false);
    }
  }

  function saveDetails(event: FormEvent) {
    event.preventDefault();
    void run(async () => {
      onSaved(await updateArea(area.id, { name: name.trim(), description: description.trim() || null }));
      onNotice({ type: "success", text: "Área atualizada." });
    }, "Não foi possível salvar a área.");
  }

  function addMember(event: FormEvent) {
    event.preventDefault();
    const employee = employees.find((item) => item.id === newMemberId);
    void run(async () => {
      await addAreaMember(area.id, newMemberId);
      await onMembersChanged();
      setNewMemberId("");
      const moved = employee?.area_name ? ` Saiu de ${employee.area_name}.` : "";
      onNotice({ type: "success", text: `${employee?.full_name ?? "Pessoa"} agora faz parte de ${area.name}.${moved}` });
    }, "Não foi possível adicionar a pessoa.");
  }

  function removeMember(memberId: string, memberName: string) {
    void run(async () => {
      await removeAreaMember(area.id, memberId);
      await onMembersChanged();
      onNotice({ type: "success", text: `${memberName} saiu da área.` });
    }, "Não foi possível remover a pessoa.");
  }

  function remove() {
    if (!window.confirm(`Excluir a área "${area.name}"?`)) return;
    void run(async () => {
      await deleteArea(area.id);
      onDelete(area);
    }, "Não foi possível excluir a área.");
  }

  return (
    <section className="permissions-editor" aria-label={`Área ${area.name}`}>
      <form className="permissions-form" onSubmit={saveDetails}>
        <h2>Dados da área</h2>
        <label>
          Nome
          <input value={name} onChange={(event) => setName(event.target.value)} minLength={2} maxLength={80} required readOnly={!canUpdate} />
        </label>
        <label>
          Descrição
          <textarea value={description} onChange={(event) => setDescription(event.target.value)} maxLength={500} rows={2} readOnly={!canUpdate} />
        </label>
        <div className="permissions-form__actions">
          {canUpdate && <button type="submit" disabled={busy || name.trim().length < 2}>Salvar dados</button>}
          {canDelete && <button type="button" className="permissions-form__danger" onClick={remove} disabled={busy}>Excluir área</button>}
        </div>
      </form>

      <div className="permissions-members">
        <h2>Colaboradores</h2>
        {area.members.length === 0 ? (
          <p className="permissions-page__empty">Ninguém nesta área ainda.</p>
        ) : (
          <ul>
            {area.members.map((member) => (
              <li key={member.id}>
                <span><strong>{member.full_name}</strong><small>{member.email}</small></span>
                {canUpdate && (
                  <button type="button" className="permissions-members__remove" disabled={busy}
                    aria-label={`Remover ${member.full_name} da área`}
                    onClick={() => removeMember(member.id, member.full_name)}>
                    Remover
                  </button>
                )}
              </li>
            ))}
          </ul>
        )}
        {canUpdate && (
          <form className="permissions-form permissions-members__add" onSubmit={addMember}>
            <label>
              Adicionar pessoa
              <select value={newMemberId} onChange={(event) => setNewMemberId(event.target.value)} disabled={busy}>
                <option value="">Selecione um colaborador</option>
                {candidates.map((employee) => (
                  <option key={employee.id} value={employee.id}>
                    {employee.full_name}{employee.area_name ? ` — hoje em ${employee.area_name}` : ""}
                  </option>
                ))}
              </select>
            </label>
            <button type="submit" disabled={busy || !newMemberId}>Adicionar</button>
          </form>
        )}
      </div>
    </section>
  );
}

export function AreasPage() {
  const [areas, setAreas] = useState<Area[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [mine, setMine] = useState<Set<string>>(new Set());
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [attempt, setAttempt] = useState(0);
  const [notice, setNotice] = useState<Notice>(null);
  const [newName, setNewName] = useState("");
  const [newDescription, setNewDescription] = useState("");
  const [creating, setCreating] = useState(false);

  const canCreate = mine.has("areas.create");
  const canUpdate = mine.has("areas.update");

  useEffect(() => {
    let active = true;
    Promise.all([listAreas(), getMyPermissions()])
      .then(async ([data, permissions]) => {
        const allowed = new Set(permissions);
        // Só quem mexe nos membros precisa da lista de colaboradores.
        const people = allowed.has("areas.update") ? await listEmployees() : [];
        if (!active) return;
        setAreas(data);
        setMine(allowed);
        setEmployees(people.filter((person) => person.is_active));
        setLoadError("");
        setSelectedId((current) => current ?? data[0]?.id ?? null);
      })
      .catch((error: unknown) => {
        if (active) setLoadError(errorMessage(error, "Não foi possível carregar as áreas."));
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

  // Entrar numa área tira a pessoa da anterior, então recarrega tudo.
  async function reloadMembers() {
    const [data, people] = await Promise.all([listAreas(), listEmployees()]);
    setAreas(data);
    setEmployees(people.filter((person) => person.is_active));
  }

  function replaceArea(updated: Area) {
    setAreas((current) => current.map((area) => (area.id === updated.id ? updated : area)));
  }

  function removeArea(removed: Area) {
    const rest = areas.filter((area) => area.id !== removed.id);
    setAreas(rest);
    setSelectedId(rest[0]?.id ?? null);
    setNotice({ type: "success", text: `Área "${removed.name}" excluída.` });
  }

  async function submitNewArea(event: FormEvent) {
    event.preventDefault();
    setCreating(true);
    setNotice(null);
    try {
      const area = await createArea({ name: newName.trim(), description: newDescription.trim() || null });
      setAreas((current) => [...current, area].sort((a, b) => a.name.localeCompare(b.name, "pt-BR")));
      setSelectedId(area.id);
      setNewName("");
      setNewDescription("");
      setNotice({ type: "success", text: `Área "${area.name}" criada.` });
    } catch (error) {
      setNotice({ type: "error", text: errorMessage(error, "Não foi possível criar a área.") });
    } finally {
      setCreating(false);
    }
  }

  const selected = areas.find((area) => area.id === selectedId) ?? null;

  return (
    <main className="permissions-page">
      <span className="permissions-page__eyebrow">GESTÃO DE PESSOAS</span>
      <h1>Áreas da empresa</h1>
      <p className="permissions-page__intro">Cadastre as áreas e ligue cada colaborador à sua. A documentação também é separada por área.</p>

      {loading && <p role="status">Carregando áreas...</p>}

      {!loading && loadError && (
        <div className="permissions-page__notice permissions-page__notice--error" role="alert">
          <span>{loadError}</span>
          <button type="button" onClick={retry}>Tentar novamente</button>
        </div>
      )}

      {notice && (
        <p className={`permissions-page__notice permissions-page__notice--${notice.type}`}
          role={notice.type === "error" ? "alert" : "status"}>
          {notice.text}
        </p>
      )}

      {!loading && !loadError && (
        <div className="permissions-page__layout">
          <aside className="permissions-groups">
            <h2>Áreas</h2>
            {areas.length === 0 ? (
              <p className="permissions-page__empty">Nenhuma área criada ainda.</p>
            ) : (
              <ul>
                {areas.map((area) => (
                  <li key={area.id}>
                    <button type="button" className="permissions-groups__item"
                      aria-current={area.id === selectedId ? "true" : undefined}
                      onClick={() => { setSelectedId(area.id); setNotice(null); }}>
                      <strong>{area.name}</strong>
                      <small>{membersLabel(area)}</small>
                    </button>
                  </li>
                ))}
              </ul>
            )}

            {canCreate && (
              <form className="permissions-form" onSubmit={submitNewArea}>
                <h3>Nova área</h3>
                <label>
                  Nome da área
                  <input value={newName} onChange={(event) => setNewName(event.target.value)} minLength={2} maxLength={80} required />
                </label>
                <label>
                  Descrição (opcional)
                  <input value={newDescription} onChange={(event) => setNewDescription(event.target.value)} maxLength={500} />
                </label>
                <button type="submit" disabled={creating || newName.trim().length < 2}>
                  {creating ? "Criando..." : "Criar área"}
                </button>
              </form>
            )}
          </aside>

          {selected ? (
            <AreaEditor key={selected.id} area={selected} employees={employees}
              canUpdate={canUpdate} canDelete={mine.has("areas.delete")}
              onSaved={replaceArea} onMembersChanged={reloadMembers} onDelete={removeArea} onNotice={setNotice} />
          ) : (
            <p className="permissions-page__empty">Crie uma área para ligar os colaboradores a ela.</p>
          )}
        </div>
      )}
    </main>
  );
}
