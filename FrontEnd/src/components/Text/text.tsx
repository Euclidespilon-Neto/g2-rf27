import type { ReactNode } from "react";
import "./text.css";

type TextVariant =
  | "title"
  | "subtitle"
  | "body"
  | "secondary"
  | "caption"
  | "label";

interface TextProps {
  children: ReactNode;
  variant?: TextVariant;
  className?: string;
}

export function Text({
  children,
  variant = "body",
  className = "",
}: TextProps) {
  const Component =
    variant === "title"
      ? "h1"
      : variant === "subtitle"
        ? "h2"
        : "p";

  return (
    <Component
      className={`text text--${variant} ${className}`}
    >
      {children}
    </Component>
  );
}