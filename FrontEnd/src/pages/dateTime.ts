/** A API grava em UTC sem fuso; sem o "Z", o navegador leria como hora local. */
export function formatDateTime(value: string) {
  const utc = /(Z|[+-]\d\d:\d\d)$/.test(value) ? value : `${value}Z`;
  return new Date(utc).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });
}

/** Data de hoje no fuso local, no formato AAAA-MM-DD. */
export function todayIso(now = new Date()) {
  const pad = (value: number) => String(value).padStart(2, "0");
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
}

/** Data `AAAA-MM-DD` no formato brasileiro, sem passar por fuso. */
export function formatDay(value: string) {
  const [year, month, day] = value.split("-");
  return `${day}/${month}/${year}`;
}
