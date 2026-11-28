const test = require('node:test');
const assert = require('node:assert/strict');
const replay = require('../src/assets/release-review.json');

test('release replay blocks the first European sample and accepts only current evidence', () => {
  const { evidence, policy, decisions, delivery } = replay;
  const { initial, retest } = evidence.europe;
  const [hold, repair, approval] = decisions;
  const unchanged = [evidence.api.id, evidence.database.id, evidence.apac.id];
  const healthy = sample =>
    sample.p95_ms <= policy.p95_limit_ms &&
    sample.error_rate_pct <= policy.error_rate_limit_pct;

  assert.equal(replay.data_source, 'synthetic');
  assert.equal(healthy(initial), false);
  assert.equal(initial.error_rate_pct <= policy.error_rate_limit_pct, true);
  assert.equal(healthy(retest), true);
  assert.equal(healthy(evidence.apac), true);
  assert.equal(hold.type, 'hold');
  assert.deepEqual(hold.basis, [initial.id]);
  assert.equal(retest.supersedes, initial.id);
  assert.deepEqual(repair.rerun, [retest.id]);
  assert.deepEqual(repair.reuse, unchanged);
  assert.equal(policy.require_review, true);
  assert.ok(approval.reviewer_role);
  assert.equal(approval.type, 'accept');
  assert.deepEqual(approval.basis, [...unchanged, retest.id]);
  assert.equal(delivery.production_change_executed, false);
});
