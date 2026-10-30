const ROLE_LABELS: Record<string, string> = {
  admin: "Administrador",
  hr: "RH",
  rh: "RH",
};

export function roleLabel(role: string): string {
  return ROLE_LABELS[role.toLowerCase()] ?? "Colaborador";
}

export function initialsFrom(name: string, email: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length >= 2) {
    return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
  }
  if (parts.length === 1) {
    return parts[0].slice(0, 2).toUpperCase();
  }
  return email.slice(0, 2).toUpperCase();
}
