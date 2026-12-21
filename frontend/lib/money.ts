export function paiseToRupees(paise: number): number {
  return paise / 100;
}

export function rupeesToPaise(rupees: number): number {
  return Math.round(rupees * 100);
}

export function parsePriceParam(value: string | undefined): number | undefined {
  if (!value) return undefined;
  const rupees = Number(value);
  if (!Number.isFinite(rupees) || rupees < 0) return undefined;
  return rupeesToPaise(rupees);
}

export function formatPaise(paise: number): string {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(paiseToRupees(paise));
}

export function discountPercent(regularPaise: number, sellingPaise: number): number | null {
  if (regularPaise <= sellingPaise) {
    return null;
  }
  return Math.round(((regularPaise - sellingPaise) / regularPaise) * 100);
}
