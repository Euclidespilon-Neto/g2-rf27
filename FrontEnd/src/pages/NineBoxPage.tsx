import { useEffect, useState, type FormEvent } from "react";

import { getCurrentUser } from "../api/auth";
import { Icon } from "../components/Icon";
import { getOrgChart } from "../api/people";
import { getMyPermissions } from "../api/permissions";
import { createPotential, listNineBox, type NineBoxEntry } from "../api/assessments";
import {
  BAND_LABELS,
  BAND_RANGES,
  BEHAVIORAL_WEIGHT,
  MAX_PENALTY,
  MISSING_LABELS,
  OKR_WEIGHT,
  PENALTY_PER_ABSENCE,
  QUADRANTS,
  QUADRANT_BY_NAME,
  bandOf,
  breakdownOf,
  formatScore,
  type Band,
  type QuadrantInfo,
} from "./nineBox";
import "./GoalsPage.css";
import "./NineBoxPage.css";

const POTENTIAL_FIELDS = [
  { name: "learning_agility", label: "Agilidade de aprendizado", hint: "Aprende rápido e aplica o que aprendeu em situações novas." },
  { name: "leadership", label: "Liderança", hint: "Influencia, orienta e mobiliza as pessoas ao redor." },
  { name: "ambition", label: "Ambição", hint: "Quer crescer e assumir responsabilidades maiores." },
] as const;

const initialPotential = { learning_agility: 3, leadership: 3, ambition: 3 };
const BANDS_DOWN: Band[] = ["high", "medium", "low"];
const BANDS_UP: Band[] = ["low", "medium", "high"];

function initials(name: string) {
  return name.split(/\s+/).filter(Boolean).slice(0, 2).map((part) => part[0].toUpperCase()).join("");
}

interface EmployeeOption {
  id: string;
  full_name: string;
}

interface PageData {
  canAssess: boolean;
  seesEveryone: boolean;
  myId: string;
  entries: NineBoxEntry[];
  employees: EmployeeOption[];
}

// O back já devolve só quem a pessoa pode ver: ela e a equipe abaixo dela,
// ou a empresa inteira com a permissão nine_box.view.
async function fetchPageData(): Promise<PageData> {
  const [me, permissions, entries, people] = await Promise.all([
    getCurrentUser(), getMyPermissions(), listNineBox(), getOrgChart(),
  ]);
  return {
    canAssess: permissions.includes("potential.create"),
    seesEveryone: permissions.includes("nine_box.view"),
    myId: me.user.user_id,
    entries,
    employees: people,
  };
}

function scopeText(seesEveryone: boolean, count: number) {
  if (seesEveryone) return "Você vê o 9-Box da empresa inteira.";
  if (count > 1) return "Você vê a sua posição e a de quem está abaixo de você no organograma.";
  return "Você vê só a sua posição. O 9-Box da equipe aparece para quem é supervisor.";
}

function HowItWorks() {
  return (
    <details className="nine-how" open>
      <summary>
        <span className="nine-help" aria-hidden="true">?</span>
        Como cada pessoa é avaliada
      </summary>
      <div className="nine-how__grid">
        <article>
          <span className="nine-how__axis">Eixo X</span>
          <h3>Desempenho</h3>
          <p className="nine-how__formula">
            {OKR_WEIGHT * 100}% Metas + {BEHAVIORAL_WEIGHT * 100}% Avaliação 360° − faltas
          </p>
          <ul>
            <li><strong>Metas:</strong> quanto foi entregue do planejado. Cada meta conta no máximo 100%.</li>
            <li><strong>Avaliação 360°:</strong> nota da última avaliação concluída, com peso Gestor 50%, Pares 30% e Autoavaliação 20%.</li>
            <li><strong>Faltas:</strong> −{PENALTY_PER_ABSENCE} pontos por falta sem justificativa nos últimos 12 meses, até −{MAX_PENALTY}.</li>
          </ul>
        </article>
        <article>
          <span className="nine-how__axis">Eixo Y</span>
          <h3>Potencial</h3>
          <p className="nine-how__formula">Média do questionário de potencial, de 0 a 100</p>
          <ul>
            {POTENTIAL_FIELDS.map((field) => (
              <li key={field.name}><strong>{field.label}:</strong> {field.hint.toLowerCase()}</li>
            ))}
            <li>Quem preenche é a liderança, de 1 a 5. Ninguém avalia o próprio potencial.</li>
          </ul>
        </article>
        <article>
          <span className="nine-how__axis">Faixas</span>
          <h3>Baixo, médio e alto</h3>
          <p className="nine-how__formula">Vale para os dois eixos</p>
          <ul className="nine-how__bands">
            {BANDS_UP.map((band) => (
              <li key={band}><span className={`nine-band nine-band--${band}`}>{BAND_LABELS[band]}</span> {BAND_RANGES[band]}</li>
            ))}
          </ul>
          <p className="nine-how__note">O quadrante só aparece quando a pessoa tem metas, uma 360° concluída e o potencial.</p>
        </article>
      </div>
    </details>
  );
}

interface CellProps {
  info: QuadrantInfo;
  people: { entry: NineBoxEntry; name: string }[];
  total: number;
  openHelp: string | null;
  selectedId: string | null;
  search: string;
  onHelp: (name: string | null) => void;
  onSelect: (id: string) => void;
  flagIncongruence: boolean;
}

function QuadrantCell({ info, people, total, openHelp, selectedId, search, onHelp, onSelect, flagIncongruence }: CellProps) {
  const helpOpen = openHelp === info.name;
  const share = total ? Math.round((people.length / total) * 100) : 0;
  const term = search.trim().toLowerCase();

  return (
    <section className={`nine-cell nine-cell--${info.tone}`} aria-label={info.name}>
      <header className="nine-cell__header">
        <h3>{info.name}</h3>
        <span className="nine-cell__count" title={`${share}% das pessoas posicionadas`}>{people.length}</span>
        <button type="button" className="nine-help" aria-expanded={helpOpen}
          aria-label={`O que significa ${info.name}?`} onClick={() => onHelp(helpOpen ? null : info.name)}>
          ?
        </button>
      </header>
      <p className="nine-cell__axes">
        Desempenho {BAND_LABELS[info.performance].toLowerCase()} · potencial {BAND_LABELS[info.potential].toLowerCase()}
      </p>

      {helpOpen && (
        <div className="nine-cell__info" role="note">
          <p>{info.meaning}</p>
          <p><strong>O que fazer:</strong> {info.action}</p>
          <button type="button" onClick={() => onHelp(null)}>Entendi</button>
        </div>
      )}

      <ul className="nine-cell__people">
        {people.map(({ entry, name }) => {
          const dimmed = Boolean(term) && !name.toLowerCase().includes(term);
          return (
            <li key={entry.employee_id}>
              <button type="button"
                className={`nine-person${selectedId === entry.employee_id ? " nine-person--selected" : ""}${dimmed ? " nine-person--dimmed" : ""}`}
                aria-pressed={selectedId === entry.employee_id}
                aria-label={`${name}: desempenho ${formatScore(entry.performance_x)}, potencial ${formatScore(entry.potential_y)}`}
                onClick={() => onSelect(entry.employee_id)}>
                <span className="nine-person__avatar" aria-hidden="true">{initials(name)}</span>
                <span className="nine-person__name">{name}</span>
                {flagIncongruence && entry.incongruent && (
                  <span className="nine-person__ramp" title="Estrela com menos de 6 meses de casa">Rampa</span>
                )}
                <span className="nine-person__scores" aria-hidden="true">
                  {formatScore(entry.performance_x)} · {formatScore(entry.potential_y)}
                </span>
              </button>
            </li>
          );
        })}
      </ul>
      {people.length === 0 && <p className="nine-cell__empty">Ninguém aqui.</p>}
    </section>
  );
}

function Detail({ entry, name, onClose, flagIncongruence }: {
  entry: NineBoxEntry; name: string; onClose?: () => void; flagIncongruence: boolean;
}) {
  const info = entry.quadrant ? QUADRANT_BY_NAME.get(entry.quadrant) : undefined;
  const parts = breakdownOf(entry);

  return (
    <aside className={`nine-detail${info ? ` nine-detail--${info.tone}` : ""}`} aria-label={`Como ${name} foi avaliado`}>
      <header>
        <span className="nine-person__avatar" aria-hidden="true">{initials(name)}</span>
        <div>
          <h2>{name}</h2>
          <p>{info ? info.name : "Sem posição na matriz"}</p>
        </div>
        {onClose && <button type="button" className="nine-detail__close" onClick={onClose} aria-label="Fechar detalhe">×</button>}
      </header>

      {flagIncongruence && entry.incongruent && (
        <p className="nine-detail__ramp" role="note">
          <strong>Incongruência:</strong> Estrela com {entry.tenure_months} {entry.tenure_months === 1 ? "mês" : "meses"} de casa.
          Levar à Banca de Calibração de Rampa antes de qualquer decisão de carreira.
        </p>
      )}
      {info && <p className="nine-detail__meaning">{info.meaning} <strong>O que fazer:</strong> {info.action}</p>}

      <h3>Desempenho (eixo X)</h3>
      {parts ? (
        <dl className="nine-detail__math">
          <div><dt>Metas {formatScore(entry.okr_score)} × {OKR_WEIGHT * 100}%</dt><dd>{formatScore(parts.okrPart)}</dd></div>
          <div><dt>360° {formatScore(entry.behavioral_score)} × {BEHAVIORAL_WEIGHT * 100}%</dt><dd>+ {formatScore(parts.behavioralPart)}</dd></div>
          <div>
            <dt>Faltas sem justificativa{parts.penalty === MAX_PENALTY ? " (teto)" : ""}</dt>
            <dd className={parts.penalty ? "nine-detail__penalty" : undefined}>− {formatScore(parts.penalty)}</dd>
          </div>
          <div className="nine-detail__total">
            <dt>Desempenho</dt>
            <dd>{formatScore(entry.performance_x)} <Pill value={entry.performance_x} /></dd>
          </div>
        </dl>
      ) : (
        <p className="nine-detail__missing">Ainda não dá para calcular.</p>
      )}

      <h3>Potencial (eixo Y)</h3>
      {entry.potential_y !== null ? (
        <dl className="nine-detail__math">
          <div className="nine-detail__total">
            <dt>Questionário da liderança</dt>
            <dd>{formatScore(entry.potential_y)} <Pill value={entry.potential_y} /></dd>
          </div>
        </dl>
      ) : (
        <p className="nine-detail__missing">Ainda sem avaliação de potencial.</p>
      )}

      {entry.missing.length > 0 && (
        <p className="nine-detail__missing">
          Falta: {entry.missing.map((item) => MISSING_LABELS[item] ?? item).join(", ")}.
        </p>
      )}
    </aside>
  );
}

function Pill({ value }: { value: number | null }) {
  if (value === null) return null;
  const band = bandOf(value);
  return <span className={`nine-band nine-band--${band}`}>{BAND_LABELS[band]}</span>;
}

export function NineBoxPage() {
  const [data, setData] = useState<PageData>({ canAssess: false, seesEveryone: false, myId: "", entries: [], employees: [] });
  const [employeeId, setEmployeeId] = useState("");
  const [potential, setPotential] = useState(initialPotential);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loadAttempt, setLoadAttempt] = useState(0);
  const [openHelp, setOpenHelp] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const { canAssess, seesEveryone, myId, entries, employees } = data;

  useEffect(() => {
    let isActive = true;
    fetchPageData()
      .then((result) => {
        if (isActive) {
          setData(result);
          setLoading(false);
        }
      })
      .catch((err: unknown) => {
        if (isActive) {
          setError(err instanceof Error ? err.message : "Não foi possível carregar o 9-Box.");
          setLoading(false);
        }
      });
    return () => { isActive = false; };
  }, [loadAttempt]);

  function employeeName(id: string): string {
    return employees.find((item) => item.id === id)?.full_name ?? "Colaborador";
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSuccess("");
    setSaving(true);
    try {
      await createPotential(employeeId, potential);
      setSuccess(`Potencial de ${employeeName(employeeId)} registrado.`);
      setSelectedId(employeeId);
      setPotential(initialPotential);
      setLoadAttempt((attempt) => attempt + 1);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Não foi possível registrar o potencial.");
    } finally {
      setSaving(false);
    }
  }

  const seesOthers = entries.length > 1;
  const visibleIds = new Set(entries.map((entry) => entry.employee_id));
  // Só dá para avaliar quem está no alcance e nunca a si mesmo.
  const assessable = employees.filter((employee) => visibleIds.has(employee.id) && employee.id !== myId);
  const placed = entries.filter((entry) => entry.quadrant);
  const incongruent = entries.filter((entry) => entry.incongruent);
  const incomplete = entries.filter((entry) => !entry.quadrant);
  // Quem só vê o próprio 9-Box já abre com o detalhe dele.
  const detailId = selectedId ?? (seesOthers ? null : myId);
  const detail = entries.find((entry) => entry.employee_id === detailId);
  const potentialAverage = ((potential.learning_agility + potential.leadership + potential.ambition) / 3 - 1) / 4 * 100;

  return (
    <main className="goals-page nine-page">
      <header className="goals-page__header">
        <a className="goals-page__back" href="/">← Voltar para o início</a>
        <h1>9-Box</h1>
        <p>Cruza o desempenho (o que a pessoa entrega) com o potencial (até onde ela pode crescer).</p>
        {!loading && <p className="nine-scope"><Icon name="lock" size={14} /> {scopeText(seesEveryone, entries.length)}</p>}
      </header>

      {error && <div className="goals-page__message goals-page__message--error" role="alert">{error}</div>}
      {success && <div className="goals-page__message goals-page__message--success" role="status">{success}</div>}

      <HowItWorks />

      {seesEveryone && incongruent.length > 0 && (
        <section className="nine-ramp" aria-label="Alertas de incongruência">
          <h2><span aria-hidden="true">!</span> Alertas de incongruência</h2>
          <p>Estrela com menos de 6 meses de casa. Leve cada caso à Banca de Calibração de Rampa antes de qualquer decisão de carreira.</p>
          <ul>
            {incongruent.map((entry) => (
              <li key={entry.employee_id}>
                <button type="button" onClick={() => setSelectedId(entry.employee_id)}>{employeeName(entry.employee_id)}</button>
                <span>{entry.tenure_months} {entry.tenure_months === 1 ? "mês" : "meses"} de casa · desempenho {formatScore(entry.performance_x)} · potencial {formatScore(entry.potential_y)}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="goals-page__panel nine-board">
        <div className="nine-board__top">
          <div>
            <h2>Matriz</h2>
            <p className="nine-board__summary">
              {placed.length} {placed.length === 1 ? "pessoa posicionada" : "pessoas posicionadas"}
              {incomplete.length > 0 && ` · ${incomplete.length} sem posição`}
              {seesOthers && " · clique em alguém para ver a conta"}
            </p>
          </div>
          {seesOthers && (
            <label className="nine-board__search">
              Buscar pessoa
              <input type="search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Nome" />
            </label>
          )}
        </div>

        {loading ? (
          <p>Carregando 9-Box...</p>
        ) : (
          <div className={`nine-board__layout${detail ? " nine-board__layout--detail" : ""}`}>
            {/* No celular a matriz mantém uma largura mínima e rola para o lado aqui dentro. */}
            <div className="nine-matrix__scroll" tabIndex={0} role="group" aria-label="Matriz 9-Box">
            <div className="nine-matrix">
              <span className="nine-matrix__title nine-matrix__title--y">Potencial ↑</span>
              {BANDS_DOWN.map((band, row) => (
                <div key={band} className="nine-matrix__band nine-matrix__band--y" style={{ gridRow: row + 1 }}>
                  <strong>{BAND_LABELS[band]}</strong>
                  <small>{BAND_RANGES[band]}</small>
                </div>
              ))}
              {QUADRANTS.flat().map((info) => (
                <QuadrantCell key={info.name} info={info} total={placed.length} openHelp={openHelp}
                  selectedId={detailId} search={search} onHelp={setOpenHelp} onSelect={setSelectedId}
                  flagIncongruence={seesEveryone}
                  people={placed
                    .filter((entry) => entry.quadrant === info.name)
                    .map((entry) => ({ entry, name: employeeName(entry.employee_id) }))
                    .sort((a, b) => (b.entry.performance_x ?? 0) - (a.entry.performance_x ?? 0))} />
              ))}
              {BANDS_UP.map((band, column) => (
                <div key={band} className="nine-matrix__band nine-matrix__band--x" style={{ gridColumn: column + 2 }}>
                  <strong>{BAND_LABELS[band]}</strong>
                  <small>{BAND_RANGES[band]}</small>
                </div>
              ))}
              <span className="nine-matrix__title nine-matrix__title--x">Desempenho →</span>
            </div>
            </div>
            {detail && (
              <Detail entry={detail} name={employeeName(detail.employee_id)} flagIncongruence={seesEveryone}
                onClose={seesOthers ? () => setSelectedId(null) : undefined} />
            )}
          </div>
        )}
      </section>

      {seesOthers && incomplete.length > 0 && (
        <section className="goals-page__panel">
          <h2>Sem posição na matriz</h2>
          <p className="nine-board__summary">Para entrar na matriz, a pessoa precisa de metas, uma 360° concluída e o potencial.</p>
          <ul className="nine-missing">
            {incomplete.map((entry) => (
              <li key={entry.employee_id}>
                <button type="button" className="nine-missing__name" onClick={() => setSelectedId(entry.employee_id)}>
                  {employeeName(entry.employee_id)}
                </button>
                <span className="nine-missing__tags">
                  {entry.missing.map((item) => <span key={item}>Falta: {MISSING_LABELS[item] ?? item}</span>)}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {canAssess && assessable.length > 0 && (
        <section className="goals-page__panel">
          <h2>Registrar potencial</h2>
          <p className="nine-board__summary">Dê uma nota de 1 (muito abaixo) a 5 (muito acima) em cada critério.</p>
          <form className="goals-form" onSubmit={handleSubmit}>
            <label>
              Colaborador
              <select value={employeeId} onChange={(event) => setEmployeeId(event.target.value)} required>
                <option value="">Selecione um colaborador</option>
                {assessable.map((employee) => (
                  <option key={employee.id} value={employee.id}>{employee.full_name}</option>
                ))}
              </select>
            </label>

            <div className="nine-potential">
              {POTENTIAL_FIELDS.map((field) => (
                <fieldset key={field.name}>
                  <legend>{field.label}</legend>
                  <small>{field.hint}</small>
                  <div className="nine-potential__scale">
                    {[1, 2, 3, 4, 5].map((value) => (
                      <label key={value}>
                        <input type="radio" name={field.name} value={value}
                          checked={potential[field.name] === value}
                          onChange={() => setPotential((current) => ({ ...current, [field.name]: value }))} />
                        <span>{value}</span>
                      </label>
                    ))}
                  </div>
                </fieldset>
              ))}
            </div>

            <p className="nine-potential__preview">
              Potencial resultante: <strong>{formatScore(potentialAverage)}</strong> <Pill value={potentialAverage} />
            </p>

            <button type="submit" disabled={saving || !employeeId}>
              {saving ? "Salvando..." : "Registrar potencial"}
            </button>
          </form>
        </section>
      )}
    </main>
  );
}
