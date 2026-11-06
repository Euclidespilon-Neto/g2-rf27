export type PaletteId = "mint" | "ocean" | "violet" | "amber" | "rose";

export const PALETTE_STORAGE_KEY = "culture-os-palette";

export interface PaletteOption {
  id: PaletteId;
  name: string;
  description: string;
  swatch: string;
}

export const PALETTES: readonly PaletteOption[] = [
  { id: "mint", name: "Menta CultureOS", description: "Equilíbrio e leveza padrão", swatch: "#78c2a4" },
  { id: "ocean", name: "Oceano Índigo", description: "Foco corporativo e clareza", swatch: "#3b82f6" },
  { id: "violet", name: "Violeta Criativo", description: "Inovação e tecnologia", swatch: "#8b5cf6" },
  { id: "amber", name: "Âmbar Solar", description: "Energia e proximidade", swatch: "#f59e0b" },
  { id: "rose", name: "Coral Moderno", description: "Destaque vibrante", swatch: "#f43f5e" },
];

export function storedPalette(): PaletteId {
  const stored = window.localStorage.getItem(PALETTE_STORAGE_KEY);
  return PALETTES.find((palette) => palette.id === stored)?.id ?? "mint";
}

export function applyPalette(palette: PaletteId): void {
  document.documentElement.dataset.palette = palette;
  window.localStorage.setItem(PALETTE_STORAGE_KEY, palette);
}
