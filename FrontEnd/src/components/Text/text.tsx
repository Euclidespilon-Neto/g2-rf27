import type { HTMLAttributes, ReactNode } from "react";
import "./text.css";

type TextVariant =
  | "title"
  | "subtitle"
  | "body"
  | "secondary"
  | "caption"
  | "label";

interface TextProps extends HTMLAttributes<HTMLElement> {
  children: ReactNode;
  variant?: TextVariant;
}

export function Text({
  children,
  variant = "body",
  className = "",
  ...props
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
      {...props}
    >
      {children}
    </Component>
  );
}