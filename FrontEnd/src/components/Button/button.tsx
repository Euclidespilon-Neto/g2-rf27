import type { ButtonHTMLAttributes, ReactNode } from "react";
import "./button.css";

type ButtonVariant =
  | "primary"
  | "success"
  | "secondary"
  | "vision"
  | "outline";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  children: ReactNode;
  variant?: ButtonVariant;
}

export function Button({
  children,
  variant = "primary",
  className = "",
  ...props
}: ButtonProps) {
  return (
    <button
      className={`button button--${variant} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}