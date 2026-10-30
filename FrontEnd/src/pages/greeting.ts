export function greetingFor(date: Date): string {
  const hour = date.getHours();
  if (hour < 12) return "Bom dia";
  if (hour < 18) return "Boa tarde";
  return "Boa noite";
}

export function formatLongDate(date: Date): string {
  const text = date.toLocaleDateString("pt-BR", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  });
  return text.charAt(0).toUpperCase() + text.slice(1);
}

export function firstNameFrom(fullName: string | null | undefined, email?: string): string {
  const name = fullName?.trim().split(/\s+/)[0];
  if (name) return name;

  const local = email?.split("@")[0]?.split(/[._-]/)[0];
  if (!local) return "";
  return local.charAt(0).toUpperCase() + local.slice(1);
}
