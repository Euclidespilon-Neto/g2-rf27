import { notifyInvalidSession } from "../auth/events";
import { clearStoredSession, readStoredSession } from "../auth/session";

const API_BASE_URL = (
  import.meta.env.VITE_API_URL ?? "http://localhost:8000/api/v1"
).replace(/\/$/, "");

export class ApiError extends Error {
  public readonly status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

interface ApiRequestOptions {
  authenticated?: boolean;
}

function apiUrl(path: string): string {
  return `${API_BASE_URL}/${path.replace(/^\//, "")}`;
}

async function responseMessage(response: Response): Promise<string> {
  try {
    const payload = (await response.json()) as {
      detail?: string | { message?: string };
    };
    const detail =
      typeof payload.detail === "string"
        ? payload.detail
        : payload.detail && !Array.isArray(payload.detail)
          ? payload.detail.message
          : undefined;
    return detail || "Não foi possível concluir a operação.";
  } catch {
    return "Não foi possível concluir a operação.";
  }
}

async function send(
  path: string,
  init: RequestInit,
  options: ApiRequestOptions,
): Promise<Response> {
  const headers = new Headers(init.headers);

  // FormData define o próprio Content-Type, com o boundary do multipart.
  if (init.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  if (options.authenticated) {
    const session = readStoredSession();
    if (!session) {
      notifyInvalidSession();
      throw new ApiError("Sua sessão expirou. Entre novamente.", 401);
    }

    headers.set("Authorization", `${session.tokenType} ${session.accessToken}`);
  }

  let response: Response;
  try {
    response = await fetch(apiUrl(path), { ...init, headers });
  } catch {
    throw new ApiError(
      "Não foi possível conectar ao servidor. Tente novamente em instantes.",
      0,
    );
  }

  if (response.status === 401 && options.authenticated) {
    clearStoredSession();
    notifyInvalidSession();
  }

  if (!response.ok) {
    throw new ApiError(await responseMessage(response), response.status);
  }

  return response;
}

export async function apiRequest<T>(
  path: string,
  init: RequestInit = {},
  options: ApiRequestOptions = {},
): Promise<T> {
  const response = await send(path, init, options);

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

/** Baixa um arquivo autenticado, como o original de um documento. */
export async function apiDownload(path: string): Promise<Blob> {
  const response = await send(path, {}, { authenticated: true });
  return response.blob();
}
