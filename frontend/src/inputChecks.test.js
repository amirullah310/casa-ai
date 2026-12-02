import assert from 'node:assert/strict';
import test from 'node:test';
import { ACK_NOTE_MIN, inputAckReady, needsInputAck } from './inputChecks.js';

test('only flagged analyses need acknowledgement', () => {
  assert.equal(needsInputAck({ input_checks: { status: 'needs_review' } }), true);
  assert.equal(needsInputAck({ input_checks: { status: 'ok' } }), false);
  assert.equal(needsInputAck({}), false); // analisis lama tanpa pemeriksaan
  assert.equal(needsInputAck(null), false);
});

test('acknowledgement needs the checkbox and a long enough note', () => {
  const note = 'x'.repeat(ACK_NOTE_MIN);
  assert.equal(inputAckReady({ confirmed: true, note }), true);
  assert.equal(inputAckReady({ confirmed: false, note }), false);
  assert.equal(inputAckReady({ confirmed: true, note: `   ${'x'.repeat(ACK_NOTE_MIN - 1)}   ` }), false);
  assert.equal(inputAckReady(undefined), false);
});
