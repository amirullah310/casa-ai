import assert from 'node:assert/strict';
import test from 'node:test';
import {
  canUseAssistant, containsPatientIdentifier, draftError, requestMessages,
  assistantErrorMessage, MAX_HISTORY, PII_WARNING,
} from './assistantChat.js';

test('only staff roles can use the assistant', () => {
  for (const role of ['frontoffice', 'analis', 'dokter', 'superadmin']) assert.equal(canUseAssistant(role), true, role);
  assert.equal(canUseAssistant('pasien'), false);
  assert.equal(canUseAssistant(undefined), false);
});

test('detects NIK and Indonesian phone numbers but not measurements', () => {
  assert.equal(containsPatientIdentifier('NIK 3201234567890123'), true);
  assert.equal(containsPatientIdentifier('telp 081234567890'), true);
  assert.equal(containsPatientIdentifier('+6281234567890'), true);
  assert.equal(containsPatientIdentifier('skala 0,8 µm/px, FPS 49, volume 3,5 mL'), false);
  assert.equal(containsPatientIdentifier('RM-000123'), false);
});

test('draft validation', () => {
  assert.equal(draftError('   '), 'Tulis pertanyaan terlebih dahulu.');
  assert.match(draftError('x'.repeat(2001)), /maksimal/);
  assert.equal(draftError('hubungi 081234567890'), PII_WARNING);
  assert.equal(draftError('Apa itu LIN?'), '');
});

test('request history alternates, skips errors, starts with user, and is capped', () => {
  const history = [
    { role: 'user', content: 'a' },
    { role: 'assistant', content: 'b' },
    { role: 'user', content: 'gagal' },
    { role: 'assistant', content: 'Server error', error: true },
  ];
  assert.deepEqual(requestMessages(history, ' c '), [
    { role: 'user', content: 'a' },
    { role: 'assistant', content: 'b' },
    { role: 'user', content: 'c' },
  ]);
  const long = Array.from({ length: 40 }, (_, i) => ({ role: i % 2 ? 'assistant' : 'user', content: String(i) }));
  const sent = requestMessages(long, 'akhir');
  assert.ok(sent.length <= MAX_HISTORY);
  assert.equal(sent[0].role, 'user');
  assert.equal(sent.at(-1).content, 'akhir');
  for (let i = 1; i < sent.length; i += 1) assert.notEqual(sent[i].role, sent[i - 1].role);
});

test('error messages prefer server detail', () => {
  assert.equal(assistantErrorMessage({ response: { status: 422, data: { detail: 'Hapus identitas' } } }), 'Hapus identitas');
  assert.match(assistantErrorMessage({ response: { status: 429, data: {} } }), /Batas/);
  assert.match(assistantErrorMessage({}), /tidak dapat dihubungi/);
});
