"use client";

import Link from "next/link";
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
      <main className="mx-auto w-full max-w-5xl px-4 py-16 md:px-8">
        <p className="text-sm text-charcoal-soft">Loading saved addresses…</p>
      </main>
    );
  }

  return (
    <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col gap-8 px-4 py-12 md:px-8">
      <div>
        <Link href="/account" className="text-sm underline">
          Back to account
        </Link>
        <p className="mt-4 text-xs tracking-[0.2em] text-stone uppercase">Account</p>
        <h1 className="mt-2 font-serif text-4xl">Saved addresses</h1>
        <p className="mt-2 text-sm text-charcoal-soft">Keep delivery details ready for checkout. Only you can view these addresses.</p>
      </div>
      {error ? <Alert>{error}</Alert> : null}

      {creating || editing ? (
        <section className="border border-line bg-white/75 p-6">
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
          className="w-fit border border-charcoal px-4 py-2 text-sm tracking-[0.14em] uppercase"
          onClick={() => setCreating(true)}
        >
          Add address
        </button>
      )}

      {items.length === 0 && !creating ? (
        <div className="border border-line bg-white/70 p-8">
          <p className="font-serif text-3xl">No saved addresses yet</p>
          <p className="mt-3 text-sm text-charcoal-soft">Add a home or work address so checkout can move faster.</p>
        </div>
      ) : (
        <ul className="grid gap-4 md:grid-cols-2">
          {items.map((item) => (
            <li key={item.id} className="border border-line bg-white/75 p-5">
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
