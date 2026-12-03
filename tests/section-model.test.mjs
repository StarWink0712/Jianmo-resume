import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import {createEntry, entryFields, hasTimeline, sectionLabels} from '../web/section-model.mjs';
import {contentOnly} from '../web/style-model.mjs';

const config = JSON.parse(readFileSync(new URL('../web/style-config.json', import.meta.url)));
test('all picker types have entry factories and fields', () => {
  for (const type of Object.keys(sectionLabels)) {
    assert.ok(Array.isArray(entryFields(type)));
    assert.equal(createEntry(type, 'entry-test').id, 'entry-test');
  }
  for (const type of ['unknown', 'toString']) assert.throws(() => createEntry(type, 'entry-test'));
});
test('academic, competition and new custom entries have title, role and complete timeline', () => {
  for (const type of ['academic', 'competition', 'custom']) {
    assert.deepEqual(createEntry(type, 'entry-test'), {id:'entry-test', visible:true, body:'', heading:'', role:'', url:null, start_date:null, end_date:null, ongoing:false});
    assert.ok(hasTimeline(type));
    assert.deepEqual(entryFields(type).map(([key]) => key), ['heading','role','url']);
  }
});
test('entry defaults are independent and plain awards/skills stay body only', () => {
  const first = createEntry('academic', 'entry-one'), second = createEntry('academic', 'entry-two');
  first.role = '作者'; assert.equal(second.role, '');
  for (const type of ['skills', 'awards']) {
    assert.equal(hasTimeline(type), false);
    assert.equal('start_date' in createEntry(type, 'entry-test'), false);
  }
});
test('new custom modules retain structured fields even if renamed to an award title', () => {
  assert.equal(contentOnly({type:'custom', title:'获奖经历', entries:[createEntry('custom', 'entry-test')]}, config), false);
  assert.equal(contentOnly({type:'custom', title:'获奖经历', entries:[{id:'entry-old', heading:'旧标题', body:'旧内容', visible:true}]}, config), true);
  for (const type of ['academic', 'competition']) assert.equal(contentOnly({type, title:'获奖经历'}, config), false);
});

test('timeline places ongoing beside the end-month field and preserves date clearing', () => {
  const source = readFileSync(new URL('../web/app.js', import.meta.url), 'utf8');
  const start = source.indexOf('      if (timeline) {');
  const end = source.indexOf('\n      if (!simple', start);
  assert.ok(start >= 0 && end > start);
  const script = new vm.Script(source.slice(start, end));
  for (const ongoing of [false, true]) {
    const entry = {ongoing, end_date: ongoing ? null : '2026-06'}, grid = [];
    let renders = 0;
    script.runInNewContext({timeline: true, entry, r: {}, grid: {append: (...nodes) => grid.push(...nodes)},
      field: (label, _entry, key) => ({label, key, input: {}, querySelector() { return this.input; }}),
      el: (tagName, _text, className) => ({tagName, className, children: [], append(...nodes) { this.children.push(...nodes); }}),
      check: (label, _entry, key, _r, after) => ({label, key, after}),
      renderForm: () => renders++});
    assert.equal(grid[0].key, 'start_date');
    assert.equal(grid[1].className, 'end-month-field');
    const [date, toggle] = grid[1].children;
    assert.equal(date.key, 'end_date');
    assert.equal(date.input.disabled, ongoing);
    assert.equal(toggle.key, 'ongoing');
    entry.ongoing = true; toggle.after();
    assert.equal(entry.end_date, null);
    assert.equal(renders, 1);
  }
});
