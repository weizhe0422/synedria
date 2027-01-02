// Validate the bilingual public fixtures without running the browser UI or a provider.
const fs=require('node:fs');
const vm=require('node:vm');
const assert=require('node:assert/strict');
const src=fs.readFileSync('web/benchmark.js','utf8').split('const $=')[0];
const rows=vm.runInNewContext(src+'\ncases',Object.create(null),{timeout:2000});
assert.equal(rows.length,20);
assert.equal(new Set(rows.map(r=>r.id)).size,20);
for(const r of rows){
 assert.match(r.id,/^[A-Z0-9-]+$/);
 for(const x of [r.q,r.name,r.rub])assert.equal(x.length,2);
 for(let i=0;i<2;i++){
  assert.ok(r.q[i].length>10 && r.name[i].length);
  assert.equal(r.rub[i].length,5);
  assert.equal(new Set(r.rub[i]).size,5);
  assert.ok(r.rub[i].every(label=>label.length>0));
 }
}
console.log('20 bilingual benchmark fixtures · 5 criteria each · no model ranking');
