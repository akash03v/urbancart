"use client";

import { FormEvent, useState } from "react";
import { Button, Field } from "@/components/ui";
import { addressFromFormData, normalizeAddressWrite, validateAddressWrite } from "@/lib/address";
import type { Address, AddressWrite } from "@/lib/types";

const EMPTY: AddressWrite = {
  label: "home",
  recipient_name: "",
  phone: "",
  line1: "",
  line2: "",
  landmark: "",
  city: "",
  state: "",
  postal_code: "",
  country: "IN",
  is_default: false,
};

export function AddressForm({
  initial,
  submitLabel,
  busy,
  onSubmit,
  onCancel,
}: {
  initial?: Address | null;
  submitLabel: string;
  busy: boolean;
  onSubmit: (payload: AddressWrite) => Promise<void>;
  onCancel?: () => void;
}) {
  const [form, setForm] = useState<AddressWrite>(
    initial
      ? {
          label: initial.label,
          recipient_name: initial.recipient_name,
          phone: initial.phone,
          line1: initial.line1,
          line2: initial.line2 ?? "",
          landmark: initial.landmark ?? "",
          city: initial.city,
          state: initial.state,
          postal_code: initial.postal_code,
          country: initial.country,
          is_default: initial.is_default,
        }
      : EMPTY,
  );
  const [error, setError] = useState<string | null>(null);

  function update<K extends keyof AddressWrite>(key: K, value: AddressWrite[K]) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    const payload = addressFromFormData(new FormData(event.currentTarget));
    const validationError = validateAddressWrite(payload);
    if (validationError) {
      setError(validationError);
      return;
    }
    await onSubmit(normalizeAddressWrite(payload));
  }

  return (
    <form className="grid gap-4 md:grid-cols-2" onSubmit={(event) => void handleSubmit(event)}>
      {error ? <p className="md:col-span-2 border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</p> : null}
      <input type="hidden" name="country" value={form.country || "IN"} />
      <label className="flex flex-col gap-2 text-sm font-medium text-charcoal-soft">
        Label
        <select
          name="label"
          className="border border-line bg-ivory px-3 py-2.5 text-base text-charcoal"
          value={form.label}
          onChange={(event) => update("label", event.target.value as AddressWrite["label"])}
        >
          <option value="home">Home</option>
          <option value="work">Work</option>
          <option value="other">Other</option>
        </select>
      </label>
      <Field label="Full name" name="recipient_name" autoComplete="name" value={form.recipient_name} onChange={(event) => update("recipient_name", event.target.value)} required minLength={2} />
      <Field label="Phone number" name="phone" autoComplete="tel" inputMode="tel" value={form.phone} onChange={(event) => update("phone", event.target.value)} required />
      <Field label="PIN code" name="postal_code" autoComplete="postal-code" inputMode="numeric" value={form.postal_code} onChange={(event) => update("postal_code", event.target.value)} required />
      <div className="md:col-span-2">
        <Field label="Address line 1" name="line1" autoComplete="address-line1" value={form.line1} onChange={(event) => update("line1", event.target.value)} required minLength={3} />
      </div>
      <Field label="Address line 2" name="line2" autoComplete="address-line2" value={form.line2 ?? ""} onChange={(event) => update("line2", event.target.value)} />
      <Field label="Landmark (optional)" name="landmark" value={form.landmark ?? ""} onChange={(event) => update("landmark", event.target.value)} />
      <Field label="City" name="city" autoComplete="address-level2" value={form.city} onChange={(event) => update("city", event.target.value)} required minLength={2} />
      <Field label="State" name="state" autoComplete="address-level1" value={form.state} onChange={(event) => update("state", event.target.value)} required minLength={2} />
      <label className="md:col-span-2 flex items-center gap-2 text-sm text-charcoal-soft">
        <input type="checkbox" name="is_default" checked={Boolean(form.is_default)} onChange={(event) => update("is_default", event.target.checked)} />
        Use as default delivery address
      </label>
      <div className="md:col-span-2 flex flex-wrap gap-3">
        <Button type="submit" disabled={busy}>
          {busy ? "Saving…" : submitLabel}
        </Button>
        {onCancel ? (
          <Button type="button" variant="secondary" onClick={onCancel}>
            Cancel
          </Button>
        ) : null}
      </div>
    </form>
  );
}
