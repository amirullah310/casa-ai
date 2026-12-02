import assert from 'node:assert/strict';
import test from 'node:test';
import { VIDEO_ACCEPT, isVideoFile } from './videoUpload.js';

test('accepts common microscope video formats', () => {
  for (const name of ['sampel.mp4', 'REKAMAN.MOV', 'a.avi', 'b.mkv', 'c.webm', 'd.m4v']) {
    assert.equal(isVideoFile({ name, type: '' }), true, name);
  }
});

test('rejects photos, including renamed ones reported as images', () => {
  assert.equal(isVideoFile({ name: 'preparat.jpg', type: 'image/jpeg' }), false);
  assert.equal(isVideoFile({ name: 'preparat.png', type: '' }), false);
  assert.equal(isVideoFile({ name: 'foto.mp4', type: 'image/jpeg' }), false);
  assert.equal(isVideoFile({ name: 'tanpa-ekstensi', type: 'video/mp4' }), false);
  assert.equal(isVideoFile(null), false);
});

test('file picker does not offer images', () => {
  assert.equal(VIDEO_ACCEPT.includes('image'), false);
});
