import { test } from "node:test";
import assert from "node:assert/strict";
import { formatKes } from "../lib/money.ts";

test("formats whole shillings like the backend", () => {
  assert.equal(formatKes(0), "KSh 0");
  assert.equal(formatKes(4500), "KSh 4,500");
  assert.equal(formatKes(1250000), "KSh 1,250,000");
  assert.equal(formatKes(-300), "-KSh 300");
});

test("rejects fractions of a shilling", () => {
  assert.throws(() => formatKes(10.5), TypeError);
});
