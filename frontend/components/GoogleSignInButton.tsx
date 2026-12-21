"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui";
import { getAuthProviders, getGoogleStartUrl } from "@/lib/api";

export function GoogleSignInButton({
  intent = "login",
  nextPath,
}: {
  intent?: "login" | "link";
  nextPath?: string | null;
}) {
  const [enabled, setEnabled] = useState<boolean | null>(null);

  useEffect(() => {
    void getAuthProviders()
      .then((providers) => setEnabled(providers.google))
      .catch(() => setEnabled(false));
  }, []);

  if (enabled === false) {
    return (
      <p className="text-sm text-charcoal-soft">
        Google sign-in is not configured yet. Add Google OAuth credentials in the backend environment.
      </p>
    );
  }

  return (
    <Button
      type="button"
      variant="secondary"
      disabled={enabled !== true}
      onClick={() => {
        window.location.href = getGoogleStartUrl(intent, nextPath);
      }}
    >
      Continue with Google
    </Button>
  );
}
