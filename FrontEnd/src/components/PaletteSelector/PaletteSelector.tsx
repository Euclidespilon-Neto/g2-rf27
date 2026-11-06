import { useEffect, useRef, useState } from "react";
import { PALETTES, type PaletteId } from "../../theme/palettes";
import { Icon } from "../Icon";
import "./PaletteSelector.css";

interface PaletteSelectorProps {
  palette: PaletteId;
  onChange: (palette: PaletteId) => void;
}

export function PaletteSelector({ palette, onChange }: PaletteSelectorProps) {
  const [isOpen, setIsOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!isOpen) return;

    function handleClick(event: MouseEvent) {
      if (!containerRef.current?.contains(event.target as Node)) setIsOpen(false);
    }

    function handleKey(event: KeyboardEvent) {
      if (event.key === "Escape") setIsOpen(false);
    }

    document.addEventListener("mousedown", handleClick);
    document.addEventListener("keydown", handleKey);
    return () => {
      document.removeEventListener("mousedown", handleClick);
      document.removeEventListener("keydown", handleKey);
    };
  }, [isOpen]);

  return (
    <div className="palette-selector" ref={containerRef}>
      <button className="topbar__icon-button" type="button" aria-label="Escolher paleta de cores"
        title="Paleta de cores" aria-haspopup="menu" aria-expanded={isOpen} aria-controls="palette-menu"
        onClick={() => setIsOpen((open) => !open)}>
        <Icon name="palette" />
      </button>
      {isOpen && (
        <div className="palette-selector__menu" id="palette-menu" role="menu" aria-label="Paletas de cores">
          {PALETTES.map((option) => (
            <button key={option.id} type="button" role="menuitemradio" aria-checked={option.id === palette}
              className="palette-selector__option"
              onClick={() => { onChange(option.id); setIsOpen(false); }}>
              <span className="palette-selector__swatch" style={{ background: option.swatch }} aria-hidden="true" />
              <span className="palette-selector__text">
                <strong>{option.name}</strong>
                <small>{option.description}</small>
              </span>
              {option.id === palette && <Icon name="check" size={16} className="palette-selector__check" />}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
