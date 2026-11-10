import { useState, type FormEvent } from "react";
import { ApiError } from "../api/client";
import {
  createProcedureCategory,
  deleteProcedureCategory,
  renameProcedureCategory,
  type ProcedureCategory,
} from "../api/procedureCategories";

interface ManagerProps {
  categories: ProcedureCategory[];
  can: { create: boolean; update: boolean; delete: boolean };
  onChanged: (message: string) => void;
  onClose: () => void;
}

function errorText(error: unknown, fallback: string) {
  return error instanceof ApiError ? error.message : fallback;
}

/** O RH cadastra, renomeia e exclui as categorias dos procedimentos. */
export function ProcedureCategoryManager({ categories, can, onChanged, onClose }: ManagerProps) {
  const [newName, setNewName] = useState("");
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editName, setEditName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function run(action: () => Promise<unknown>, message: string) {
    setBusy(true);
    setError("");
    try {
      await action();
      onChanged(message);
    } catch (err) {
      setError(errorText(err, "Não foi possível salvar a categoria."));
    } finally {
      setBusy(false);
    }
  }

  function create(event: FormEvent) {
    event.preventDefault();
    const name = newName.trim();
    void run(async () => { await createProcedureCategory(name); setNewName(""); }, `Categoria "${name}" criada.`);
  }

  function rename(event: FormEvent, category: ProcedureCategory) {
    event.preventDefault();
    const name = editName.trim();
    void run(async () => { await renameProcedureCategory(category.id, name); setEditingId(null); },
      `Categoria "${category.name}" agora se chama "${name}".`);
  }

  function remove(category: ProcedureCategory) {
    if (!window.confirm(`Excluir a categoria "${category.name}"?`)) return;
    void run(() => deleteProcedureCategory(category.id), `Categoria "${category.name}" excluída.`);
  }

  return (
    <section className="procedures-panel procedure-categories" aria-label="Categorias de procedimentos">
      <div className="procedure-categories__header">
        <h2>Categorias</h2>
        <button type="button" className="procedures-page__secondary" onClick={onClose}>Fechar</button>
      </div>
      <p className="procedures-page__empty">Quem escreve um procedimento escolhe uma destas categorias.</p>

      {can.create && (
        <form className="procedure-categories__new" onSubmit={create}>
          <label>
            Nova categoria
            <input value={newName} maxLength={80} placeholder="Ex.: Segurança"
              onChange={(event) => setNewName(event.target.value)} />
          </label>
          <button type="submit" className="procedures-page__primary" disabled={busy || newName.trim().length < 2}>Adicionar</button>
        </form>
      )}

      {categories.length === 0 ? (
        <p className="procedures-page__empty">Nenhuma categoria cadastrada ainda.</p>
      ) : (
        <ul className="procedure-categories__list">
          {categories.map((category) => (
            <li key={category.id}>
              {editingId === category.id ? (
                <form className="procedure-categories__rename" onSubmit={(event) => rename(event, category)}>
                  <input value={editName} maxLength={80} aria-label={`Novo nome de ${category.name}`}
                    onChange={(event) => setEditName(event.target.value)} />
                  <button type="submit" className="procedures-page__primary" disabled={busy || editName.trim().length < 2}>Salvar</button>
                  <button type="button" className="procedures-page__secondary" onClick={() => setEditingId(null)}>Cancelar</button>
                </form>
              ) : (
                <>
                  <span>
                    <strong>{category.name}</strong>
                    <small>{category.procedures === 1 ? "1 procedimento" : `${category.procedures} procedimentos`}</small>
                  </span>
                  <span className="procedure-categories__actions">
                    {can.update && (
                      <button type="button" aria-label={`Renomear ${category.name}`}
                        onClick={() => { setEditingId(category.id); setEditName(category.name); }}>Renomear</button>
                    )}
                    {can.delete && (
                      <button type="button" className="procedures-reader__danger" aria-label={`Excluir ${category.name}`}
                        disabled={busy} onClick={() => remove(category)}>Excluir</button>
                    )}
                  </span>
                </>
              )}
            </li>
          ))}
        </ul>
      )}
      {error && <p className="procedures-page__notice procedures-page__notice--error" role="alert">{error}</p>}
    </section>
  );
}
