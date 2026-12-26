// What the assistant says about the products chosen on the page (components/chat/SelectionAnswer).
import assert from "node:assert/strict";
import { test } from "node:test";
import { summarizeSelection } from "../src/selectionSummary.ts";

const weights = { energy: 0.5, cost: 0.3, service: 0.2 };
const product = (id, score, points, over = {}) =>
  ({ id, score, points, price_tl: 1000, total_cost_tl: 2000, imputed: [], ...over });

test("one product: its strongest and weakest criterion, nothing to compare", () => {
  const s = summarizeSelection([product("a", 70, { energy: 45, cost: 6, service: 19 })], weights);
  assert.deepEqual(s.order, ["a"]);
  assert.deepEqual(s.traits.a, { best: "service", worst: "cost" }); // 95 and 20 out of 100
  assert.equal(s.lead, null);
  assert.equal(s.cheapest, null);
  assert.equal(s.lowestTotal, null);
});

test("a criterion without data is neither a strength nor a weakness", () => {
  const s = summarizeSelection(
    [product("a", 60, { energy: 30, cost: 29, service: 2 }, { imputed: ["service"] })], weights);
  assert.deepEqual(s.traits.a, { best: "cost", worst: "energy" });
});

test("nothing to name when the criteria are equal or unknown", () => {
  const same = summarizeSelection([product("a", 50, { energy: 25, cost: 15, service: 10 })], weights);
  assert.deepEqual(same.traits.a, { best: null, worst: null });
  const other = summarizeSelection([product("a", 50, {})], weights); // a method without points
  assert.deepEqual(other.traits.a, { best: null, worst: null });
});

test("several products: order, who leads and which criterion makes the difference", () => {
  const s = summarizeSelection([
    product("low", 55, { energy: 25, cost: 20, service: 10 }, { price_tl: 900, total_cost_tl: 3000 }),
    product("top", 80, { energy: 45, cost: 17, service: 18 }, { price_tl: 1500, total_cost_tl: 1800 }),
    product("mid", 60, { energy: 30, cost: 18, service: 12 }, { total_cost_tl: null }),
  ], weights);
  assert.deepEqual(s.order, ["top", "mid", "low"]);
  assert.deepEqual(s.lead, { tie: false, first: "top", second: "mid", reason: "energy" });
  assert.equal(s.cheapest, "low");
  assert.deepEqual(s.lowestTotal, { id: "top", unknown: 1 });
});

test("the reason for a lead never comes from filled-in data", () => {
  const s = summarizeSelection([
    product("top", 80, { energy: 45, cost: 20, service: 15 }),
    product("next", 70, { energy: 20, cost: 18, service: 14 }, { imputed: ["energy"] }),
  ], weights);
  assert.equal(s.lead.reason, "cost");
});

test("equal rounded scores are a tie, and no winner is named for equal or unknown money", () => {
  const s = summarizeSelection([
    product("a", 70.2, { energy: 30, cost: 20, service: 20 }, { total_cost_tl: null }),
    product("b", 69.8, { energy: 35, cost: 20, service: 15 }),
  ], weights);
  assert.deepEqual(s.lead, { tie: true, score: 70 });
  assert.equal(s.cheapest, null); // same price
  assert.equal(s.lowestTotal, null); // only one known
});

test("a criterion with weight zero is left out", () => {
  const s = summarizeSelection(
    [product("a", 50, { energy: 0, cost: 40, service: 10 })], { energy: 0, cost: 0.5, service: 0.5 });
  assert.deepEqual(s.traits.a, { best: "cost", worst: "service" });
});
