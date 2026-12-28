import * as T from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { estimate, days, start } from './solar-energy.js';
import { savings } from './solar-savings.js';

const months = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
const integer = (v) => Math.round(v).toLocaleString('en-GB');

function roofView(box, model, data, preview, env) {
  const canvas = box.querySelector('canvas');
  const renderer = new T.WebGLRenderer({ canvas, antialias: true });
  renderer.setPixelRatio(Math.min(2, devicePixelRatio));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  const scene = new T.Scene(), camera = new T.OrthographicCamera(-1, 1, 1, -1, .1, 90);
  scene.background = new T.Color(0x9fafb7);
  const controls = new OrbitControls(camera, canvas);
  const target = new T.Vector3(1.12, data.height, -11.53);
  controls.target.copy(target);
  camera.position.copy(target).add(new T.Vector3(12, 19, 4));
  controls.enablePan = false;
  controls.maxPolarAngle = Math.PI*.44;
  controls.minZoom = .7;
  controls.maxZoom = 4;
  controls.update();
  controls.saveState();
  const sky = new T.HemisphereLight(0xe4f3ff, 0xbeb3a4);
  const sun = new T.DirectionalLight(0xffeed3);
  sun.target.position.copy(target);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9, near: .1, far: 70 });
  sun.shadow.camera.updateProjectionMatrix();
  sun.shadow.normalBias = .006;
  sun.shadow.bias = -.00008;
  model.traverse(o => { if (o.isMesh) o.castShadow = o.receiveShadow = true; });
  const template = model.getObjectByName('roofpv');
  template.removeFromParent();
  const panels = new T.Group();
  const sample = template.clone();
  sample.traverse(o => {
    if (!o.isMesh) return;
    o.material = o.material.clone();
    o.material.envMap = env;
    // The cell and grid faces are fractions of a millimetre apart at house scale.
    const offset = { study_11385e: -2, study_557a9a: -4 }[o.material.name];
    if (offset) Object.assign(o.material, { polygonOffset: true, polygonOffsetUnits: offset });
  });
  scene.add(sky, sun, sun.target, model, panels);
  const compass = box.querySelector('#pv-compass'), disc = box.querySelector('#pv-disc');
  function draw() {
    if (!canvas.clientWidth) return;
    const a = Math.atan2(camera.position.z-target.z, camera.position.x-target.x) + data.angle;
    compass.style.transform = 'rotate('+(-a)+'rad)';
    for (const t of compass.querySelectorAll('text')) t.style.transform = 'rotate('+a+'rad)';
    renderer.render(scene, camera);
  }
  controls.addEventListener('change', draw);
  box.querySelector('#pv-reset').onclick = () => controls.reset();
  new ResizeObserver(() => {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    const half = Math.max(7.45, 3.85*w/h);
    Object.assign(camera, { left: -half, right: half, top: half*h/w, bottom: -half*h/w });
    camera.updateProjectionMatrix();
    draw();
  }).observe(box);
  const c = Math.cos(data.angle), s = Math.sin(data.angle);
  const project = ([x,y]) => [34*(c*y-s*x), 34*(c*x+s*y)];
  return (count, i) => {
    if (panels.children.length !== count) {
      panels.clear();
      preview.clear();
      for (const [x,y,z] of data.layouts[count].centres) {
        const panel = template.clone();
        panel.position.set(x,z,-y);
        panel.rotation.y = Math.PI/2 + data.angle;
        panels.add(panel);
        const copy = sample.clone();
        copy.position.copy(panel.position);
        copy.quaternion.copy(panel.quaternion);
        preview.add(copy);
      }
    }
    const [x,y,z] = data.rays[i];
    const start = i-i%24;
    const path = data.rays.slice(start,start+24).filter(r => r[2]>0).map(project);
    compass.querySelector('polyline').setAttribute('points', path.join(' '));
    const [u,v] = project(data.rays[i]);
    disc.setAttribute('cx', u);
    disc.setAttribute('cy', v);
    disc.style.display = z>0 ? '' : 'none';
    const cloud = data.cloud[i]/100, daylight = T.MathUtils.smoothstep(z, -.1, .22);
    sun.position.set(x,z,-y).multiplyScalar(28).add(target);
    sun.color.set(0xffa357).lerp(new T.Color(0xfff4df), Math.min(1, Math.max(0,z)*2));
    sun.intensity = z > 0 ? daylight*(3.6-1.8*cloud) : 0;
    sky.intensity = .28+daylight*(.9+.72*cloud);
    scene.background.set(0x7cb4d9).lerp(new T.Color(0xb0b9bd), cloud).multiplyScalar(.055+.945*daylight);
    draw();
  };
}

export async function initSolar(dialog, loader, preview, env) {
  const $ = sel => dialog.querySelector(sel);
  const [data, glb] = await Promise.all([fetch('assets/solar.json?v=kit').then(r => r.json()), loader.loadAsync('assets/solar.glb')]);
  const view = roofView($('#pv-view'), glb.scene, data, preview, env);
  const month = $('#pv-month'), day = $('#pv-day'), hour = $('#pv-hour');
  const limit = $('#pv-limit'), loss = $('#pv-loss');
  const counts = [12, 10, 8, 6], results = {};
  const picker = $('#pv-count');
  for (const n of Object.keys(data.layouts)) picker.add(new Option(n,n));
  const costs = savings($,data,select);
  let count = 8;
  const choices = counts.map(n => {
    const b = document.createElement('button');
    b.innerHTML = `<b>${n} panels</b><span></span>`;
    b.onclick = () => select(n);
    $('#pv-layouts').append(b);
    return b;
  });
  const bars = months.map((label, m) => {
    month.add(new Option(label, m));
    const b = document.createElement('button');
    b.innerHTML = `<i></i>${label}`;
    b.onclick = () => { month.value = m; calendar(); };
    $('#pv-bars').append(b);
    return b;
  });
  for (const opt of limit.options) if (+opt.value) {
    opt.value = opt.textContent;
    opt.textContent += ' kW';
  }
  month.value = 2;
  function instant() {
    const i = start[+month.value] + (+day.value-1)*24 + +hour.value;
    const altitude = Math.asin(data.rays[i][2])*180/Math.PI;
    const time = String(hour.value).padStart(2, '0')+':30 GMT';
    $('#pv-time').textContent = time + ' · Hourly mean';
    hour.setAttribute('aria-valuetext', time);
    $('#pv-power').textContent = results[count].hourly[i].toFixed(2)+' kW';
    const x = 10 + 20*hour.value;
    $('#pv-mark').setAttribute('d', `M${x},0V80`);
    $('#pv-sun').textContent = altitude <= 0 ? 'After dark' :
      `Sun ${Math.round(altitude)}° high · ${data.layouts[count].shade[i]}% direct shade`;
    const weather = [data.temp[i]+' °C air', data.wind[i]+' m/s wind', data.cloud[i]+'% cloud'];
    $('#pv-weather').querySelectorAll('span').forEach((el,j) => el.textContent = weather[j]);
    view(count, i);
    costs.hour(i);
  }
  function profile() {
    const from = start[+month.value] + (+day.value-1)*24;
    const row = results[count].hourly.slice(from, from+24);
    $('#pv-daily').textContent = row.reduce((a,b) => a+b).toFixed(1)+' kWh that day';
    const clear = results[count].clear.slice(from, from+24);
    $('#pv-reference').textContent = 'Without shade or clipping · '+clear.reduce((a,b) => a+b).toFixed(1)+' kWh';
    const peak = Math.max(.1, ...clear, ...row);
    const curve = values => Array.from(values, (v,i) => (i ? 'L' : 'M')+(10+20*i)+','+(78-74*v/peak)).join('');
    const path = curve(row);
    $('#pv-clear').setAttribute('d', curve(clear));
    $('#pv-path').setAttribute('d', path);
    $('#pv-area').setAttribute('d', path+'V80H10Z');
    instant();
  }
  function calendar() {
    const m = +month.value;
    const d = Math.min(+day.value || 21, days[m]);
    day.replaceChildren(...Array.from({ length: days[m] }, (_,i) => new Option(i+1, i+1)));
    day.value = d;
    bars.forEach((b,i) => b.setAttribute('aria-pressed', i === m));
    $('#pv-monthly').textContent = months[m]+' · '+integer(results[count].monthly[m])+' kWh';
    profile();
  }
  function select(n=count, rebuild=false) {
    count = n;
    picker.value = n;
    results[n] ??= estimate(data,n,+loss.value,+limit.value);
    costs.update(n,rebuild);
    choices.forEach((b,i) => b.setAttribute('aria-pressed', counts[i] === count));
    const { annual, monthly, mean, shade, clip } = results[count];
    $('#pv-size').textContent = count/2+' kWp';
    $('#pv-year').textContent = integer(mean);
    $('#pv-range').textContent = `2015–2024 range   ${integer(Math.min(...annual))}–${integer(Math.max(...annual))} kWh`;
    $('#pv-shade').textContent = (shade*100).toFixed(1)+'%';
    $('#pv-clip').textContent = integer(clip)+' kWh / year';
    const edge = [0,57,57,53,40,40,40,26,26,21,21,13,13][count];
    $('#pv-margin').textContent = `${count*28} kg of panels · Approx. ${edge} cm to nearest edge. Installation subject to site checks.`;
    bars.forEach((b,m) => {
      b.title = months[m]+' · '+integer(monthly[m])+' kWh';
      b.setAttribute('aria-label', b.title);
      b.firstChild.style.height = 76*monthly[m]/Math.max(...monthly)+'%';
    });
    calendar();
  }
  function calculate() {
    for (const n in results) delete results[n];
    $('output').textContent = loss.value+'%';
    counts.forEach((n, i) => {
      results[n] = estimate(data, n, +loss.value, +limit.value);
      choices[i].lastChild.textContent = integer(results[n].mean)+' kWh/yr';
    });
    select(count,true);
  }
  picker.onchange = () => select(+picker.value);
  function mode(showCosts) {
    $('#pv-generation').setAttribute('aria-pressed',!showCosts);
    $('#pv-savings').setAttribute('aria-pressed',showCosts);
    $('#pv-money').hidden = $('#pv-comparison').hidden = !showCosts;
    $('.pv-results').hidden = showCosts;
    dialog.classList.toggle('costs',showCosts);
    select();
  }
  $('#pv-generation').onclick = () => mode(false);
  $('#pv-savings').onclick = () => mode(true);
  $('#pv-method').textContent = `The roof is ${data.height} m above floor level. Rays from 192 points on each module test the other rows, aerial, parapet, roof, chimney and neighbouring buildings. Direct light and diffuse sky are treated separately, with 20% ground reflectance. Air temperature and wind at module height affect cell temperature. Power changes by an assumed −0.30% per °C above 25 °C.`;
  loss.oninput = limit.onchange = calculate;
  month.onchange = calendar;
  day.onchange = profile;
  hour.oninput = instant;
  const play = $('#pv-play');
  let timer;
  function pause() {
    clearInterval(timer);
    timer = null;
    play.textContent = 'Play day';
  }
  play.onclick = () => {
    if (timer) return pause();
    play.textContent = 'Pause';
    hour.value = 3;
    instant();
    timer = setInterval(() => {
      hour.value = +hour.value+1;
      instant();
      if (+hour.value >= 21) pause();
    }, 650);
  };
  hour.addEventListener('input', pause);
  dialog.addEventListener('close', pause);
  $('#pv-status').hidden = true;
  $('#pv-body').hidden = false;
  calculate();
  if (new URLSearchParams(location.search).get('solar') === 'cost') mode(true);
}
