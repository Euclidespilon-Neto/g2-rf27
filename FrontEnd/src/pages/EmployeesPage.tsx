import { useEffect, useMemo, useState } from "react";
import { ApiError } from "../api/client";
import { listEmployees, setEmployeeActive, type Employee } from "../api/people";
import { Icon } from "../components/Icon";
import { usePermissions } from "../hooks/usePermissions";
import { EmployeeEditPanel } from "./EmployeeEditPanel";
import "./EmployeesPage.css";

type StatusFilter = "all" | "active" | "inactive";

function initials(name: string): string {
  return name.trim().split(/\s+/).slice(0, 2).map((part) => part[0]?.toUpperCase()).join("");
}

export function EmployeesPage() {
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState<StatusFilter>("all");
  const [attempt, setAttempt] = useState(0);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [notice, setNotice] = useState("");
  const [busyId, setBusyId] = useState<string | null>(null);
  const permissions = usePermissions();
  const canUpdate = permissions?.has("employees.update") ?? false;
  const canToggle = permissions?.has("employees.delete") ?? false;

  function replace(updated: Employee) {
    setEmployees((current) => current.map((item) => (item.id === updated.id ? { ...item, ...updated } : item)));
  }

  async function toggleActive(employee: Employee) {
    const deactivating = employee.is_active;
    if (deactivating && !window.confirm(`Desativar ${employee.full_name}? A pessoa não vai mais conseguir entrar.`)) return;
    setBusyId(employee.id);
    setError("");
    try {
      replace(await setEmployeeActive(employee.id, !deactivating));
      setNotice(`${employee.full_name} ${deactivating ? "desativado(a)" : "reativado(a)"}.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Não foi possível alterar a situação.");
    } finally {
      setBusyId(null);
    }
  }

  useEffect(() => {
    let active = true;
    listEmployees()
      .then((data) => {
        if (active) {
          setEmployees(data);
          setError("");
        }
      })
      .catch((requestError: unknown) => {
        if (active) setError(requestError instanceof ApiError ? requestError.message : "Não foi possível carregar os colaboradores.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, [attempt]);

  const visible = useMemo(() => {
    const term = search.trim().toLocaleLowerCase("pt-BR");
    return employees.filter((employee) => {
      const matchesStatus = filter === "all" || employee.is_active === (filter === "active");
      const matchesSearch = !term || [employee.full_name, employee.email, employee.area_name, employee.department, employee.position]
        .some((value) => value?.toLocaleLowerCase("pt-BR").includes(term));
      return matchesStatus && matchesSearch;
    });
  }, [employees, filter, search]);

  const activeCount = employees.filter((employee) => employee.is_active).length;

  return (
    <main className="employees-page">
      <div className="employees-page__heading">
        <div>
          <span className="employees-page__eyebrow">PESSOAS</span>
          <h1>Colaboradores</h1>
          <p>Consulte as pessoas cadastradas na organização.</p>
        </div>
        {permissions?.has("employees.create") && (
          <a className="employees-page__new" href="/employees/new"><Icon name="plus" size={18} /> Novo colaborador</a>
        )}
      </div>

      <div className="employees-page__summary" aria-label="Resumo dos colaboradores">
        <div><strong>{employees.length}</strong><span>Total cadastrado</span></div>
        <div><strong>{activeCount}</strong><span>Ativos</span></div>
        <div><strong>{employees.length - activeCount}</strong><span>Inativos</span></div>
      </div>

      {notice && <p className="employees-page__notice" role="status">{notice}</p>}

      {editingId && (
        <EmployeeEditPanel key={editingId} employeeId={editingId} onClose={() => setEditingId(null)}
          onSaved={(saved) => { replace(saved); setEditingId(null); setNotice(`Dados de ${saved.full_name} atualizados.`); }} />
      )}

      <section className="employees-page__panel" aria-label="Lista de colaboradores">
        <div className="employees-page__toolbar">
          <label className="employees-page__search">
            <span>Buscar colaboradores</span>
            <input type="search" value={search} onChange={(event) => setSearch(event.target.value)}
              placeholder="Nome, e-mail, cargo ou setor" />
          </label>
          <label className="employees-page__filter">
            <span>Situação</span>
            <select value={filter} onChange={(event) => setFilter(event.target.value as StatusFilter)}>
              <option value="all">Todos</option>
              <option value="active">Ativos</option>
              <option value="inactive">Inativos</option>
            </select>
          </label>
        </div>

        {loading ? <p className="employees-page__message" role="status">Carregando colaboradores...</p> : error ? (
          <div className="employees-page__message" role="alert">
            <p>{error}</p>
            <button type="button" onClick={() => { setLoading(true); setAttempt((value) => value + 1); }}>Tentar novamente</button>
          </div>
        ) : visible.length === 0 ? (
          <p className="employees-page__message">{employees.length === 0 ? "Ainda não há colaboradores cadastrados." : "Nenhum colaborador encontrado para esta busca."}</p>
        ) : (
          <div className="employees-page__table-wrap">
            <table className="employees-page__table">
              <thead><tr><th>Colaborador</th><th>Área</th><th>Cargo</th><th>Situação</th>{(canUpdate || canToggle) && <th><span className="employees-page__sr">Ações</span></th>}</tr></thead>
              <tbody>
                {visible.map((employee) => (
                  <tr key={employee.id}>
                    <td><div className="employees-page__person"><span className="employees-page__avatar" aria-hidden="true">{initials(employee.full_name)}</span><div><strong>{employee.full_name}</strong><small>{employee.email}</small></div></div></td>
                    <td>{employee.area_name || employee.department || "—"}</td>
                    <td>{employee.position || "—"}</td>
                    <td><span className={`employees-page__status${employee.is_active ? " employees-page__status--active" : ""}`}>{employee.is_active ? "Ativo" : "Inativo"}</span></td>
                    {(canUpdate || canToggle) && (
                      <td className="employees-page__actions">
                        {canUpdate && (
                          <button type="button" aria-label={`Editar ${employee.full_name}`}
                            onClick={() => { setNotice(""); setEditingId(employee.id); }}>Editar</button>
                        )}
                        {canToggle && (
                          <button type="button" disabled={busyId === employee.id}
                            className={employee.is_active ? "employees-page__danger" : undefined}
                            aria-label={`${employee.is_active ? "Desativar" : "Reativar"} ${employee.full_name}`}
                            onClick={() => void toggleActive(employee)}>
                            {employee.is_active ? "Desativar" : "Reativar"}
                          </button>
                        )}
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </main>
  );
}
