// The cards of an assistant answer show what the product list shows (components/chat/ChatMessages).
import assert from "node:assert/strict";
import { test } from "node:test";
import { asListed } from "../src/listedProducts.ts";

const answered = [{ id: "a", score: 75, label: "recommended" }, { id: "b", score: 69, label: "recommended" }];

test("a product on the page is shown with the page's score and label, in the answer's order", () => {
  const listed = [{ id: "b", score: 80, label: "recommended" }, { id: "a", score: 74, label: "neutral" }];
  assert.deepEqual(asListed(answered, listed), [listed[1], listed[0]]);
});

test("a product that is not on the page, of the other category, keeps the answer's own numbers", () => {
  const listed = [{ id: "b", score: 80, label: "recommended" }];
  assert.deepEqual(asListed(answered, listed), [answered[0], listed[0]]);
});

test("before the list is here the answer is shown as it came", () => {
  assert.deepEqual(asListed(answered, []), answered);
});

test("an answer without products stays empty", () => {
  assert.deepEqual(asListed([], answered), []);
});
