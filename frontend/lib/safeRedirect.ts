const AUTH_PATHS = new Set([
  "/login",
  "/register",
  "/forgot-password",
  "/reset-password",
  "/verify-email",
  "/link-account",
]);

export function safeInternalPath(raw: string | null | undefined, fallback = "/"): string {
  if (!raw) {
    return fallback;
  }

  let value = raw.trim();
  try {
    value = decodeURIComponent(value);
  } catch {
    return fallback;
  }

  if (!value || value.length > 500) {
    return fallback;
  }
  if (/[\\\n\r\t]/.test(value)) {
    return fallback;
  }
  if (!value.startsWith("/") || value.startsWith("//") || value.startsWith("/\\")) {
    return fallback;
  }

  let parsed: URL;
  try {
    parsed = new URL(value, "http://urbancart.local");
  } catch {
    return fallback;
  }

  if (parsed.origin !== "http://urbancart.local") {
    return fallback;
  }

  const path = parsed.pathname || "/";
  if (!path.startsWith("/") || path.startsWith("//") || path.split("/").includes("..")) {
    return fallback;
  }
  if (AUTH_PATHS.has(path)) {
    return fallback;
  }

  return `${path}${parsed.search}`;
}

export function loginHref(nextPath?: string | null): string {
  const next = safeInternalPath(nextPath, "");
  return next ? `/login?next=${encodeURIComponent(next)}` : "/login";
}

export function postLoginPath(
  user: { role: "customer" | "admin"; email_verified: boolean },
  nextPath?: string | null,
): string {
  const destination = safeInternalPath(nextPath, "/");
  if (!user.email_verified) {
    return destination !== "/" ? `/verify-email?next=${encodeURIComponent(destination)}` : "/verify-email";
  }
  if (user.role === "admin") {
    return destination.startsWith("/admin") ? destination : "/admin";
  }
  if (destination.startsWith("/admin")) {
    return "/";
  }
  return destination;
}
