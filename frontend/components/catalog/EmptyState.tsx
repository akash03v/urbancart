import Link from "next/link";

export function EmptyState({
  title,
  message,
  href = "/shop",
  action = "View all products",
}: {
  title: string;
  message: string;
  href?: string;
  action?: string;
}) {
  return (
    <div className="border border-line bg-white/60 px-6 py-16 text-center">
      <h2 className="font-serif text-3xl">{title}</h2>
      <p className="mx-auto mt-3 max-w-lg text-sm leading-7 text-charcoal-soft">{message}</p>
      <Link href={href} className="mt-8 inline-flex border border-charcoal px-5 py-2.5 text-xs tracking-[0.16em] uppercase">
        {action}
      </Link>
    </div>
  );
}
