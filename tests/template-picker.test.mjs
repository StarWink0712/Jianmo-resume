import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {mountTemplatePicker} from '../web/style-editor.mjs';

const config = JSON.parse(readFileSync(new URL('../web/style-config.json', import.meta.url), 'utf8'));

class Element {
  children = [];
  dataset = {};
  attributes = new Map();
  listeners = new Map();
  constructor(tag) { this.tagName = tag; }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  setAttribute(name, value) { this.attributes.set(name, value); }
  getAttribute(name) { return this.attributes.get(name); }
  addEventListener(name, listener) { this.listeners.set(name, listener); }
  click() { this.listeners.get('click')(); }
}

test('template picker reflects the saved choice and only emits layout identity', () => {
  const previous = globalThis.document;
  globalThis.document = {createElement: (tag) => new Element(tag)};
  try {
    const host = new Element('div'), changes = [];
    const initial = Object.freeze({id: 'business-single-column', version: '0.1.0'});
    mountTemplatePicker(host, initial, config.templates, (template) => changes.push(template));
    const group = host.children[0], buttons = group.children[1].children;
    assert.equal(group.tagName, 'fieldset');
    assert.equal(group.children[0].textContent, '版式模板');
    assert.equal(buttons.length, 4);
    assert.deepEqual(buttons.map((button) => button.getAttribute('aria-pressed')), ['false', 'true', 'false', 'false']);
    buttons[1].click();
    assert.equal(changes.length, 0);
    for (const index of [0, 2, 3]) {
      buttons[index].click();
      assert.deepEqual(changes.at(-1), {id: config.templates[index].id, version: '0.1.0'});
      assert.equal(buttons.filter((button) => button.getAttribute('aria-pressed') === 'true').length, 1);
      assert.equal(buttons[index].getAttribute('aria-pressed'), 'true');
    }
    assert.equal(initial.id, 'business-single-column');
    assert.equal(buttons[3].children[0].children.at(-1).textContent, '1');
  } finally {
    if (previous === undefined) delete globalThis.document;
    else globalThis.document = previous;
  }
});
