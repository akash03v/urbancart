import Image from "next/image";

export function ProductImage({
  src,
  alt,
  priority = false,
  sizes = "(min-width: 1024px) 25vw, (min-width: 768px) 33vw, 50vw",
  fit = "cover",
}: {
  src: string | null;
  alt: string;
  priority?: boolean;
  sizes?: string;
  fit?: "cover" | "contain";
}) {
  if (!src) {
    return <div className="flex h-full w-full items-center justify-center bg-ivory-deep text-sm text-stone">Image unavailable</div>;
  }

  return (
    <Image
      src={src}
      alt={alt}
      fill
      priority={priority}
      sizes={sizes}
      className={fit === "contain" ? "object-contain" : "object-cover"}
    />
  );
}
