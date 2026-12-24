import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createHash} from 'node:crypto';
import vm from 'node:vm';
const load=name=>fs.readFileSync(new URL('../'+name,import.meta.url),'utf8');
test('Static data, offline source receipt and browser syntax agree',()=>{
  const src=load('web/data.js');
  const body=src.slice(src.indexOf('=')+1).trim().replace(/;$/,'');
  const data=JSON.parse(body);
  assert.ok(Object.keys(data).length>0);
  const status=JSON.parse(load('web/status.json'));
  assert.equal(createHash('sha256').update(body).digest('hex'),status.sha256);
  assert.ok(Date.parse(status.checked_at)>=Date.parse(status.started_at));
  assert.ok(load('web/index.html').includes('data.js'));
  new vm.Script(src);
  new vm.Script(load('web/app.js'));
});
