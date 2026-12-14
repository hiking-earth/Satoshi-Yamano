import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync, mkdirSync, writeFileSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {resolvePinnedClientSource} from '../../../部署与发布/构建脚本/pinned-client-source.mjs';

test('builds use the editable in-repository source and reject a second checkout', () => {
 const root = mkdtempSync(path.join(tmpdir(), 'hiking-source-'));
 try {
  assert.throws(() => resolvePinnedClientSource(root, {path: '产品代码/客户端'}), /missing/);
  mkdirSync(path.join(root, '产品代码/客户端/app'), {recursive: true});
  mkdirSync(path.join(root, '产品代码/客户端/shared/design'), {recursive: true});
  writeFileSync(path.join(root, '产品代码/客户端/app/package.json'), '{}');
  writeFileSync(path.join(root, '产品代码/客户端/shared/design/palette.json'), '{}');
  assert.equal(resolvePinnedClientSource(root, {path: '产品代码/客户端'}), path.join(root, '产品代码/客户端'));
  writeFileSync(path.join(root, '产品代码/客户端/app/package.json'), '{"modified":true}');
  assert.equal(resolvePinnedClientSource(root, {path: '产品代码/客户端'}), path.join(root, '产品代码/客户端'));
  assert.throws(() => resolvePinnedClientSource(root, {path: '../another-copy'}), /in-repository/);
  assert.throws(() => resolvePinnedClientSource(root, {path: '产品代码/客户端'}, root), /External/);
 } finally { rmSync(root, {recursive: true, force: true}); }
});
