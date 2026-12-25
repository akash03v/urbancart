import { apiGet } from "@/lib/api";
import type { StorefrontSettings } from "@/lib/types";

export function getStorefrontSettings() {
  return apiGet<StorefrontSettings>("/storefront/settings");
}
