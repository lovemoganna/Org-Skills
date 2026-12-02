const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

function loadWebCore() {
  const context = vm.createContext(Object.create(null));
  for (const name of ['legion_host', 'natural_host', 'web_legion']) {
    const file = path.resolve(__dirname, '..', `${name}.js`);
    vm.runInContext(fs.readFileSync(file, 'utf8'), context, { filename: file });
  }
  assert.equal(vm.runInContext('typeof require', context), 'undefined');
  return context;
}

test('executes and verifies a dependent read plan without Node modules', async () => {
  const core = loadWebCore();
  const approvedAdapters = {
    'audit.pr': { effect: 'read', names: ['mcp__audit_pr'], check: x => x?.sha === 'result' },
    'audit.file': { effect: 'read', names: ['mcp__audit_file'], check: x => x?.sha === 'result' }
  };
  const runner = core.webLegion(core, {
    tools: { mcp__audit_pr: async () => ({ sha: 'result' }), mcp__audit_file: async ({ sha }) => ({ sha }) },
    approvedAdapters,
    select: async () => ({
      actions: [
        { id: 'pr', kind: 'tool', target: 'audit.pr', args: {} },
        { id: 'file', kind: 'tool', target: 'audit.file', args: { sha: { $from: 'pr', path: ['raw','sha'] } }, depends_on: ['pr'] }
      ], acceptance: [{ id: 'result', evidence_from: ['file'] }]
    }),
    verify: async ({ state }) => ({ checks: [{ id: 'result', passed: state.results.file.raw.sha === 'result', evidence: { checked: true } }] })
  });
  const outcome = await runner.run('Verify one fixture using its PR receipt');
  assert.equal(outcome.status, 'VERIFIED');
  assert.equal(outcome.state.trace.length, 2);
});

test('rejects write adapters and steps beyond the approved read scope', async () => {
  const core = loadWebCore();
  const config = {
    tools: { mcp__audit_pr: async () => assert.fail('Unexpected dispatch') },
    approvedAdapters: { 'audit.pr': { effect: 'read', names: ['mcp__audit_pr'], check: () => true } },
    select: async () => ({ actions: [{ id: 'write', kind: 'tool', target: 'github.create_file' }] }),
    verify: async () => assert.fail('Unexpected verification')
  };
  assert.throws(() => core.webLegion(core, { ...config,
    approvedAdapters: { 'audit.write': { effect: 'write', names: ['mcp__audit_pr'], check: () => true } }
  }), /only read adapters/);
  await assert.rejects(core.webLegion(core, config).run('Try a write'), /outside the web read scope/);
});
