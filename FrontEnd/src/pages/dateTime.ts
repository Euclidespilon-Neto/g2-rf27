/** A API grava em UTC sem fuso; sem o "Z", o navegador leria como hora local. */
export function formatDateTime(value: string) {
  const utc = /(Z|[+-]\d\d:\d\d)$/.test(value) ? value : `${value}Z`;
  return new Date(utc).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });
}
