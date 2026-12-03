import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';

const source = readFileSync(new URL('../web/app.js', import.meta.url), 'utf8');
const removeStart = source.indexOf('async function remove(id) {');
const removeEnd = source.indexOf('\nasync function download(', removeStart);
const confirmStart = source.indexOf("$('delete-dialog').addEventListener('close'");
const confirmEnd = source.indexOf("\nfor (const id of ['home'", confirmStart);
assert.ok(removeStart >= 0 && removeEnd > removeStart && confirmStart >= 0 && confirmEnd > confirmStart);
const guards = ['busy', 'dirty'].map((name) => source.match(new RegExp(`^const ${name} = .*;$`, 'm'))[0]).join('\n');
const script = new vm.Script(`${guards}\n${source.slice(removeStart, removeEnd)}\n${source.slice(confirmStart, confirmEnd)}`);

function setup({epoch = 0, fail = false} = {}) {
  const record = {id: 'reference', draft: {title: 'Java 开发参考简历（虚构）'},
    saved: {revision: 4}, epoch, savedEpoch: 0, timer: null, blob: 'blob:reference'};
  const nodes = new Map(), actions = new Map(), requests = [], revoked = [];
  let refreshes = 0;
  const node = (id) => {
    if (!nodes.has(id)) nodes.set(id, {textContent: '', disabled: false, open: false,
      addEventListener(_event, listener) { this.onClose = listener; },
      showModal() { this.open = true; },
      close() { this.open = false; this.onClose(); }});
    return nodes.get(id);
  };
  const context = vm.createContext({deleting: null, records: new Map([['reference', record], ['copy', {}]]),
    $: node, act: (id, action) => actions.set(id, action), load: async () => record,
    json: async (path, options) => { requests.push({path, ...options}); if (fail) throw new Error('删除失败'); },
    clearTimeout, URL: {revokeObjectURL: (url) => revoked.push(url)},
    refreshList: async () => { refreshes++; }});
  script.runInContext(context);
  return {context, record, node, requests, revoked, actions, refreshes: () => refreshes};
}

test('opening and cancelling reference deletion makes no request', async () => {
  const state = setup();
  await state.context.remove('reference');
  assert.equal(state.node('delete-dialog').open, true);
  assert.match(state.node('delete-name').textContent, /Java 开发参考简历/);
  state.node('delete-dialog').close();
  assert.equal(state.context.deleting, null);
  assert.equal(state.requests.length, 0);
  assert.equal(state.context.records.has('reference'), true);
});

test('confirming deletes only the selected reference using its current revision', async () => {
  const state = setup({epoch: 1});
  await state.context.remove('reference');
  assert.match(state.node('delete-warning').textContent, /未保存/);
  await state.actions.get('delete-confirm')();
  assert.equal(state.requests.length, 1);
  assert.equal(state.requests[0].path, '/api/resumes/reference');
  assert.equal(state.requests[0].method, 'DELETE');
  assert.equal(state.requests[0].data.expected_revision, 4);
  assert.equal(state.context.records.has('reference'), false);
  assert.equal(state.context.records.has('copy'), true);
  assert.deepEqual(state.revoked, ['blob:reference']);
  assert.equal(state.node('delete-dialog').open, false);
  assert.equal(state.refreshes(), 1);
});

test('failed deletion keeps the record and confirmation open with a visible error', async () => {
  const state = setup({fail: true});
  await state.context.remove('reference');
  await state.actions.get('delete-confirm')();
  assert.equal(state.node('delete-error').textContent, '删除失败');
  assert.equal(state.node('delete-confirm').disabled, false);
  assert.equal(state.node('delete-dialog').open, true);
  assert.equal(state.context.records.has('reference'), true);
  assert.equal(state.refreshes(), 0);
});

test('saving started during confirmation blocks deletion until it finishes', async () => {
  const state = setup();
  await state.context.remove('reference');
  state.record.saving = true;
  await state.actions.get('delete-confirm')();
  assert.equal(state.requests.length, 0);
  assert.match(state.node('delete-error').textContent, /请等待保存/);
});
