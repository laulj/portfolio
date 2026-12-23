import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  change, direction, fromInputTime, money, percent, price, quantity, toInputTime, UNKNOWN,
} from './format.ts';

test('money has two decimals and separators', () => {
  assert.equal(money(1234.5), '$1,234.50');
  assert.equal(money(0), '$0.00');
  assert.equal(money(null), UNKNOWN);
});

test('changes always carry their sign, except zero', () => {
  assert.equal(change(12), '+$12.00');
  assert.equal(change(-12), '-$12.00');
  assert.equal(change(0), '$0.00');
  assert.equal(percent(100), '+100.0%');
  assert.equal(percent(-3.25), '-3.3%');
  assert.equal(percent(0), '0.0%');
});

test('cheap coins keep their digits', () => {
  assert.equal(price(0.00001234), '$0.00001234');
  assert.equal(price(65000), '$65,000.00');
  assert.equal(quantity('0.12345678'), '0.12345678');
  assert.equal(quantity('100000'), '100,000');
});

test('a rounding error is neither a gain nor a loss', () => {
  assert.equal(direction(0.0001), 'flat');
  assert.equal(direction(5), 'gain');
  assert.equal(direction(-5), 'loss');
  assert.equal(direction(null), 'flat');
});

test('a local time survives the trip to the server and back', () => {
  const typed = '2026-12-23T14:30:00';
  assert.equal(toInputTime(new Date(fromInputTime(typed))), typed);
  assert.equal(fromInputTime(''), '');
});
