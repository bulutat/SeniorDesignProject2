// Which scene plays when the category changes (components/CategorySwitch).
import assert from "node:assert/strict";
import { test } from "node:test";
import { switchScene } from "../src/switchScene.ts";

const can = { reducedMotion: false, webgl: true };

test("each category has its own scene", () => {
  assert.equal(switchScene("refrigerator", "washing_machine", can), "wash");
  assert.equal(switchScene("washing_machine", "refrigerator", can), "cold");
});

test("nothing plays when the category does not change or on the first load", () => {
  assert.equal(switchScene("refrigerator", "refrigerator", can), null);
  assert.equal(switchScene(null, "refrigerator", can), null);
});

test("a category without a scene changes without one", () => {
  assert.equal(switchScene("refrigerator", "dishwasher", can), null);
  assert.equal(switchScene("refrigerator", "toString", can), null);
});

test("nothing plays for reduced motion or without WebGL", () => {
  assert.equal(switchScene("refrigerator", "washing_machine", { ...can, reducedMotion: true }), null);
  assert.equal(switchScene("refrigerator", "washing_machine", { ...can, webgl: false }), null);
});
