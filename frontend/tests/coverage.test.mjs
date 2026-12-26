// What the data of one category really holds, shown in the guide (components/guide/Coverage).
import assert from "node:assert/strict";
import { test } from "node:test";
import { coverage } from "../src/coverage.ts";

const product = (over = {}) => ({
  price_tl: 1000, energy_class: "C", total_cost_tl: 2000, n_reviews: 10,
  points: { energy_efficiency: 10, durability: 5 }, imputed: [], ...over,
});

test("no products, nothing to say", () => {
  assert.equal(coverage([], ["durability"], 5), null);
});

test("counts what is known and adds up the reviews", () => {
  const c = coverage([
    product(),
    product({ price_tl: null, total_cost_tl: null, n_reviews: 4 }),
    product({ energy_class: null, n_reviews: 5, imputed: ["durability"] }),
  ], ["energy_efficiency", "durability"], 5);
  assert.equal(c.total, 3);
  assert.equal(c.reviews, 19);
  assert.deepEqual(c.fields, { price: 2, energyClass: 2, totalCost: 2, enoughReviews: 2 });
  assert.deepEqual(c.criteria, { energy_efficiency: 3, durability: 2 });
});

test("a method without points per criterion says nothing about the criteria", () => {
  assert.equal(coverage([product({ points: {} })], ["durability"], 5).criteria, null);
});
