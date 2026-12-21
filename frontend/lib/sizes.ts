const SIZE_RANK: Record<string, number> = {
  S: 0,
  M: 1,
  L: 2,
  XL: 3,
  "One Size": 100,
};

export function compareSizes(left: string, right: string): number {
  const leftRank = SIZE_RANK[left];
  const rightRank = SIZE_RANK[right];
  if (leftRank !== undefined || rightRank !== undefined) {
    return (leftRank ?? 50) - (rightRank ?? 50);
  }

  const leftNumber = Number(left);
  const rightNumber = Number(right);
  if (Number.isFinite(leftNumber) && Number.isFinite(rightNumber)) {
    return leftNumber - rightNumber;
  }

  return left.localeCompare(right);
}

export function sortSizes(sizes: string[]): string[] {
  return [...sizes].sort(compareSizes);
}
