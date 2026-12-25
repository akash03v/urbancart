"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { AddressForm } from "@/components/account/AddressForm";
import { Alert } from "@/components/ui";
import { useAuth } from "@/features/auth/AuthProvider";
import { ApiError, apiErrorMessage } from "@/lib/api";
import { createAddress, deleteAddress, formatAddress, getAddresses, setDefaultAddress, updateAddress } from "@/lib/orders";
import { loginHref } from "@/lib/safeRedirect";
import type { Address, AddressWrite } from "@/lib/types";

export default function SavedAddressesPage() {
  const router = useRouter();
  const { user, loading } = useAuth();
  const [items, setItems] = useState<Address[]>([]);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [editing, setEditing] = useState<Address | null>(null);
  const [creating, setCreating] = useState(false);

  useEffect(() => {
    if (!loading && !user) router.replace(loginHref("/account/addresses"));
    if (!loading && user && !user.email_verified) router.replace("/verify-email?next=/account/addresses");
  }, [loading, user, router]);

  useEffect(() => {
    if (!user?.email_verified) return;
    void getAddresses()
      .then((response) => {
        setItems(response.items);
        setError(null);
      })
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "Addresses could not be loaded."))
      .finally(() => setReady(true));
  }, [user]);

  async function refresh() {
    const response = await getAddresses();
    setItems(response.items);
  }

  async function handleCreate(payload: AddressWrite) {
    setBusy(true);
    setError(null);
    try {
      await createAddress(payload);
      await refresh();
      setCreating(false);
    } catch (err) {
      setError(apiErrorMessage(err, "The address could not be saved."));
    } finally {
      setBusy(false);
    }
  }

  async function handleUpdate(payload: AddressWrite) {
    if (!editing) return;
    setBusy(true);
    setError(null);
    try {
      await updateAddress(editing.id, payload);
      await refresh();
      setEditing(null);
    } catch (err) {
      setError(apiErrorMessage(err, "The address could not be updated."));
    } finally {
      setBusy(false);
    }
  }

  if (loading || !user || !user.email_verified || !ready) {
    return (
      <main>
        <p className="text-sm text-charcoal-soft">Loading saved addresses…</p>
      </main>
    );
  }

  return (
    <main className="flex flex-col gap-8">
      <div>
        <p className="eyebrow">Addresses</p>
        <h1 className="mt-2 font-serif text-4xl md:text-5xl">Saved addresses</h1>
        <p className="mt-3 text-sm text-charcoal-soft">Keep delivery details ready for checkout. Only you can view these addresses.</p>
      </div>
      {error ? <Alert>{error}</Alert> : null}

      {creating || editing ? (
        <section className="panel md:p-6">
          <h2 className="font-serif text-3xl">{editing ? "Edit address" : "Add address"}</h2>
          <div className="mt-6">
            <AddressForm
              initial={editing}
              submitLabel={editing ? "Save address" : "Add address"}
              busy={busy}
              onSubmit={editing ? handleUpdate : handleCreate}
              onCancel={() => {
                setCreating(false);
                setEditing(null);
              }}
            />
          </div>
        </section>
      ) : (
        <button
          type="button"
          className="btn-line w-fit"
          onClick={() => setCreating(true)}
        >
          Add address
        </button>
      )}

      {items.length === 0 && !creating ? (
        <div className="panel py-12 text-center">
          <p className="font-serif text-3xl">No saved addresses yet</p>
          <p className="mt-3 text-sm text-charcoal-soft">Add a home or work address so checkout can move faster.</p>
        </div>
      ) : (
        <ul className="grid gap-4 md:grid-cols-2">
          {items.map((item) => (
            <li key={item.id} className="panel">
              <div className="flex items-start justify-between gap-3">
                <p className="text-xs tracking-[0.16em] text-stone uppercase">{item.label}</p>
                {item.is_default ? <span className="text-[11px] tracking-[0.12em] text-emerald-800 uppercase">Default</span> : null}
              </div>
              <div className="mt-3 space-y-1 text-sm text-charcoal-soft">
                {formatAddress(item).map((line, index) => (
                  <p key={`${item.id}-${index}`}>{line}</p>
                ))}
              </div>
              <div className="mt-4 flex flex-wrap gap-3 text-sm">
                <button type="button" className="underline" onClick={() => setEditing(item)}>
                  Edit
                </button>
                {!item.is_default ? (
                  <button
                    type="button"
                    className="underline"
                    onClick={() =>
                      void setDefaultAddress(item.id)
                        .then(refresh)
                        .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "Default address could not be updated."))
                    }
                  >
                    Make default
                  </button>
                ) : null}
                <button
                  type="button"
                  className="underline"
                  onClick={() =>
                    void deleteAddress(item.id)
                      .then(refresh)
                      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "The address could not be deleted."))
                  }
                >
                  Delete
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}
