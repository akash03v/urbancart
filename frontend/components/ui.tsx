import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode } from "react";

export function PageShell({ children }: { children: ReactNode }) {
  return <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-8 px-6 py-16">{children}</main>;
}

export function Card({ children }: { children: ReactNode }) {
  return <section className="border border-line bg-white/70 p-8">{children}</section>;
}

export function Field({
  label,
  ...props
}: InputHTMLAttributes<HTMLInputElement> & { label: string }) {
  return (
    <label className="flex flex-col gap-2 text-sm font-medium text-charcoal-soft">
      {label}
      <input
        className="border border-line bg-ivory px-3 py-2.5 text-base text-charcoal outline-none ring-gold/40 focus:ring-2"
        {...props}
      />
    </label>
  );
}

export function Button({
  children,
  variant = "primary",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" }) {
  const styles =
    variant === "primary"
      ? "bg-charcoal text-ivory hover:bg-charcoal-soft"
      : "border border-charcoal bg-transparent text-charcoal hover:bg-ivory-deep";

  return (
    <button
      className={`inline-flex items-center justify-center px-5 py-2.5 text-sm tracking-wide transition-colors duration-200 disabled:cursor-not-allowed disabled:opacity-60 ${styles}`}
      {...props}
    >
      {children}
    </button>
  );
}

export function Alert({ children }: { children: ReactNode }) {
  return <p className="border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{children}</p>;
}
