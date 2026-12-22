import assert from "node:assert/strict";
import test from "node:test";
import { addressFromFormData, normalizeAddressWrite, normalizeIndianPhone, normalizePin, validateAddressWrite } from "./address.ts";

test("normalizes formatted Indian phone numbers", () => {
  assert.equal(normalizeIndianPhone("+91 89991 52842"), "8999152842");
  assert.equal(normalizeIndianPhone("08999152842"), "8999152842");
  assert.equal(normalizeIndianPhone("0091 8999152842"), "8999152842");
  assert.equal(normalizeIndianPhone("12345"), null);
});

test("normalizes PIN codes with spaces", () => {
  assert.equal(normalizePin("414 202"), "414202");
  assert.equal(normalizePin("414202"), "414202");
  assert.equal(normalizePin("014202"), null);
});

test("rejects address payloads the API would 422", () => {
  const base = {
    label: "home" as const,
    recipient_name: "akash harkar",
    phone: "8999152842",
    line1: "12 Main Road",
    city: "Pune",
    state: "Maharashtra",
    postal_code: "414202",
    country: "IN",
  };
  assert.equal(validateAddressWrite(base), null);
  assert.equal(validateAddressWrite({ ...base, line1: "pu" }), "Enter a complete street address.");
  assert.equal(validateAddressWrite({ ...base, recipient_name: "A" }), "Enter the recipient's full name.");
});

test("reads submitted address values from FormData", () => {
  const data = new FormData();
  data.set("label", "home");
  data.set("recipient_name", "akash harkar");
  data.set("phone", "+91 89991 52842");
  data.set("line1", "12 Main Road");
  data.set("city", "Pune");
  data.set("state", "Maharashtra");
  data.set("postal_code", "414 202");
  const payload = normalizeAddressWrite(addressFromFormData(data));
  assert.equal(payload.phone, "8999152842");
  assert.equal(payload.postal_code, "414202");
  assert.equal(payload.line1, "12 Main Road");
  assert.equal(payload.country, "IN");
});
