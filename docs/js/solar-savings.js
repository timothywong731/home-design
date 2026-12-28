import { capacity, cheapestKit, household, lifetime, readProfile, simulate, solarbankPv } from './solar-cost.js';

const integer = v => Math.round(v).toLocaleString('en-GB');
const money = v => (v < -.5 ? '−' : '')+'£'+integer(Math.abs(v));
const counts = Array.from({length:12}, (_,i)=>i+1);
const packs = [0,1,2,3,4,5];

export function savings($, data, choose) {
  const pack = $('#pv-pack'), rates = $('#pv-rates'), settings = $('#pv-settings');
  const quote = settings.elements.quote, tariff = settings.elements.tariff;
  const quotes = new Map();
  const fields = [...rates.elements,...settings.elements].filter(el => el.name);
  const text = (id,v) => $('#pv-'+id).textContent = v;
  let profile, selected, soc, timer, version = 0, dirty = true;

  for (const k of packs) pack.add(new Option(k ? '+'+k+' BP5000' : 'Base only',k));
  pack.value = 1;
  const table = document.createElement('table');
  table.innerHTML = '<thead><tr><th>Extra</th>'+counts.map(n=>'<th>'+n+'</th>').join('')+'</tr></thead>';
  const body = table.createTBody();
  const cells = packs.map(k => {
    const row = body.insertRow();
    row.innerHTML = '<th scope="row">'+(k ? '+'+k : 'Base')+'</th>';
    return counts.map(n => {
      const b = document.createElement('button');
      b.textContent = '…';
      b.onclick = () => { pack.value = k; choose(n); pack.closest('dialog').scrollTop = 0; };
      row.insertCell().append(b);
      return b;
    });
  });
  $('#pv-matrix').append(table);

  function compare(p, home) {
    const run = ++version;
    let best = -Infinity, label = '';
    text('best','Comparing 72 combinations…');
    for (const row of cells) for (const b of row) b.disabled = true;
    function column(n) {
      if (run !== version) return;
      const pv = solarbankPv(data.layouts[n].dc,n,p.loss);
      for (const k of packs) {
        const r = scenario(p,home,n,k,pv,false);
        const b = cells[k][n-1];
        b.textContent = money(r.npv);
        b.title = n+' panels, '+k+' expansions · '+money(r.saving)+'/yr · '+money(r.total)+' upfront';
        b.setAttribute('aria-label',b.title+' · '+money(r.npv)+' net');
        b.style.background = (r.npv<0 ? 'rgba(205,107,66,' : 'rgba(42,178,149,')+
          (.1+.45*Math.min(1,Math.abs(r.npv)/6000))+')';
        b.disabled = false;
        if (r.npv>best) {
          best = r.npv;
          label = n+(n===1?' panel':' panels')+' with '+(k?'+'+k+' BP5000':'the base unit');
        }
      }
      if (n<counts.length) setTimeout(()=>column(n+1),0);
      else text('best',(best>0?'Highest net benefit':'No kit beats the baseline. Closest result')+' · '+label+' · '+money(best));
    }
    setTimeout(()=>column(1),0);
  }

  function scenario(p,home,n,k,pv,trace) {
    const kit = quotes.get(n+','+k) ?? cheapestKit(n,k,p);
    const mounts = Math.ceil(n/2)*p.mount;
    const total = kit+mounts+p.install+p.fit+p.extras;
    const r = simulate(pv,k,p,home,trace);
    return {...r, kit,mounts,total,...lifetime(r.solar,r.saving-r.solar,total,p)};
  }

  function update(n, rebuild=false) {
    const k = +pack.value, key = n+','+k;
    if (selected !== key) {
      selected = key;
      quote.value = quotes.get(key) ?? '';
    }
    dirty ||= rebuild;
    if ($('#pv-money').hidden) return;
    const p = { limit:+$('#pv-limit').value, loss:+$('#pv-loss').value };
    rates.elements.rate.disabled = tariff.value==='meter';
    settings.elements.night.disabled = tariff.value!=='night';
    for (const el of fields) {
      if (!el.disabled && el.type==='number' && (el.value==='' && el!==quote || !el.validity.valid)) {
        text('saving','—');
        text('split','Enter a valid '+el.parentElement.textContent.trim()+' value to update estimates.');
        $('#pv-money').classList.add('invalid');
        $('#pv-matrix').hidden = true;
        text('best','Comparison paused until all values are valid.');
        version++;
        dirty = true;
        soc = null;
        text('charge','');
        $('#pv-soc').removeAttribute('d');
        el.reportValidity();
        return;
      }
      p[el.name] = el===tariff ? el.value : +el.value;
    }
    $('#pv-money').classList.remove('invalid');
    $('#pv-matrix').hidden = false;
    const home = household(p,profile);
    const pv = solarbankPv(data.layouts[n].dc,n,p.loss);
    const r = scenario(p,home,n,k,pv,true);
    soc = r.soc;
    quote.placeholder = integer(cheapestKit(n,k,p));
    text('capacity',capacity(k).toFixed(2)+' kWh · '+n+' × 500 W RS50S · '+Math.min(p.limit||2.5,2.5)+' kW AC · '+p.loss+'% losses');
    text('saving',money(r.saving));
    text('split',money(r.avoided)+' import savings + '+money(r.income)+' export income');
    text('bill',money(home.bill)+' → '+money(home.bill-r.saving));
    $('#pv-flow i').style.width = Math.max(0,100*(1-r.imported/p.usage))+'%';
    text('grid-use',integer(r.imported)+' kWh imported · '+integer(r.discharge)+' kWh from storage');
    text('export',integer(r.exported)+' kWh exported · '+integer(r.lost)+' kWh curtailed after input limits');
    text('cost',money(r.total));
    text('parts',money(r.kit)+' kit + '+money(r.mounts)+' mounts + '+money(p.install)+' wiring + '+money(p.fit+p.extras)+' fitting & extras');
    text('payback',r.payback===null ? 'Over '+p.years+' years or never' : r.payback.toFixed(1)+' years');
    text('period',p.years+'-year net benefit');
    text('net',money(r.npv));
    const base = k ? scenario(p,home,n,0,pv,false) : r;
    text('delta',k ? 'Compared with base only · '+money(r.total-base.total)+' extra cost · '+money(r.saving-base.saving)+'/yr extra savings' :
      'Includes one 5.024 kWh battery in the Solarbank.');
    text('caution',(p.fit ? '' : 'Roof fitting excluded. ')+(p.extras ? '' : 'Add cables and site extras. ')+
      (n<4 ? 'Check small-array compatibility.' : n>8 ? 'Includes panel add-ons beyond eight.' : ''));
    text('source',(profile?'Local usage profile':'Example household')+' · '+tariff.selectedOptions[0].text+' · '+
      (p.sell?'Assumes paid export':'No export payment'));
    text('matrix-title',p.years+'-year net benefit');
    for (const i of packs) for (const j of counts) cells[i][j-1].setAttribute('aria-pressed',k===i && j===n);
    if (dirty) {
      dirty = false;
      compare(p,home);
    }
  }

  const refresh = () => choose(+$('#pv-count').value,true);
  for (const form of [settings,rates]) {
    form.onsubmit = e => e.preventDefault();
    form.oninput = e => {
      if (e.target.type==='file') return;
      if (e.target===quote) {
        if (quote.value==='') quotes.delete(selected);
        else if (quote.validity.valid) quotes.set(selected,+quote.value);
      }
      clearTimeout(timer);
      timer = setTimeout(refresh,180);
    };
  }
  pack.onchange = () => choose(+$('#pv-count').value);
  $('#pv-defaults').onclick = () => {
    settings.reset(); rates.reset(); quotes.clear(); profile = null;
    tariff.querySelector('[value=meter]').disabled = true;
    text('file-note','');
    refresh();
  };
  $('#pv-file').onchange = async e => {
    const file = e.target.files[0];
    if (!file) return;
    try {
      if (file.size>12000000) throw Error('Choose a profile under 12 MB.');
      const raw = await file.text();
      if (file!==e.target.files[0]) return;
      profile = readProfile(file.name.toLowerCase().endsWith('.csv') ? raw : JSON.parse(raw));
      rates.elements.usage.value = Math.round(profile.total);
      tariff.querySelector('[value=meter]').disabled = !profile.price;
      tariff.value = profile.price?'meter':'flat';
      text('file-note','Loaded a year of half-hourly use. '+(profile.price?'Using file import rates.':'Using the editable flat rate.'));
      refresh();
    } catch (err) {
      text('file-note',err instanceof SyntaxError ? 'Invalid JSON. Keep the current profile or select another file.' : err.message);
    }
  };

  return { update, hour(i) {
    if ($('#pv-money').hidden || !soc) return;
    text('charge','Battery at hour end · '+Math.round(soc[i]*100)+'%');
    const from = i-i%24;
    $('#pv-soc').setAttribute('d',Array.from(soc.subarray(from,from+24),(v,j)=>
      (j?'L':'M')+(10+j*20)+','+(78-74*v)).join(''));
  }};
}
