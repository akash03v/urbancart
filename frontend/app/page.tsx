import { Suspense } from "react";
import { ApiError, getHealth, getReady } from "@/lib/api";

type StatusCard = {
  label: string;
  ok: boolean;
  detail: string;
};

async function loadStatus(): Promise<StatusCard[]> {
  const cards: StatusCard[] = [];

  try {
    const health = await getHealth();
    cards.push({
      label: "FastAPI backend",
      ok: health.status === "ok",
      detail: `GET /api/v1/health returned status "${health.status}".`,
    });
  } catch (error) {
    const message = error instanceof Error ? error.message : "Unknown error";
    cards.push({
      label: "FastAPI backend",
      ok: false,
      detail: `Could not reach FastAPI: ${message}`,
    });
  }

  try {
    const ready = await getReady();
    cards.push({
      label: "PostgreSQL database",
      ok: ready.database === "connected",
      detail: `GET /api/v1/health/ready reported database "${ready.database}".`,
    });
  } catch (error) {
    const message =
      error instanceof ApiError
        ? error.message
        : error instanceof Error
          ? error.message
          : "Unknown error";
    cards.push({
      label: "PostgreSQL database",
      ok: false,
      detail: `Database readiness check failed: ${message}`,
    });
  }

  return cards;
}

async function StatusCards() {
  const cards = await loadStatus();

  return (
    <section className="grid gap-4">
      {cards.map((card) => (
        <article
          key={card.label}
          className="rounded-2xl border border-zinc-200 bg-white p-5 shadow-sm"
        >
          <div className="flex items-center justify-between gap-4">
            <h2 className="text-lg font-medium text-zinc-900">{card.label}</h2>
            <span
              className={`rounded-full px-3 py-1 text-sm font-medium ${
                card.ok ? "bg-emerald-100 text-emerald-800" : "bg-red-100 text-red-800"
              }`}
            >
              {card.ok ? "Connected" : "Unavailable"}
            </span>
          </div>
          <p className="mt-3 text-sm leading-6 text-zinc-600">{card.detail}</p>
        </article>
      ))}
    </section>
  );
}

function StatusFallback() {
  return (
    <section className="grid gap-4">
      <article className="rounded-2xl border border-zinc-200 bg-white p-5 shadow-sm">
        <p className="text-sm text-zinc-600">Checking FastAPI and PostgreSQL…</p>
      </article>
    </section>
  );
}

export default function HomePage() {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-8 px-6 py-16">
      <div className="space-y-3">
        <p className="text-sm font-medium uppercase tracking-wide text-zinc-500">UrbanCart</p>
        <h1 className="text-3xl font-semibold tracking-tight">Development status</h1>
        <p className="text-sm text-zinc-600">
          Authentication is available from the header. Catalogue and checkout come later.
        </p>
        <p className="max-w-2xl text-zinc-600">
          This temporary page reads live results from FastAPI. Next.js does not connect to
          PostgreSQL directly.
        </p>
      </div>

      <Suspense fallback={<StatusFallback />}>
        <StatusCards />
      </Suspense>
    </main>
  );
}
