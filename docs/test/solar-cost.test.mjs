import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { capacity, cheapestKit, household, lifetime, readProfile, simulate, solarbankPv } from '../js/solar-cost.js';

const data = JSON.parse(readFileSync(new URL('../assets/solar.json', import.meta.url)));
const p = { module:1299, single:249, pair:498, usage:4100, rate:26, night:8, tariff:'flat',
  reserve:5, efficiency:90, standby:15, limit:0, exportLimit:2.5, sell:0,
  years:10, pvFade:.5, fade:2, growth:2, discount:3 };
const near = (a,b) => assert.ok(Math.abs(a-b)<1e-6, a+' vs '+b);
const home = household(p);
near(home.bill,1066);
near(capacity(5),30.144);
assert.equal(cheapestKit(8,1,p),3798);
assert.equal(cheapestKit(10,3,p),3798+498+2*1299);
near(solarbankPv([6000],12,0)[0],2.5);
near(solarbankPv([4500],9,0)[0],2.125);
const sim = (change,k=1) => {
  const settings = {...p,...change};
  return simulate(solarbankPv(data.layouts[8].dc,8,14),k,settings,household(settings),true);
};
const r = sim({});
near(r.saving,707.479276396);
near(r.avoided,home.bill-r.imported*.26);
assert.ok(r.soc.every(v=>v>=.05-1e-9 && v<=1+1e-9));
near(sim({sell:10}).saving,r.saving+r.exported*.1);
const zero = sim({exportLimit:0, sell:10});
near(zero.lost,r.lost+r.exported);
near(zero.income,0);
assert.ok(sim({limit:.8}).lost>r.lost);
assert.ok(sim({tariff:'night'}).imported>r.imported);
const base = sim({},0);
assert.ok(base.saving<r.saving);
const life = lifetime(r.solar,r.saving-r.solar,5013,p);
assert.equal(Math.round(life.npv),1213);
near(life.payback,6.9349848184);
assert.equal(lifetime(100,0,20000,p).payback,null);
const from = Date.UTC(2024,0,1);
const load = Array(17520).fill(.25);
const profile = readProfile({from,load,tariffs:{current:{values:load.map(()=>20)}}});
near(profile.total,4380);
near(household({...p,tariff:'meter'},profile).bill,820);
const csv = ['"Period (Europe/London)","Electricity kWh","Electricity GBP incl VAT"',
  ...load.map((v,i)=>'"'+new Date(from+i*1800000).toISOString()+'","'+v+'",""')].join('\n');
near(readProfile(csv).total,4380);
assert.throws(()=>readProfile(csv.replace('"0.25"','""')));
assert.throws(()=>readProfile({from,load:[null]}));
for (let n=1;n<=12;n++) {
  const {centres,dc} = data.layouts[n];
  assert.equal(centres.length,n);
  assert.equal(dc.length,87600);
  const pv = solarbankPv(dc,n,14);
  for (let k=0;k<=5;k++) {
    const a = simulate(pv,k,p,home);
    assert.ok(a.imported>=0 && a.exported>=0 && a.lost>=0 && a.saving<=home.bill);
  }
}
console.log('Solar costs, 72 systems, imports and payback OK');
