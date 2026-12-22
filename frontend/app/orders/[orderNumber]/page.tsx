import { redirect } from "next/navigation";

export const instant = false;

export default async function OrderRedirectPage({ params }: { params: Promise<{ orderNumber: string }> }) {
  const { orderNumber } = await params;
  redirect(`/account/orders/${orderNumber}`);
}
