import assert from "node:assert/strict";
import test from "node:test";
import { discountPercent, formatPaise, paiseToRupees, rupeesToPaise } from "./money.ts";

test("converts paise to rupees and back", () => {
  assert.equal(paiseToRupees(89900), 899);
  assert.equal(rupeesToPaise(899), 89900);
});

test("formats rupees with two decimal places", () => {
  const formatted = formatPaise(89900);
  assert.match(formatted, /899\.00/);
});

test("calculates discount percentage from compare-at pricing", () => {
  assert.equal(discountPercent(119900, 89900), 25);
  assert.equal(discountPercent(89900, 89900), null);
});
