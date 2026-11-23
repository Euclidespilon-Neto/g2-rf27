import { useEffect, useState } from "react";
import { listAreas, type Area } from "../api/areas";
import { apiDownload, ApiError } from "../api/client";
import { getMyPermissions } from "../api/permissions";
import "./ReportsPage.css";

type ExportKind = "goals" | "assessments" | "organization";

function saveCsv(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

export function ReportsPage() {
  const [areas, setAreas] = useState<Area[]>([]);
  const [permissions, setPermissions] = useState<Set<string>>(new Set());
  const [areaId, setAreaId] = useState("");
  const [busy, setBusy] = useState<ExportKind | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([listAreas(), getMyPermissions()])
      .then(([areaList, keys]) => {
        setAreas(areaList);
        setPermissions(new Set(keys));
      })
      .catch(() => setError("Não foi possível carregar as opções de relatório."))
      .finally(() => setLoading(false));
  }, []);

  const options: { kind: ExportKind; label: string; permission: string }[] = [
    { kind: "goals", label: "Metas", permission: "goals.export" },
    { kind: "assessments", label: "Avaliações 360°", permission: "assessments.export" },
    { kind: "organization", label: "Organograma", permission: "employees.export" },
  ];
  const available = options.filter(({ kind, permission }) => permissions.has(permission) &&
    (kind !== "assessments" || permissions.has("assessments.view")));

  async function download(kind: ExportKind) {
    setBusy(kind);
    setError("");
    try {
      const area = areaId ? `?area_id=${encodeURIComponent(areaId)}` : "";
      const blob = await apiDownload(`/reports/${kind}.csv${area}`);
      saveCsv(blob, `${kind}.csv`);
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : "Não foi possível exportar o relatório.");
    } finally {
      setBusy(null);
    }
  }

  return (
    <main className="documents-page">
      <h1>Relatórios</h1>
      <p>As exportações respeitam suas permissões e o escopo dos dados disponíveis.</p>
      <label>
        Filtrar por área
        <select value={areaId} onChange={(event) => setAreaId(event.target.value)}>
          <option value="">Todas as áreas permitidas</option>
          {areas.map((area) => <option key={area.id} value={area.id}>{area.name}</option>)}
        </select>
      </label>
      {error && <p role="alert">{error}</p>}
      {loading ? <p role="status">Carregando permissões...</p> : available.length ? available.map(({ kind, label }) => (
        <button key={kind} type="button" disabled={busy !== null} onClick={() => void download(kind)}>
          {busy === kind ? "Gerando CSV..." : `Exportar ${label}`}
        </button>
      )) : !error && <p>Você não tem permissão para exportar relatórios.</p>}
    </main>
  );
}
