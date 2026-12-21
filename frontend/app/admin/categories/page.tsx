"use client";

import { FormEvent, useEffect, useState } from "react";
import { ConfirmDialog } from "@/components/admin/ConfirmDialog";
import { ApiError } from "@/lib/api";
import { createAdminCategory, deleteAdminCategory, getAdminCategories, updateAdminCategory } from "@/lib/admin";
import type { AdminCategory } from "@/lib/types";

const SIZE_SYSTEMS = ["clothing", "waist", "footwear", "belt", "one_size"];

function slugify(value: string): string {
  return value
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
}

export default function AdminCategoriesPage() {
  const [items, setItems] = useState<AdminCategory[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [editing, setEditing] = useState<AdminCategory | null>(null);
  const [name, setName] = useState("");
  const [slug, setSlug] = useState("");
  const [parentId, setParentId] = useState("");
  const [sizeSystem, setSizeSystem] = useState("clothing");
  const [isActive, setIsActive] = useState(true);
  const [pendingDelete, setPendingDelete] = useState<AdminCategory | null>(null);

  async function reload() {
    const response = await getAdminCategories();
    setItems(response.items);
  }

  useEffect(() => {
    void getAdminCategories()
      .then((response) => setItems(response.items))
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "Categories could not be loaded."));
  }, []);

  function startEdit(category: AdminCategory) {
    setEditing(category);
    setName(category.name);
    setSlug(category.slug);
    setParentId(category.parent_id ?? "");
    setSizeSystem(category.size_system);
    setIsActive(category.is_active);
  }

  function resetForm() {
    setEditing(null);
    setName("");
    setSlug("");
    setParentId("");
    setSizeSystem("clothing");
    setIsActive(true);
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    const payload = {
      name,
      slug,
      parent_id: parentId || null,
      size_system: sizeSystem,
      is_active: isActive,
      sort_order: editing?.sort_order ?? items.length,
    };
    try {
      if (editing) {
        await updateAdminCategory(editing.id, payload);
      } else {
        await createAdminCategory(payload);
      }
      resetForm();
      await reload();
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "The category could not be saved.");
    }
  }

  async function confirmDelete() {
    if (!pendingDelete) return;
    try {
      await deleteAdminCategory(pendingDelete.id);
      setPendingDelete(null);
      await reload();
    } catch (err: unknown) {
      setPendingDelete(null);
      setError(err instanceof ApiError ? err.message : "The category could not be deleted.");
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-serif text-4xl">Categories</h1>
        <p className="mt-2 text-sm text-charcoal-soft">Create parent categories and subcategories, then publish or hide them.</p>
      </div>
      {error ? <p className="border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</p> : null}

      <form onSubmit={(event) => void onSubmit(event)} className="grid gap-3 border border-line bg-white/80 p-5 md:grid-cols-2">
        <label className="flex flex-col gap-2 text-sm">
          Name
          <input
            value={name}
            onChange={(event) => {
              setName(event.target.value);
              if (!editing) setSlug(slugify(event.target.value));
            }}
            className="border border-line bg-ivory px-3 py-2"
            required
          />
        </label>
        <label className="flex flex-col gap-2 text-sm">
          Slug
          <input value={slug} onChange={(event) => setSlug(event.target.value)} className="border border-line bg-ivory px-3 py-2" required />
        </label>
        <label className="flex flex-col gap-2 text-sm">
          Parent category
          <select value={parentId} onChange={(event) => setParentId(event.target.value)} className="border border-line bg-ivory px-3 py-2">
            <option value="">None</option>
            {items
              .filter((category) => category.id !== editing?.id)
              .map((category) => (
                <option key={category.id} value={category.id}>
                  {category.name}
                </option>
              ))}
          </select>
        </label>
        <label className="flex flex-col gap-2 text-sm">
          Size system
          <select value={sizeSystem} onChange={(event) => setSizeSystem(event.target.value)} className="border border-line bg-ivory px-3 py-2">
            {SIZE_SYSTEMS.map((system) => (
              <option key={system} value={system}>
                {system.replace("_", " ")}
              </option>
            ))}
          </select>
        </label>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={isActive} onChange={(event) => setIsActive(event.target.checked)} />
          Active
        </label>
        <div className="flex gap-2">
          <button type="submit" className="bg-charcoal px-4 py-2 text-sm text-ivory">
            {editing ? "Save category" : "Add category"}
          </button>
          {editing ? (
            <button type="button" className="border border-line px-4 py-2 text-sm" onClick={resetForm}>
              Cancel
            </button>
          ) : null}
        </div>
      </form>

      <div className="overflow-x-auto border border-line bg-white/80">
        <table className="min-w-full text-left text-sm">
          <thead className="border-b border-line text-xs uppercase tracking-wide text-stone">
            <tr>
              <th className="px-3 py-3">Name</th>
              <th className="px-3 py-3">Slug</th>
              <th className="px-3 py-3">Parent</th>
              <th className="px-3 py-3">Products</th>
              <th className="px-3 py-3">Status</th>
              <th className="px-3 py-3">Actions</th>
            </tr>
          </thead>
          <tbody>
            {items.map((category) => (
              <tr key={category.id} className="border-b border-line/70">
                <td className="px-3 py-3">{category.name}</td>
                <td className="px-3 py-3">{category.slug}</td>
                <td className="px-3 py-3">{items.find((item) => item.id === category.parent_id)?.name ?? "—"}</td>
                <td className="px-3 py-3">{category.product_count}</td>
                <td className="px-3 py-3">{category.is_active ? "Active" : "Hidden"}</td>
                <td className="px-3 py-3">
                  <div className="flex gap-2">
                    <button type="button" className="border border-line px-2 py-1" onClick={() => startEdit(category)}>
                      Edit
                    </button>
                    <button type="button" className="border border-line px-2 py-1" onClick={() => setPendingDelete(category)}>
                      Delete
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {pendingDelete ? (
        <ConfirmDialog
          title="Delete this category?"
          message={
            pendingDelete.product_count || pendingDelete.child_count
              ? "This category still has products or subcategories. Deletion will be refused. Hide it instead if customers should no longer see it."
              : "This unused category will be removed. This cannot be undone."
          }
          confirmLabel="Delete"
          onCancel={() => setPendingDelete(null)}
          onConfirm={() => void confirmDelete()}
        />
      ) : null}
    </div>
  );
}
