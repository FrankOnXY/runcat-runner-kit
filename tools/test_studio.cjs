"use strict";

const {test} = require("node:test");
const assert = require("node:assert/strict");
const {editLoop, transitions} = require("../runnerkit/studio.js");

const start = {order: [0, 1, 2, 3], index: 1, frameMs: 32};

test("editing keeps source indices stable without mutating the initial order", () => {
  const shifted = editLoop(start, "first");
  assert.deepEqual(shifted.order, [1, 2, 3, 0]);
  assert.equal(shifted.index, 0);
  const reversed = editLoop(shifted, "reverse");
  assert.deepEqual(reversed.order, [0, 3, 2, 1]);
  assert.equal(reversed.index, 3);
  assert.equal(editLoop(reversed, "remove").index, 2);
  const moved = editLoop(start, "left");
  assert.deepEqual(moved.order, [1, 0, 2, 3]);
  assert.deepEqual(editLoop(moved, "right"), start);
  assert.deepEqual(editLoop(start, "repeat").order, [0, 1, 1, 2, 3]);
  assert.deepEqual(editLoop(start, "insert", 3).order, [0, 1, 3, 2, 3]);
  assert.deepEqual(start.order, [0, 1, 2, 3]);
});

test("ping-pong has no repeated endpoints and preserves the Gallery frame bounds", () => {
  for (let n = 2; n <= 30; n++) {
    const order = Array.from({length: n}, (_, i) => i);
    const state = {...start, order};
    const loop = editLoop(state, "bounce");
    assert.deepEqual(loop.order, n > 16 ? order : [...order, ...order.slice(1, -1).reverse()]);
    assert.equal(editLoop(state, "remove").order.length, Math.max(n - 1, 2));
    assert.equal(editLoop(state, "repeat").order.length, Math.min(n + 1, 30));
  }
});

test("changes include the seam, exact holds and ties", () => {
  const matrix = [[0, 3, 12], [3, 0, 8], [12, 8, 0]];
  assert.deepEqual(transitions([0, 1, 1, 2], matrix), {changes: [3, 0, 8, 12], seam: 12, holds: 1, largest: 3});
  assert.equal(transitions([0, 1, 0], matrix).largest, 0);
  assert.equal(transitions([2, 2], matrix).holds, 2);
});

test("duration is bounded independently of preview speed", () => {
  for (const ms of [20, 40, 1000]) assert.equal(editLoop(start, "duration", ms).frameMs, ms);
  for (const ms of [19, 1001, 30.5, NaN]) assert.equal(editLoop(start, "duration", ms), start);
});
