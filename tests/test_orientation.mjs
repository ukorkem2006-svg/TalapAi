import assert from 'node:assert/strict';
import test from 'node:test';
import {scoreInterests} from '../app/static/orientation-scores.js';
import {readCareerAnswers} from '../app/static/path-progress.js';

const activities = [
  ['technology', 'Build a prototype'],
  ['research', 'Plan an experiment'],
  ['design', 'Sketch a poster'],
  ['technology', 'Repair a tool'],
  ['research', 'Compare the results'],
  ['design', 'Make a short film'],
];

test('scores whole activities and explains a leading direction with its highest-rated item', () => {
  const result = scoreInterests(activities, [5, 4, 1, 4, 3, 3]);
  assert.deepEqual(result.ordered.map(({key, score}) => [key, score]), [
    ['technology', 4.5], ['research', 3.5], ['design', 2],
  ]);
  assert.deepEqual(result.leads, ['technology']);
  assert.equal(result.ordered[0].example, 'Build a prototype');
  assert.equal(result.ordered[0].rating, 5);
});

test('preserves tied leaders without choosing a single winner', () => {
  const result = scoreInterests(activities, [5, 4, 1, 4, 5, 2]);
  assert.deepEqual(result.leads, ['technology', 'research']);
});

test('withholds a leading direction for equal or at-most-neutral scores', () => {
  const equal = scoreInterests(activities, [5, 5, 5, 4, 4, 4]);
  assert.equal(equal.balanced, true);
  assert.deepEqual(equal.leads, []);
  const neutral = scoreInterests(activities, [3, 3, 2, 3, 2, 1]);
  assert.equal(neutral.balanced, false);
  assert.deepEqual(neutral.leads, []);
});

test('reads a partial legacy answer array used by the planner', () => {
  const originalStorage = Object.getOwnPropertyDescriptor(globalThis, 'localStorage');
  const legacyStorage = new Map([['talap-career-answers-v1', '[5,4,1]']]);
  Object.defineProperty(globalThis, 'localStorage', {
    configurable: true,
    value: {getItem: key => legacyStorage.get(key) ?? null},
  });
  try {
    assert.deepEqual(readCareerAnswers(24), [5, 4, 1]);
  } finally {
    if (originalStorage) Object.defineProperty(globalThis, 'localStorage', originalStorage);
    else delete globalThis.localStorage;
  }
});
