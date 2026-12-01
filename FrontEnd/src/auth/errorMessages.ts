import { ApiError } from "../api/client";

const UNAVAILABLE_MESSAGE =
  "Não foi possível conectar ao servidor no momento. Tente novamente mais tarde.";

export function loginErrorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 401 || error.status === 403) {
      return "E-mail ou senha incorretos.";
    }

    if (error.status === 429) {
      return "Muitas tentativas de login. Aguarde alguns minutos e tente novamente.";
    }

    if (error.status === 0 || error.status >= 500) {
      return UNAVAILABLE_MESSAGE;
    }
  }

  return "Ocorreu um erro inesperado. Tente novamente.";
}

export function sessionErrorMessage(error: unknown): string {
  if (error instanceof ApiError && (error.status === 0 || error.status >= 500)) {
    return UNAVAILABLE_MESSAGE;
  }

  return "Não foi possível verificar sua sessão. Tente novamente.";
}
