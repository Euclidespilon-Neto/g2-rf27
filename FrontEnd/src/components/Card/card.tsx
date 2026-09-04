import type { HTMLAttributes, ReactNode } from "react";
import "./card.css";

type CardVariant =
  | "default"
  | "primary"
  | "success"
  | "vision";

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  children: ReactNode;
  variant?: CardVariant;
}

export function Card({
  children,
  variant = "default",
  className = "",
  ...props
}: CardProps) {
  return (
    <div
      className={`card card--${variant} ${className}`}
      {...props}
    >
      {children}
    </div>
  );
}