import test from 'node:test';
import assert from 'node:assert/strict';
import {mountMarkdownEditor} from '../web/markdown-editor.mjs';

class Element {
  children = [];
  dataset = {};
  attributes = new Map();
  listeners = new Map();
  selectionStart = 0;
  selectionEnd = 0;
  scrollTop = 0;
  constructor(tag) { this.tagName = tag; }
  append(...children) { this.children.push(...children); }
  setAttribute(name, value) { this.attributes.set(name, value); }
  getAttribute(name) { return this.attributes.get(name); }
  addEventListener(name, listener) { this.listeners.set(name, listener); }
  focus() {}
  setSelectionRange(start, end) { this.selectionStart = start; this.selectionEnd = end; }
  click() { this.listeners.get('click')(); }
}

function withDocument(action) {
  const previous = globalThis.document;
  globalThis.document = {createElement: (tag) => new Element(tag)};
  try { action(); }
  finally {
    if (previous === undefined) delete globalThis.document;
    else globalThis.document = previous;
  }
}

test('editors omit the label row and keep textareas and icon buttons accessible', () => withDocument(() => {
  const root = mountMarkdownEditor({id: 'skills', label: '专业技能正文', value: 'text', onChange() {}});
  const [toolbar, area] = root.children;
  assert.deepEqual(root.children.map((node) => node.tagName), ['div', 'textarea', 'p']);
  assert.equal(area.getAttribute('aria-label'), '专业技能正文');
  const controls = [...toolbar.children.slice(0, -1), ...toolbar.children.at(-1).children];
  assert.deepEqual(controls.map((button) => button.children[0].textContent), ['B', 'I', '↵', '•', '1.', '↶', '↷']);
  assert.deepEqual(controls.map((button) => button.getAttribute('aria-label')), ['加粗', '斜体', '换行', '黑点列表', '编号列表', '撤销', '重做']);
  for (const button of controls) {
    assert.equal(button.children.length, 1);
    assert.ok(button.title);
    assert.equal(button.getAttribute('aria-controls'), 'skills');
  }
  const regular = mountMarkdownEditor({id: 'details', label: '项目经历正文', value: '', onChange() {}});
  assert.deepEqual(regular.children.map((node) => node.tagName), ['div', 'textarea', 'p']);
  assert.equal(regular.children[1].getAttribute('aria-label'), '项目经历正文');
}));

test('icon-only controls still format selected text and support undo and redo', () => withDocument(() => {
  const changes = [];
  const root = mountMarkdownEditor({id: 'skills', label: '专业技能正文', value: 'text', onChange: (value) => changes.push(value)});
  const [toolbar, area] = root.children;
  const [undo, redo] = toolbar.children.at(-1).children;
  area.setSelectionRange(0, 4);
  toolbar.children[0].click();
  assert.equal(area.value, '**text**');
  undo.click();
  assert.equal(area.value, 'text');
  redo.click();
  assert.equal(area.value, '**text**');
  assert.deepEqual(changes, ['**text**', 'text', '**text**']);
}));
