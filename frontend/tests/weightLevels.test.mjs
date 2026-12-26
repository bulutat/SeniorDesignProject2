// What the "My priorities" panel sends for its choices (components/WeightPanel).
import assert from "node:assert/strict";
import { test } from "node:test";
import { defaultLevels, levelsOf, weightsFor } from "../src/weightLevels.ts";

// The refrigerator defaults of config/categories.yaml.
const weights = {
  energy_efficiency: 0.25, lifetime_cost: 0.25, durability: 0.2, service: 0.1, price_advantage: 0.1, satisfaction: 0.1,
};
const category = { id: "refrigerator", criteria: Object.entries(weights).map(([id, weight]) => ({ id, weight })) };
const start = defaultLevels(category);

test("the starting choices round the default weights to important and very important", () => {
  assert.deepEqual(start, {
    energy_efficiency: "high", lifetime_cost: "high", durability: "high",
    service: "normal", price_advantage: "normal", satisfaction: "normal",
  });
});

test("unchanged choices keep the default weights instead of their rounding", () => {
  assert.equal(weightsFor(category, start), null);
});

test("a choice changed and changed back is unchanged", () => {
  const changed = { ...start, price_advantage: "none" };
  assert.equal(weightsFor(category, { ...changed, price_advantage: start.price_advantage }), null);
});

test("any changed choice sends all of them", () => {
  assert.deepEqual(weightsFor(category, { ...start, energy_efficiency: "none" }), {
    energy_efficiency: 0, lifetime_cost: 2, durability: 2, service: 1, price_advantage: 1, satisfaction: 1,
  });
  assert.deepEqual(weightsFor(category, { ...start, service: "high" }), {
    energy_efficiency: 2, lifetime_cost: 2, durability: 2, service: 2, price_advantage: 1, satisfaction: 1,
  });
});

test("the panel shows the choices behind the weights in use", () => {
  assert.deepEqual(levelsOf(category, null), start);
  const sent = weightsFor(category, { ...start, durability: "none" });
  assert.deepEqual(levelsOf(category, sent), { ...start, durability: "none" });
});
