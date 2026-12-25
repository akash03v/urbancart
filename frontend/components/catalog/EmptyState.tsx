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
    <div className="border border-line bg-paper px-6 py-16 text-center">
      <h2 className="font-serif text-3xl">{title}</h2>
      <p className="mx-auto mt-3 max-w-lg text-sm leading-7 text-charcoal-soft">{message}</p>
      <Link href={href} className="btn-line mt-8">
        {action}
      </Link>
    </div>
  );
}
