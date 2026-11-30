import { useEffect, useState, type FormEvent } from "react";
import { ApiError } from "../api/client";
import { listEmployees, type Employee } from "../api/people";
import {
  addGroupMember,
  createGroup,
  deleteGroup,
  getMyPermissions,
  listGroups,
  listPermissionCatalog,
  removeGroupMember,
  setGroupPermissions,
  updateGroup,
  type PermissionActionName,
  type PermissionGroup,
  type PermissionModule,
} from "../api/permissions";
import "./PermissionsPage.css";

type Notice = { type: "success" | "error"; text: string } | null;

const ACTION_COLUMNS: { action: PermissionActionName; label: string }[] = [
  { action: "view", label: "Ver" },
  { action: "export", label: "Exportar" },
  { action: "create", label: "Cadastrar" },
  { action: "update", label: "Alterar" },
  { action: "delete", label: "Excluir" },
  { action: "answer", label: "Responder" },
];

// Grupo novo já nasce podendo responder, para ninguém perder isso ao entrar nele.
const NEW_GROUP_PERMISSIONS = ["assessments.answer"];

function errorMessage(error: unknown, fallback: string) {
  return error instanceof ApiError ? error.message : fallback;
}

function summary(group: PermissionGroup) {
  const permissions = group.permissions.length === 1 ? "1 permissão" : `${group.permissions.length} permissões`;
  const members = group.members.length === 1 ? "1 pessoa" : `${group.members.length} pessoas`;
  return `${permissions} · ${members}`;
}

function sameKeys(a: string[], b: Set<string>) {
  return a.length === b.size && a.every((key) => b.has(key));
}

interface EditorProps {
  group: PermissionGroup;
  catalog: PermissionModule[];
  employees: Employee[];
  canUpdate: boolean;
  canDelete: boolean;
  onChange: (group: PermissionGroup) => void;
  onDelete: (group: PermissionGroup) => void;
  onNotice: (notice: Notice) => void;
}

function GroupEditor({ group, catalog, employees, canUpdate, canDelete, onChange, onDelete, onNotice }: EditorProps) {
  const [name, setName] = useState(group.name);
  const [description, setDescription] = useState(group.description ?? "");
  const [checked, setChecked] = useState(() => new Set(group.permissions));
  const [newMemberId, setNewMemberId] = useState("");
  const [busy, setBusy] = useState(false);

  const memberIds = new Set(group.members.map((member) => member.id));
  const candidates = employees.filter((employee) => !memberIds.has(employee.id));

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
      onChange(await updateGroup(group.id, { name: name.trim(), description: description.trim() || null }));
      onNotice({ type: "success", text: "Grupo atualizado." });
    }, "Não foi possível salvar o grupo.");
  }

  function togglePermission(key: string) {
    setChecked((current) => {
      const next = new Set(current);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });
  }

  function savePermissions() {
    void run(async () => {
      const updated = await setGroupPermissions(group.id, [...checked]);
      setChecked(new Set(updated.permissions));
      onChange(updated);
      onNotice({ type: "success", text: "Permissões salvas." });
    }, "Não foi possível salvar as permissões.");
  }

  function addMember(event: FormEvent) {
    event.preventDefault();
    void run(async () => {
      onChange(await addGroupMember(group.id, newMemberId));
      setNewMemberId("");
      onNotice({ type: "success", text: "Pessoa adicionada ao grupo." });
    }, "Não foi possível adicionar a pessoa.");
  }

  function removeMember(memberId: string, memberName: string) {
    void run(async () => {
      onChange(await removeGroupMember(group.id, memberId));
      onNotice({ type: "success", text: `${memberName} saiu do grupo.` });
    }, "Não foi possível remover a pessoa.");
  }

  function remove() {
    if (!window.confirm(`Excluir o grupo "${group.name}"? As pessoas dele perdem estas permissões.`)) return;
    void run(async () => {
      await deleteGroup(group.id);
      onDelete(group);
    }, "Não foi possível excluir o grupo.");
  }

  return (
    <section className="permissions-editor" aria-label={`Grupo ${group.name}`}>
      <form className="permissions-form" onSubmit={saveDetails}>
        <h2>Dados do grupo</h2>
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
          {canDelete && <button type="button" className="permissions-form__danger" onClick={remove} disabled={busy}>Excluir grupo</button>}
        </div>
      </form>

      <div className="permissions-catalog">
        <h2>Permissões</h2>
        <div className="permissions-table__wrapper">
          <table className="permissions-table">
            <thead>
              <tr>
                <th scope="col">Rotina</th>
                {ACTION_COLUMNS.map(({ action, label }) => <th key={action} scope="col">{label}</th>)}
              </tr>
            </thead>
            <tbody>
              {catalog.map((module) => (
                <tr key={module.key}>
                  <th scope="row">{module.name}</th>
                  {ACTION_COLUMNS.map(({ action, label }) => {
                    const permission = module.actions.find((item) => item.action === action);
                    return (
                      <td key={action}>
                        {permission ? (
                          <input type="checkbox" checked={checked.has(permission.key)}
                            disabled={busy || !canUpdate} title={permission.description}
                            aria-label={`${module.name}: ${label}`}
                            onChange={() => togglePermission(permission.key)} />
                        ) : (
                          <span className="permissions-table__none" title="Não se aplica">—</span>
                        )}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {canUpdate && (
          <button type="button" onClick={savePermissions} disabled={busy || sameKeys(group.permissions, checked)}>
            Salvar permissões
          </button>
        )}
      </div>

      <div className="permissions-members">
        <h2>Membros</h2>
        {group.members.length === 0 ? (
          <p className="permissions-page__empty">Ninguém neste grupo ainda.</p>
        ) : (
          <ul>
            {group.members.map((member) => (
              <li key={member.id}>
                <span><strong>{member.full_name}</strong><small>{member.email}</small></span>
                {canUpdate && (
                  <button type="button" className="permissions-members__remove" disabled={busy}
                    aria-label={`Remover ${member.full_name} do grupo`}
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
                  <option key={employee.id} value={employee.id}>{employee.full_name} — {employee.email}</option>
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

export function PermissionsPage() {
  const [groups, setGroups] = useState<PermissionGroup[]>([]);
  const [catalog, setCatalog] = useState<PermissionModule[]>([]);
  const [mine, setMine] = useState<Set<string>>(new Set());
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [forbidden, setForbidden] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [notice, setNotice] = useState<Notice>(null);
  const [newName, setNewName] = useState("");
  const [newDescription, setNewDescription] = useState("");
  const [creating, setCreating] = useState(false);

  useEffect(() => {
    let active = true;
    Promise.all([listGroups(), listPermissionCatalog(), listEmployees(), getMyPermissions()])
      .then(([data, permissions, people, myPermissions]) => {
        if (!active) return;
        setGroups(data);
        setCatalog(permissions);
        setMine(new Set(myPermissions));
        setEmployees(people.filter((person) => person.is_active));
        setLoadError("");
        setSelectedId((current) => current ?? data[0]?.id ?? null);
      })
      .catch((error: unknown) => {
        if (!active) return;
        if (error instanceof ApiError && error.status === 403) setForbidden(true);
        else setLoadError(errorMessage(error, "Não foi possível carregar os grupos."));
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

  function replaceGroup(updated: PermissionGroup) {
    setGroups((current) => current.map((group) => (group.id === updated.id ? updated : group)));
  }

  function removeGroup(removed: PermissionGroup) {
    const rest = groups.filter((group) => group.id !== removed.id);
    setGroups(rest);
    setSelectedId(rest[0]?.id ?? null);
    setNotice({ type: "success", text: `Grupo "${removed.name}" excluído.` });
  }

  async function submitNewGroup(event: FormEvent) {
    event.preventDefault();
    setCreating(true);
    setNotice(null);
    try {
      const group = await createGroup({
        name: newName.trim(),
        description: newDescription.trim() || null,
        permissions: NEW_GROUP_PERMISSIONS,
      });
      setGroups((current) => [...current, group].sort((a, b) => a.name.localeCompare(b.name, "pt-BR")));
      setSelectedId(group.id);
      setNewName("");
      setNewDescription("");
      setNotice({ type: "success", text: `Grupo "${group.name}" criado.` });
    } catch (error) {
      setNotice({ type: "error", text: errorMessage(error, "Não foi possível criar o grupo.") });
    } finally {
      setCreating(false);
    }
  }

  const selected = groups.find((group) => group.id === selectedId) ?? null;

  return (
    <main className="permissions-page">
      <span className="permissions-page__eyebrow">ADMINISTRAÇÃO</span>
      <h1>Permissões</h1>
      <p className="permissions-page__intro">Organize as pessoas em grupos e defina o que cada grupo pode fazer.</p>

      {loading && <p role="status">Carregando grupos...</p>}

      {!loading && forbidden && (
        <p className="permissions-page__notice permissions-page__notice--error" role="alert">
          Você não tem permissão para gerenciar grupos e permissões.
        </p>
      )}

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

      {!loading && !forbidden && !loadError && (
        <div className="permissions-page__layout">
          <aside className="permissions-groups">
            <h2>Grupos</h2>
            {groups.length === 0 ? (
              <p className="permissions-page__empty">Nenhum grupo criado ainda.</p>
            ) : (
              <ul>
                {groups.map((group) => (
                  <li key={group.id}>
                    <button type="button" className="permissions-groups__item"
                      aria-current={group.id === selectedId ? "true" : undefined}
                      onClick={() => { setSelectedId(group.id); setNotice(null); }}>
                      <strong>{group.name}</strong>
                      <small>{summary(group)}</small>
                    </button>
                  </li>
                ))}
              </ul>
            )}

            {mine.has("permissions.create") && (
              <form className="permissions-form" onSubmit={submitNewGroup}>
                <h3>Novo grupo</h3>
                <label>
                  Nome do grupo
                  <input value={newName} onChange={(event) => setNewName(event.target.value)} minLength={2} maxLength={80} required />
                </label>
                <label>
                  Descrição (opcional)
                  <input value={newDescription} onChange={(event) => setNewDescription(event.target.value)} maxLength={500} />
                </label>
                <button type="submit" disabled={creating || newName.trim().length < 2}>
                  {creating ? "Criando..." : "Criar grupo"}
                </button>
              </form>
            )}
          </aside>

          {selected ? (
            <GroupEditor key={selected.id} group={selected} catalog={catalog} employees={employees}
              canUpdate={mine.has("permissions.update")} canDelete={mine.has("permissions.delete")}
              onChange={replaceGroup} onDelete={removeGroup} onNotice={setNotice} />
          ) : (
            <p className="permissions-page__empty">Crie um grupo para definir permissões.</p>
          )}
        </div>
      )}
    </main>
  );
}
