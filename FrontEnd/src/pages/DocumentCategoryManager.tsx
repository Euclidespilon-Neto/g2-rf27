import { useState, type FormEvent } from "react";
import { ApiError } from "../api/client";
import {
  createDocumentCategory,
  deleteDocumentCategory,
  renameDocumentCategory,
  type DocumentCategory,
} from "../api/documentCategories";

interface ManagerProps {
  categories: DocumentCategory[];
  can: { create: boolean; update: boolean; delete: boolean };
  onChanged: (message: string) => void;
  onClose: () => void;
}

function errorText(error: unknown, fallback: string) {
  return error instanceof ApiError ? error.message : fallback;
}

/** O RH cadastra, renomeia e exclui as categorias da documentação. */
export function DocumentCategoryManager({ categories, can, onChanged, onClose }: ManagerProps) {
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
    void run(async () => { await createDocumentCategory(name); setNewName(""); }, `Categoria "${name}" criada.`);
  }

  function rename(event: FormEvent, category: DocumentCategory) {
    event.preventDefault();
    const name = editName.trim();
    void run(async () => { await renameDocumentCategory(category.id, name); setEditingId(null); },
      `Categoria "${category.name}" agora se chama "${name}".`);
  }

  function remove(category: DocumentCategory) {
    if (!window.confirm(`Excluir a categoria "${category.name}"?`)) return;
    void run(() => deleteDocumentCategory(category.id), `Categoria "${category.name}" excluída.`);
  }

  return (
    <section className="documents-panel document-categories" aria-label="Categorias da documentação">
      <div className="document-categories__header">
        <h2>Categorias</h2>
        <button type="button" className="document-categories__secondary" onClick={onClose}>Fechar</button>
      </div>
      <p className="documents-page__empty">Quem envia um documento escolhe uma destas categorias.</p>

      {can.create && (
        <form className="document-categories__new" onSubmit={create}>
          <label>
            Nova categoria
            <input value={newName} maxLength={80} placeholder="Ex.: Segurança"
              onChange={(event) => setNewName(event.target.value)} />
          </label>
          <button type="submit" className="document-categories__primary" disabled={busy || newName.trim().length < 2}>Adicionar</button>
        </form>
      )}

      {categories.length === 0 ? (
        <p className="documents-page__empty">Nenhuma categoria cadastrada ainda.</p>
      ) : (
        <ul className="document-categories__list">
          {categories.map((category) => (
            <li key={category.id}>
              {editingId === category.id ? (
                <form className="document-categories__rename" onSubmit={(event) => rename(event, category)}>
                  <input value={editName} maxLength={80} aria-label={`Novo nome de ${category.name}`}
                    onChange={(event) => setEditName(event.target.value)} />
                  <button type="submit" className="document-categories__primary" disabled={busy || editName.trim().length < 2}>Salvar</button>
                  <button type="button" className="document-categories__secondary" onClick={() => setEditingId(null)}>Cancelar</button>
                </form>
              ) : (
                <>
                  <span>
                    <strong>{category.name}</strong>
                    <small>{category.documents === 1 ? "1 documento" : `${category.documents} documentos`}</small>
                  </span>
                  <span className="document-categories__actions">
                    {can.update && (
                      <button type="button" aria-label={`Renomear ${category.name}`}
                        onClick={() => { setEditingId(category.id); setEditName(category.name); }}>Renomear</button>
                    )}
                    {can.delete && (
                      <button type="button" className="documents-table__danger" aria-label={`Excluir ${category.name}`}
                        disabled={busy} onClick={() => remove(category)}>Excluir</button>
                    )}
                  </span>
                </>
              )}
            </li>
          ))}
        </ul>
      )}
      {error && <p className="documents-page__notice documents-page__notice--error" role="alert">{error}</p>}
    </section>
  );
}
