// Adapted from smart-home/public/battery-model.js. Prices in GBP, tariffs in p/kWh.
// UK configurator on 28 Dec 2026, indexed by included BP5000s and RS50S pairs.
const bundles = [[1599,2049,2299,2599,2899], [2898,3198,3398,3598,3798]];
export const capacity = extra => (extra+1)*5.024;

export function cheapestKit(n, extra, prices) {
  let best = Infinity;
  for (let k=0; k<=Math.min(1,extra); k++) {
    for (let pairs=0; pairs<=Math.min(4,Math.ceil(n/2)); pairs++) {
      const left = Math.max(0,n-2*pairs);
      const panels = Math.min(left*prices.single, Math.floor(left/2)*prices.pair + left%2*prices.single,
        Math.ceil(left/2)*prices.pair);
      best = Math.min(best, bundles[k][pairs] + (extra-k)*prices.module + panels);
    }
  }
  return best;
}

export function lifetime(solar, battery, cost, p) {
  let balance = -cost, npv = -cost, payback = cost ? null : 0;
  for (let y=1; y<=p.years; y++) {
    const saving = (solar*(1-p.pvFade/100)**(y-1) + battery*(1-p.fade/100)**(y-1)) *
      (1+p.growth/100)**(y-1);
    if (payback === null && balance+saving >= 0 && saving > 0) payback = y-1-balance/saving;
    balance += saving;
    npv += saving/(1+p.discount/100)**y;
  }
  return { npv, payback };
}

const YEAR = 365*48;

// The smart-home CSV quotes every field and writes UTC ISO dates for half-hourly exports.
export function readProfile(file) {
  let {from, load, tariffs} = file;
  if (typeof file === 'string') {
    const [header,...rows] = file.trim().split(/\r?\n/);
    if (!header.startsWith('"Period (Europe/London)","Electricity kWh",'))
      throw Error('Choose the half-hourly CSV exported by smart-home.');
    load = rows.map((row,i) => {
      const [,time,kwh] = /^"([^"]+)","([^"]+)",/.exec(row) || [];
      if (!i) from = Date.parse(time);
      if (!kwh?.trim() || Date.parse(time)!==from+i*1800000)
        throw Error('Missing reading or time gap. Export a complete year of half-hourly data.');
      return Number(kwh);
    });
  }
  if (!Number.isSafeInteger(from) || from % 1800000 || !Array.isArray(load) ||
      ![YEAR,YEAR+48].includes(load.length) || !load.every(v => Number.isFinite(v) && v>=0 && v<=100))
    throw Error('Choose a complete year of smart-home half-hour readings.');
  const rates = tariffs?.current?.values;
  const priced = Array.isArray(rates) && rates.length === load.length && rates.every(v => Number.isFinite(v) && Math.abs(v)<=1000);
  const usage = new Float64Array(YEAR), price = priced ? new Float64Array(YEAR) : null;
  const seen = new Uint8Array(YEAR);
  for (let i=0; i<load.length; i++) {
    const d = new Date(from+i*1800000);
    if (!Number.isFinite(+d)) throw Error('Invalid start date.');
    if (d.getUTCMonth() === 1 && d.getUTCDate() === 29) continue;
    const t = (Date.UTC(2023,d.getUTCMonth(),d.getUTCDate())-Date.UTC(2023,0,1))/1800000 + d.getUTCHours()*2 + d.getUTCMinutes()/30;
    if (seen[t]) throw Error('Choose a single year without duplicate dates.');
    usage[t] = load[i];
    if (price) price[t] = rates[i];
    seen[t] = 1;
  }
  // A rolling year spanning 29 February is missing one day on a 365-day calendar.
  for (let t=0; t<YEAR; t++) if (!seen[t]) {
    usage[t] = usage[(t+48)%YEAR];
    if (price) price[t] = price[(t+48)%YEAR];
  }
  const total = usage.reduce((a,b)=>a+b,0);
  if (total<1 || total>100000) throw Error('Annual consumption must be between 1 and 100,000 kWh.');
  return { usage, price, total };
}

export function household(p, profile) {
  const load = new Float64Array(YEAR), rates = new Float64Array(YEAR);
  // Illustrative winter-weighted demand, with separate morning and evening peaks.
  let total = 0;
  for (let t=0; t<YEAR; t++) {
    const hour = t%48/2;
    const weight = .32 + .4*Math.exp(-((hour-7.5)**2)/3) + .84*Math.exp(-((hour-18.5)**2)/8);
    load[t] = profile ? profile.usage[t] : weight*(1+.18*Math.cos(2*Math.PI*(t/YEAR-.04)));
    total += load[t];
    rates[t] = p.tariff === 'meter' ? profile.price[t] : p.tariff === 'night' && hour<5 ? p.night : p.rate;
  }
  let bill = 0;
  for (let t=0; t<YEAR; t++) {
    load[t] *= p.usage/total;
    bill += load[t]*rates[t]/100;
  }
  return {load, rates, bill};
}

// Distribute similarly illuminated modules evenly over four 1.25 kW MPPTs before conversion.
export function solarbankPv(dc, n, loss) {
  const a = Math.floor(n/4), b = n%4;
  const pv = new Float64Array(dc.length);
  for (let i=0; i<dc.length; i++) {
    const unit = dc[i]/n;
    pv[i] = ((4-b)*Math.min(1250,a*unit) + b*Math.min(1250,(a+1)*unit)) * (1-loss/100)/2000;
  }
  return pv;
}

// One chronological replay per weather year. Direct use, then storage, then export.
// Energy in kWh per half hour. The battery can absorb DC surplus above the shared AC limit.
export function simulate(pv, extra, p, {load, rates, bill}, trace=false) {
  const years = pv.length/8760;
  const inv = Math.min(p.limit || 2.5, 2.5)/2;
  const eff = Math.sqrt(p.efficiency/100), size = capacity(extra), usable = size*(1-p.reserve/100);
  const standby = p.standby/2000, exportCap = p.exportLimit/2, sell = p.sell/100;
  const soc = trace ? new Float64Array(8760) : null;
  let imported=0, exported=0, lost=0, debit=0, solarBill=0, discharge=0, stored=0;
  for (let i=0; i<pv.length*2; i++) {
    const t = i%YEAR;
    if (!t) stored = 0;
    const sun = pv[i>>1], demand = load[t], price = rates[t]/100;
    const direct = Math.min(inv,sun,demand+standby);
    const night = p.tariff === 'night' && t%48<10 && p.night < p.rate*p.efficiency/100;
    const draw = night ? 0 : Math.min(demand+standby-direct,inv-direct,stored*eff);
    stored -= draw/eff;
    discharge += draw;
    const room = Math.max(0,Math.min(1.25,(usable-stored)/eff));
    const charge = Math.min(sun-direct,room);
    const gridCharge = night && direct===0 ? Math.min(inv,room-charge) : 0;
    stored += (charge+gridCharge)*eff;
    const buy = demand+standby-direct-draw+gridCharge;
    const surplus = sun-direct-charge;
    const out = Math.min(surplus,inv-direct-draw,exportCap);
    imported += buy;
    exported += out;
    lost += surplus-out;
    debit += buy*price;
    const bare = Math.min(inv,sun);
    solarBill += Math.max(0,demand-bare)*price - Math.min(exportCap,Math.max(0,bare-demand))*sell;
    if (trace && t%2) soc[t>>1] += (stored/size + p.reserve/100)/years;
  }
  const avoided = bill-debit/years, income = exported*sell/years;
  return { avoided, income, saving:avoided+income, solar:bill-solarBill/years,
    imported:imported/years, exported:exported/years, lost:lost/years, discharge:discharge/years, soc };
}
