import assert from 'node:assert/strict';
import test from 'node:test';
import { labContact, telHref, whatsappNumber } from './labContact.js';

test('normalizes Indonesian WhatsApp numbers for wa.me', () => {
  assert.equal(whatsappNumber('0812-3456-7890'), '6281234567890');
  assert.equal(whatsappNumber('+62 812 3456 7890'), '6281234567890');
  assert.equal(whatsappNumber('6281234567890'), '6281234567890');
  assert.equal(whatsappNumber('812 3456 7890'), '6281234567890');
  assert.equal(whatsappNumber('  '), '');
  assert.equal(whatsappNumber(undefined), '');
});

test('builds tel links without formatting characters', () => {
  assert.equal(telHref('(0645) 123-456'), 'tel:0645123456');
  assert.equal(telHref('+62 645 123456'), 'tel:+62645123456');
  assert.equal(telHref(''), '');
});

test('shows nothing when no contact is configured', () => {
  const contact = labContact({});
  assert.equal(contact.configured, false);
  assert.deepEqual(contact.channels, []);
});

test('lists configured channels in order and skips invalid email', () => {
  const contact = labContact({
    VITE_LAB_NAME: ' Lab Andrologi ',
    VITE_LAB_WHATSAPP: '0812 3456 7890',
    VITE_LAB_PHONE: '(0645) 123456',
    VITE_LAB_EMAIL: 'bukan-email',
    VITE_LAB_HOURS: 'Senin–Jumat 08.00–15.00',
  });
  assert.equal(contact.configured, true);
  assert.equal(contact.name, 'Lab Andrologi');
  assert.deepEqual(contact.channels.map((c) => c.kind), ['whatsapp', 'phone']);
  assert.equal(contact.channels[0].href, 'https://wa.me/6281234567890');
});

test('address alone counts as configured', () => {
  assert.equal(labContact({ VITE_LAB_ADDRESS: 'Jl. Contoh No. 1' }).configured, true);
});
