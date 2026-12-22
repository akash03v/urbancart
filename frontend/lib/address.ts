import type { AddressWrite } from "@/lib/types";

const PHONE_PATTERN = /^[6-9]\d{9}$/;
const PIN_PATTERN = /^[1-9]\d{5}$/;

export function normalizeIndianPhone(value: string): string | null {
  let digits = value.replace(/\D/g, "");
  if (digits.startsWith("0091") && digits.length === 14) digits = digits.slice(4);
  else if (digits.startsWith("91") && digits.length === 12) digits = digits.slice(2);
  else if (digits.startsWith("0") && digits.length === 11) digits = digits.slice(1);
  return PHONE_PATTERN.test(digits) ? digits : null;
}

export function normalizePin(value: string): string | null {
  const digits = value.replace(/\D/g, "");
  return PIN_PATTERN.test(digits) ? digits : null;
}

export function addressFromFormData(data: FormData): AddressWrite {
  const country = String(data.get("country") || "IN").trim() || "IN";
  return {
    label: (String(data.get("label") || "home").trim().toLowerCase() as AddressWrite["label"]) || "home",
    recipient_name: String(data.get("recipient_name") || "").trim(),
    phone: String(data.get("phone") || "").trim(),
    line1: String(data.get("line1") || "").trim(),
    line2: String(data.get("line2") || "").trim(),
    landmark: String(data.get("landmark") || "").trim(),
    city: String(data.get("city") || "").trim(),
    state: String(data.get("state") || "").trim(),
    postal_code: String(data.get("postal_code") || "").trim(),
    country,
    is_default: data.get("is_default") === "on" || data.get("is_default") === "true",
  };
}

export function validateAddressWrite(payload: AddressWrite): string | null {
  if (!["home", "work", "other"].includes(payload.label)) return "Choose Home, Work or Other.";
  if (payload.recipient_name.trim().length < 2) return "Enter the recipient's full name.";
  if (!normalizeIndianPhone(payload.phone)) return "Enter a valid 10-digit Indian mobile number.";
  if (payload.line1.trim().length < 3) return "Enter a complete street address.";
  if (payload.city.trim().length < 2) return "Enter a city.";
  if (payload.state.trim().length < 2) return "Enter a state.";
  if (!normalizePin(payload.postal_code)) return "Enter a valid 6-digit Indian PIN code.";
  const country = (payload.country || "IN").trim().toUpperCase();
  if (country !== "IN" && country !== "INDIA" && country !== "IND") {
    return "UrbanCart currently delivers within India only.";
  }
  return null;
}

export function normalizeAddressWrite(payload: AddressWrite): AddressWrite {
  return {
    ...payload,
    label: payload.label,
    recipient_name: payload.recipient_name.trim(),
    phone: normalizeIndianPhone(payload.phone) ?? payload.phone.trim(),
    line1: payload.line1.trim(),
    line2: payload.line2?.trim() || null,
    landmark: payload.landmark?.trim() || null,
    city: payload.city.trim(),
    state: payload.state.trim(),
    postal_code: normalizePin(payload.postal_code) ?? payload.postal_code.trim(),
    country: "IN",
    is_default: Boolean(payload.is_default),
  };
}
