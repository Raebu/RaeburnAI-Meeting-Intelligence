import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

const read = (path) => readFileSync(new URL(path, import.meta.url), 'utf8');
const css = read('../app/globals.css');
const page = read('../app/page.tsx');
const escape = (name) => name.replace(/[^a-zA-Z0-9_-]/g, (c) => `\\${c}`);

test('every class used by the dashboard has a style rule', () => {
  const names = [...page.matchAll(/className="([^"]*)"/g)].flatMap((m) => m[1].split(/\s+/)).filter(Boolean);
  assert.ok(names.length > 20);
  const missing = [...new Set(names)].filter((name) => !css.includes(`.${escape(name)}`));
  assert.deepEqual(missing, []);
});
