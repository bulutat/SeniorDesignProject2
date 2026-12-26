// The distribution of scores by label, drawn in the guide (components/guide/LabelChart).
import assert from "node:assert/strict";
import { test } from "node:test";
import { scoreBands } from "../src/scoreBands.ts";

const item = (score, label) => ({ score, label });

test("no products, no picture", () => {
  assert.equal(scoreBands([]), null);
});

test("every product is in one column, the highest score in the last one", () => {
  const bands = scoreBands([item(50, "not_recommended"), item(60, "neutral"), item(80, "recommended")], 3);
  assert.deepEqual(bands.columns.map((c) => c.total), [1, 1, 1]);
  assert.equal(bands.low, 50);
  assert.equal(bands.high, 80);
  assert.equal(bands.columns.at(-1).counts.recommended, 1);
});

test("counts and limits come from the labels the products have", () => {
  const bands = scoreBands([
    item(40, "not_recommended"), item(45, "not_recommended"), item(60, "neutral"),
    item(70, "recommended"), item(90, "recommended"), item(95, "low_data"), item(30, "low_data"),
  ]);
  assert.deepEqual(bands.counts, { recommended: 2, neutral: 1, not_recommended: 2, low_data: 2 });
  assert.equal(bands.recommendedFrom, 70); // the product with little data does not move the limits
  assert.equal(bands.notRecommendedTo, 45);
});

test("one score for all products does not divide by zero", () => {
  const bands = scoreBands([item(70, "neutral"), item(70, "neutral")], 10);
  assert.equal(bands.columns.length, 1);
  assert.equal(bands.columns[0].total, 2);
  assert.equal(bands.recommendedFrom, null);
  assert.equal(bands.notRecommendedTo, null);
});
