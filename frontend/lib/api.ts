import type {
  ApiErrorBody,
  AuthProvidersResponse,
  AuthResponse,
  CsrfResponse,
  MessageResponse,
  User,
} from "@/lib/types";

export class ApiError extends Error {
  status: number;
  code: string;
  details: Array<{ field?: string; issue?: string }>;

  constructor(status: number, code: string, message: string, details: Array<{ field?: string; issue?: string }> = []) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

export function apiErrorMessage(error: unknown, fallback: string): string {
  if (!(error instanceof ApiError)) return fallback;
  const issues = error.details.map((item) => item.issue).filter((issue): issue is string => Boolean(issue));
  if (issues.length) return issues.join(" ");
  return error.message || fallback;
}

function getApiBaseUrl(): string {
  if (typeof window === "undefined") {
    return (
      process.env.API_BASE_URL ??
      process.env.NEXT_PUBLIC_API_BASE_URL ??
      "http://localhost:8000/api/v1"
    );
  }

  return process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";
}

async function parseError(response: Response): Promise<ApiError> {
  try {
    const body = (await response.json()) as ApiErrorBody;
    if (body?.error?.message) {
      return new ApiError(response.status, body.error.code, body.error.message, body.error.details ?? []);
    }
  } catch {
    // Fall through to a generic message when the body is not JSON.
  }

  return new ApiError(response.status, "HTTP_ERROR", `Request failed with status ${response.status}.`);
}

let csrfRequest: Promise<string> | null = null;

async function fetchCsrfToken(): Promise<string> {
  if (!csrfRequest) {
    csrfRequest = (async () => {
      const response = await fetch(`${getApiBaseUrl()}/auth/csrf`, {
        method: "GET",
        credentials: "include",
        cache: "no-store",
        headers: { Accept: "application/json" },
      });

      if (!response.ok) {
        throw await parseError(response);
      }

      const body = (await response.json()) as CsrfResponse;
      return body.csrf_token;
    })().finally(() => {
      csrfRequest = null;
    });
  }

  return csrfRequest;
}

type RequestOptions = {
  method?: string;
  body?: unknown;
  retryOnUnauthorized?: boolean;
  headers?: Record<string, string>;
};

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const method = options.method ?? "GET";
  const headers: Record<string, string> = { Accept: "application/json" };

  if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
  }

  if (method !== "GET" && method !== "HEAD") {
    headers["X-CSRF-Token"] = await fetchCsrfToken();
  }

  if (options.headers) {
    Object.assign(headers, options.headers);
  }

  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    method,
    credentials: "include",
    cache: "no-store",
    headers,
    body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
  });

  if (response.status === 401 && options.retryOnUnauthorized !== false && path !== "/auth/refresh") {
    const refreshed = await fetch(`${getApiBaseUrl()}/auth/refresh`, {
      method: "POST",
      credentials: "include",
      headers: {
        Accept: "application/json",
        "X-CSRF-Token": await fetchCsrfToken(),
      },
    });

    if (refreshed.ok) {
      return apiRequest<T>(path, { ...options, retryOnUnauthorized: false });
    }
  }

  if (!response.ok) {
    throw await parseError(response);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

async function parseSuccess<T>(response: Response): Promise<T> {
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export async function apiUpload<T>(path: string, form: FormData, retryOnUnauthorized = true): Promise<T> {
  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    method: "POST",
    credentials: "include",
    cache: "no-store",
    headers: {
      Accept: "application/json",
      "X-CSRF-Token": await fetchCsrfToken(),
    },
    body: form,
  });

  if (response.status === 401 && retryOnUnauthorized) {
    const refreshed = await fetch(`${getApiBaseUrl()}/auth/refresh`, {
      method: "POST",
      credentials: "include",
      headers: {
        Accept: "application/json",
        "X-CSRF-Token": await fetchCsrfToken(),
      },
    });
    if (refreshed.ok) {
      return apiUpload<T>(path, form, false);
    }
  }

  if (!response.ok) {
    throw await parseError(response);
  }

  return parseSuccess<T>(response);
}

export async function apiDownload(path: string): Promise<Blob> {
  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    method: "GET",
    credentials: "include",
    cache: "no-store",
    headers: { Accept: "application/pdf" },
  });
  if (response.status === 401) {
    const refreshed = await fetch(`${getApiBaseUrl()}/auth/refresh`, {
      method: "POST",
      credentials: "include",
      headers: {
        Accept: "application/json",
        "X-CSRF-Token": await fetchCsrfToken(),
      },
    });
    if (refreshed.ok) {
      return apiDownload(path);
    }
  }
  if (!response.ok) {
    throw await parseError(response);
  }
  return response.blob();
}

export async function apiGet<T>(path: string): Promise<T> {
  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    method: "GET",
    credentials: "include",
    cache: "no-store",
    headers: { Accept: "application/json" },
  });

  if (!response.ok) {
    throw await parseError(response);
  }

  return (await response.json()) as T;
}

export async function getHealth() {
  return apiGet<import("@/lib/types").HealthResponse>("/health");
}

export async function getReady() {
  return apiGet<import("@/lib/types").ReadyResponse>("/health/ready");
}

export function registerUser(payload: { email: string; password: string; full_name: string }) {
  return apiRequest<AuthResponse>("/auth/register", { method: "POST", body: payload, retryOnUnauthorized: false });
}

export function loginUser(payload: { email: string; password: string }) {
  return apiRequest<AuthResponse>("/auth/login", { method: "POST", body: payload, retryOnUnauthorized: false });
}

export function logoutUser() {
  return apiRequest<void>("/auth/logout", { method: "POST", retryOnUnauthorized: false });
}

export function getCurrentUser() {
  return apiRequest<User>("/auth/me");
}

export function getAuthProviders() {
  return apiGet<AuthProvidersResponse>("/auth/providers");
}

export function getGoogleStartUrl(intent: "login" | "link" = "login", nextPath?: string | null) {
  const params = new URLSearchParams({ intent });
  if (nextPath) {
    params.set("next", nextPath);
  }
  return `${getApiBaseUrl()}/auth/google/start?${params.toString()}`;
}

export function verifyEmail(code: string) {
  return apiRequest<User>("/auth/email/verify", { method: "POST", body: { code }, retryOnUnauthorized: false });
}

export function resendVerification() {
  return apiRequest<MessageResponse>("/auth/email/resend", { method: "POST", retryOnUnauthorized: false });
}

export function forgotPassword(email: string) {
  return apiRequest<MessageResponse>("/auth/password/forgot", {
    method: "POST",
    body: { email },
    retryOnUnauthorized: false,
  });
}

export function resetPassword(payload: { token: string; new_password: string }) {
  return apiRequest<void>("/auth/password/reset", { method: "POST", body: payload, retryOnUnauthorized: false });
}

export function confirmGoogleLink() {
  return apiRequest<User>("/auth/google/link", { method: "POST", retryOnUnauthorized: false });
}

export function updateProfile(payload: { full_name?: string; phone?: string | null }) {
  return apiRequest<User>("/users/me", { method: "PATCH", body: payload });
}

export function changePassword(payload: { current_password: string; new_password: string }) {
  return apiRequest<void>("/users/me/password", { method: "POST", body: payload, retryOnUnauthorized: false });
}
