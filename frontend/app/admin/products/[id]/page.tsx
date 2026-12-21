"use client";

import { useParams } from "next/navigation";
import { ProductEditor } from "@/components/admin/ProductEditor";

export default function EditProductPage() {
  const params = useParams<{ id: string }>();
  return <ProductEditor productId={params.id} />;
}
