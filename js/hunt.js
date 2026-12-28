// One live quarry at a time. Use the walkthrough's floor cells, stair ramps and moving door leaves.
import * as T from 'three';
import * as G from './geom.js';
import { fieldMouse, forepaws } from './cats.js';

const $ = (id) => document.getElementById(id);
const duration = 90, reach = 1.12;
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));

export function initHunt({ scene, camera, env, walk, S, castRay, canvas, touch, parts }) {
  const { mouse, scurry } = fieldMouse(env, parts);
  const { pair, fur, hairs } = forepaws(env, parts);
  scene.add(mouse, camera);
  camera.add(pair);
  mouse.visible = pair.visible = false;
  let saved, name, deadline, count, nextSpawn, nextTurn, heading, mouseLayer, pounceAt, caughtAt, audio;
  const hud = $('hunt'), result = $('hunt-result');
  const aim = new T.Vector3();
  const visible = () => {
    aim.copy(mouse.position); aim.y += .045; aim.sub(camera.position);
    const dist = aim.length();
    return !castRay(camera.position, aim.normalize(), dist, true);
  };
  function sound(start, end, length) {
    if (!audio) return;
    const o = audio.createOscillator(), g = audio.createGain(), t = audio.currentTime;
    o.type = 'sine';
    o.frequency.setValueAtTime(start, t);
    o.frequency.exponentialRampToValueAtTime(end, t + length);
    g.gain.setValueAtTime(.045, t);
    g.gain.exponentialRampToValueAtTime(.0001, t + length);
    o.connect(g).connect(audio.destination); o.start(); o.stop(t + length);
  }

  // Find an unobstructed stretch of floor, preferring the direction of travel.
  function lane(x, y, yaw, range, underChair = false) {
    const [dx, dy] = G.yawDir(yaw);
    let d = 0;
    while (d + .08 < range) {
      const a = x + dx * (d + .08), b = y + dy * (d + .08);
      if (!G.isFree(walk, S.layer, a, b)) break;
      if (G.isSoft(walk, S.layer, a, b)) {
        if (!underChair) break;
      } else underChair = false;
      d += .08;
    }
    return d;
  }
  function spawn(now, first) {
    // A pounce can finish beneath a chair. Search past its footprint to the first clear floor.
    const underChair = G.isSoft(walk, S.layer, S.x, S.y);
    for (let i = 0; i < 24; i++) {
      const yaw = S.yaw + (Math.random() - .5) * (first ? .22 : i < 8 ? 1.5 : 6.28);
      const d = lane(S.x, S.y, yaw, first ? 1.4 + Math.random() * .65 : 1.6 + Math.random() * 2.8, underChair);
      if (d < (i < 12 ? 1.1 : .56)) continue;
      const [dx, dy] = G.yawDir(yaw), x = S.x + dx * d, y = S.y + dy * d;
      if (G.isSoft(walk, S.layer, x, y)) continue;
      mouse.position.set(x, G.zAt(walk, S.layer, x, y), -y);
      if (!visible()) continue;
      mouse.visible = true; mouseLayer = S.layer; heading = yaw; mouse.rotation.y = yaw + Math.PI;
      nextTurn = now + (first ? 1.9 : .55);
      nextSpawn = now + 13;
      sound(1450, 2350, .13);
      return;
    }
    nextSpawn = now + .4;
  }
  function start(cat) {
    name = cat;
    saved ??= { x: S.x, y: S.y, z: S.z, layer: S.layer, yaw: S.yaw, pitch: S.pitch, eye: S.eye, fovT: S.fovT };
    S.keys.clear();
    Object.assign(S, { x: -.06, y: 15.99, layer:'G', z: 0, yaw: Math.PI, pitch: -.14, eye: .235, fovT: 78, anim: null, glide: null });
    camera.position.set(S.x, S.eye, -S.y);
    document.body.classList.add('hunting');
    $('hunter').textContent = name;
    $('caught').textContent = '0';
    hud.hidden = false; result.hidden = true;
    const now = performance.now() / 1000;
    count = 0; deadline = now + duration; pounceAt = caughtAt = -10;
    pair.visible = true;
    fur.color.set(name === 'Mitchell' ? 0x816d59 : 0xfffaf2);
    hairs.color.copy(fur.color);
    if (window.AudioContext) {
      try { audio ??= new AudioContext(); audio.resume().catch(() => {}); }
      catch { audio = null; }
    }
    spawn(now, true);
    canvas.focus();
    if (!touch && !document.pointerLockElement) canvas.requestPointerLock?.()?.catch?.(() => {});
  }
  function exit() {
    if (!saved) return;
    S.keys.clear();
    Object.assign(S, saved, { anim: null, glide: null });
    saved = null; name = null;
    mouse.visible = pair.visible = false;
    hud.hidden = true;
    document.body.classList.remove('hunting');
    document.exitPointerLock?.();
    canvas.focus();
  }
  function pounce() {
    const now = performance.now() / 1000;
    if (!name || now - pounceAt < .45 || now >= deadline) return;
    pounceAt = now;
    sound(260, 60, .22);
  }
  function update(now, dt, running) {
    if (!name || !result.hidden) return;
    if (now >= deadline) {
      mouse.visible = pair.visible = false;
      $('clock').textContent = '0:00';
      $('round-score').textContent = name + ' caught ' + count + (count === 1 ? ' mouse' : ' mice');
      result.hidden = false;
      S.keys.clear();
      document.exitPointerLock?.();
      $('replay').focus();
      return;
    }
    const time = Math.ceil(deadline - now), elapsed = now - pounceAt, strike = Math.max(0, Math.sin(Math.min(1, elapsed / .38) * Math.PI));
    const clock = Math.floor(time / 60) + ':' + String(time % 60).padStart(2, '0');
    if ($('clock').textContent !== clock) $('clock').textContent = clock;
    $('clock').classList.toggle('urgent', time <= 10);
    $('hunt-help').hidden = time < duration - 8;
    $('reward').hidden = now - caughtAt > .85;
    const stride = running ? Math.sin(now * 16) : .2 * Math.sin(now * 3);
    camera.position.y += .008 * stride + .065 * strike;
    camera.rotation.z = stride * .009;
    S.fovT = 76 + (running ? 5 : 0) + 8 * strike;
    pair.children.forEach((paw, i) => {
      const s = i ? 1 : -1;
      paw.position.set(s * (.076 - .04 * strike) * Math.min(1, camera.aspect), -.124 + .056 * strike + s * .006 * stride, -.097 - .058 * strike);
      paw.rotation.set(.23 + strike * .35, s * .24, s * .2);
    });
    const pos = mouse.position, distance = camera.position.distanceTo(pos);
    if (mouse.visible && (mouseLayer !== S.layer || distance > 7 || (now > nextSpawn && (distance > 3 || !visible())))) {
      mouse.visible = false; nextSpawn = now + .3;
    }
    if (!mouse.visible && now >= nextSpawn) spawn(now, false);
    $('bearing').hidden = !mouse.visible;
    const dx = pos.x - S.x, dy = -pos.z - S.y, d = Math.hypot(dx, dy);
    const angle = wrap(S.yaw - G.dirYaw(dx, dy));
    const ready = mouse.visible && d < reach && S.pitch < .45 && (d < .32 || Math.abs(angle) < .38) && visible();
    hud.classList.toggle('ready', ready);
    $('bearing').style.transform = 'rotate('+angle+'rad)';
    const range = d.toFixed(1) + ' m';
    if ($('distance').textContent !== range) $('distance').textContent = range;
    if (elapsed < .21 && elapsed >= 0) {
      const [fx, fy] = G.yawDir(S.yaw);
      const m = G.move(walk, S, S.x + fx * dt * 3.7, S.y + fy * dt * 3.7);
      Object.assign(S, m);
      if (ready) {
        mouse.visible = false;
        nextSpawn = now + .84; caughtAt = now;
        $('caught').textContent = String(++count);
        sound(620, 1350, .34);
        return;
      }
    }
    if (!mouse.visible || now < nextTurn) return;
    // Prefer clear escape lanes leading away from the player.
    if (now >= nextTurn + .46 || lane(pos.x, -pos.z, heading, .24) < .09) {
      let best = -Infinity;
      for (let i = 0; i < 12; i++) {
        const a = heading + i * Math.PI / 6;
        const merit = lane(pos.x, -pos.z, a, 1.1) + .28 * Math.cos(a - G.dirYaw(dx, dy)) + .24 * Math.random();
        if (merit > best) { best = merit; mouse.rotation.y = a + Math.PI; }
      }
      heading = mouse.rotation.y - Math.PI;
      nextTurn = now;
    }
    const [fx, fy] = G.yawDir(heading), speed = d < 2.3 ? 1.05 : .38;
    const x = pos.x + fx * dt * speed, y = -pos.z + fy * dt * speed;
    if (G.isFree(walk, S.layer, x, y) && !G.isSoft(walk, S.layer, x, y)) pos.set(x, G.zAt(walk, S.layer, x, y), -y);
    scurry(now * 26);
  }
  $('leave-hunt').onclick = $('return').onclick = exit;
  $('replay').onclick = () => start(name);
  $('swipe').onclick = pounce;
  return { start, exit, update, pounce, get active() { return name; }, get finished() { return !result.hidden; } };
}
