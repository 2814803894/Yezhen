const test = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');

const sim = vm.createContext({readSave: (_, value) => value});
vm.runInContext(fs.readFileSync(path.join(__dirname, '../static/farm.js'), 'utf8') +
  '\nthis.scenarios = presets;', sim);

function days(f, n) {
  for(let i=0;i<n;i++) sim.advance(f);
}

test('ordinary care never adds challenge spots', () => {
  for(const env of Object.values(sim.scenarios)){
    const f=sim.seed();
    f.env=env;
    days(f, 30);
    assert.equal(f.spots,0);
    assert.ok(f.hp>=0 && f.hp<=100);
    assert.ok(f.history.length<=31);
  }
});
test('ideal care heals a challenge without pressing rescue', () => {
  const f=sim.seed('番茄',31);
  assert.ok(f.spots>0 && f.hp<100);
  days(f,7);
  assert.equal(f.hp,100);
  assert.equal(f.spots,0);
  days(f,30);
  assert.equal(f.hp,100);
});
test('manual care works after drought and does not grant immunity', () => {
  const f=sim.seed('苹果',0);
  f.env=sim.scenarios.高温干旱;
  days(f,3);
  const {hp,spots}=f;
  f.env=[23,58,9,4,60];
  days(f,1);
  assert.ok(f.hp>hp && f.spots<spots);
  days(f,14);
  assert.equal(f.hp,100);
  f.env=sim.scenarios.长期缺光;
  days(f,2);
  assert.ok(f.hp<100 && f.spots>0);
});
test('ideal preset restores old saves even with saturated soil', () => {
  const f=sim.seed('葡萄',11);
  Object.assign(f,{day:7,water:100,hp:10,spots:80,rescue:null});
  f.env=sim.scenarios.理想环境;
  days(f,1);
  assert.ok(f.hp>10 && f.spots<80);
});
test('a wilted plant stays stopped', () => {
  const lost=sim.seed('苹果',0);
  lost.env=sim.scenarios.高温干旱;
  days(lost,30);
  assert.equal(lost.hp,0);
  const day=lost.day;
  lost.env=sim.scenarios.理想环境;
  days(lost,7);
  assert.equal(lost.day,day);
});
