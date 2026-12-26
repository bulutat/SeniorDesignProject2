import test from "node:test";
import assert from "node:assert/strict";
import { followSelection } from "../src/selectionFeed.ts";

const msg = (id, extra = {}) => ({ id, ...extra });
const turn = [msg(10), msg(11, { selection: "new" })];
const shown = [msg(1), msg(2, { selection: "old" })];
const talk = [msg(1), msg(2)];
const ids = (messages) => messages.map((m) => m.id);

test("an empty chat starts with the selection, even of one product", () => {
  assert.deepEqual(followSelection([], turn, 1), turn);
});

test("the last answer about the selection is replaced in place", () => {
  const next = followSelection([...talk.map((m) => msg(m.id + 100)), ...shown], turn, 2);
  assert.deepEqual(ids(next), [101, 102, 1, 2]);
  assert.equal(next[3].selection, "new");
});

test("clearing the selection takes its answer away", () => {
  assert.deepEqual(followSelection(shown, null, 0), []);
});

test("a conversation that moved on is not interrupted by a single product", () => {
  assert.equal(followSelection(talk, turn, 1), talk);
});

test("a conversation that moved on gets the comparison of two", () => {
  assert.deepEqual(ids(followSelection(talk, turn, 2)), [1, 2, 10, 11]);
});

test("nothing selected changes nothing elsewhere", () => {
  assert.equal(followSelection(talk, null, 0), talk);
});
