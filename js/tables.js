// The walkthrough retains the original sets. During play a second camera looks straight
// down at the same table and individually movable pieces replace the joined GLB pieces.
import * as THREE from 'three';
import * as R from './table-rules.js';

const $ = id => document.getElementById(id);
const title = g => ({solitaire:'Marble solitaire',xiangqi:'Chinese chess',domino:'Dominoes'})[g];
const levels = ['Easy','Medium','Hard'];
const square = (i,n) => String.fromCharCode(65+i%n)+(1+Math.floor(i/n));
const button = (label,click) => {
  const b = document.createElement('button');
  b.textContent = label;
  b.onclick = click;
  return b;
};

export function initTables({scene,camera,findNode,roomEnv,enter}) {
  const solitaire = findNode('living.solitaire'), chess = findNode('living.xiangqi');
  const box = findNode('living.domino_box');
  if (!solitaire || !box) return;
  // The seated visitor looks east. Slide the entire dynamic set north, towards the free end.
  chess.position.z -= .26;
  chess.updateMatrixWorld(true);
  function tag(node,game) {
    node?.traverse(o => { if (o.isMesh) o.userData.game = game; });
  }
  tag(solitaire,'solitaire'); tag(chess,'xiangqi');
  for (const suffix of ['','.lid','.tiles_in','.tiles_out']) tag(findNode('living.domino_box'+suffix),'domino');
  const menu = $('game-menu'), dialog = $('table'), board = $('board'), prompt = $('difficulty');
  const info = $('game-info'), note = $('game-note'), undo = $('undo'), rack = $('rack'), ends = $('ends');
  const eye = new THREE.PerspectiveCamera(), group = new THREE.Group(), centre = new THREE.Vector3();
  const viewRotation = new THREE.Quaternion();
  let game, solo, domino, level, state, history, selected, moves, busy, over, timer, worker, startTime, span;
  let motion;
  const originals = [], materials = new Map(), shapes = new Map();
  const visit = $('btn-games');
  visit.hidden = false;
  visit.onclick = () => menu.showModal();
  menu.querySelector('.icon').onclick = () => menu.close();
  for (const btn of menu.querySelectorAll('[data-game]')) btn.onclick = () => {
    menu.close();
    start(btn.dataset.game,false);
  };

  function stopAI() {
    clearTimeout(timer);
    worker?.terminate(); worker = null;
    busy = false;
  }
  function exit() {
    stopAI();
    for (const o of originals) o.visible = true;
    originals.length = 0;
    group.clear(); group.removeFromParent();
    document.body.classList.remove('playing');
    dialog.close();
  }
  $('leave-table').onclick = exit;
  dialog.oncancel = e => { e.preventDefault(); exit(); };
  dialog.onkeydown = e => { if (e.code==='KeyQ') exit(); };
  $('new-game').onclick = setup;
  prompt.querySelectorAll('button').forEach((btn,i) => btn.onclick = () => {
    level = i; prompt.hidden = true;
    if (domino) drawDominoes(); else drawBoard();
  });

  function start(which,zoom) {
    enter();
    game = which; solo = game==='solitaire'; domino = game==='domino';
    document.body.classList.add('playing');
    $('game-title').textContent = title(game);
    dialog.className = game;
    const set = solo ? solitaire : domino ? box : chess;
    set.getWorldPosition(centre);
    centre.y = solo ? .655 : domino ? .46 : .475;
    if (domino) centre.z = -1.945;
    span = solo ? .24 : domino ? .58 : .475;
    group.position.copy(centre);
    group.rotation.y = THREE.MathUtils.degToRad(solo ? 9 : domino ? 90 : 95);
    viewRotation.setFromEuler(new THREE.Euler(-Math.PI/2,group.rotation.y,0,'YXZ'));
    if (!domino) set.traverse(o => {
      if (!o.isMesh) return;
      const m = o.material;
      materials.set(m.name,m);
      if (!/xiangqi_board|solitaire/.test(m.name)) { originals.push(o); o.visible = false; }
    });
    scene.add(group);
    startTime = performance.now() - (zoom && !matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 650);
    dialog.showModal();
    setup();
  }
  function view(now) {
    const t = Math.min(1,Math.max(0,(now-startTime)/600)), u = t*t*(3-2*t);
    const px = board.offsetWidth, h = innerHeight;
    const dist = 1.2;
    eye.position.copy(centre); eye.position.y += dist;
    eye.position.lerp(camera.position,1-u);
    eye.quaternion.copy(camera.quaternion).slerp(viewRotation,u);
    eye.aspect = innerWidth/h;
    eye.fov = THREE.MathUtils.lerp(camera.fov,2*Math.atan(span*h/(2*dist*px))*180/Math.PI,u);
    // Clip the lampshade above the side table, keeping the field and its rim in view.
    eye.near = .05 + (dist-.11)*u**8;
    eye.updateProjectionMatrix();
    dialog.classList.toggle('zooming',t<1);
    if (motion) {
      const p = Math.min(1,Math.max(0,(now-motion.start)/240));
      motion.mesh.position.lerpVectors(motion.from,motion.to,p*p*(3-2*p));
      motion.mesh.position.y += (solo ? .025 : .006)*Math.sin(Math.PI*p);
      if (p===1) motion = null;
    }
    return eye;
  }
  function setup() {
    stopAI();
    state = solo ? R.marbles() : domino ? R.deal() : R.chess();
    history = []; selected = null; over = false;
    level = null;
    info.textContent = 'Living room';
    note.textContent = '';
    rack.replaceChildren(); ends.replaceChildren(); board.replaceChildren(); group.clear();
    undo.hidden = domino; undo.disabled = true;
    prompt.hidden = solo;
    prompt.querySelector('p').textContent = domino ?
      'Match either end of the chain. Draw if stuck. Empty your hand first or hold fewer pips when blocked.' :
      'You play red and move first. Select a piece to see its legal moves. Trap the opposing general to win.';
    if (!domino) drawBoard();
  }

  // Atlas order and board measurements follow blender/rooms/living_games.py.
  function piece(p) {
    const k = Math.abs(p)-1+(p<0 ? 7 : 0);
    const id = solo ? 'marble'+p%5 : 'disc'+k;
    if (!shapes.has(id)) {
      let mesh;
      if (solo) {
        const tone = ['cream','honey','strata','cream','pink'][p%5];
        const mat = materials.get('living_onyx_'+tone).clone();
        mat.envMap = roomEnv; mat.envMapIntensity = 1.05;
        const geo = new THREE.SphereGeometry(.01025,32,20);
        const {uv,position} = geo.attributes;
        for (let j=0;j<uv.count;j++) uv.setXY(j,.5+position.getX(j)*26,.5+position.getZ(j)*26);
        mesh = new THREE.Mesh(geo,mat);
      } else {
        const geo = new THREE.CylinderGeometry(.019,.019,.014,48), uv = geo.attributes.uv;
        const pos = geo.attributes.position;
        for (let j=0;j<uv.count;j++) {
          const cell = geo.attributes.normal.getY(j)>.99 ? k : 14;
          uv.setXY(j,(cell%4+.5)/4+pos.getX(j)*6.25,(Math.floor(cell/4)+.5)/4+pos.getZ(j)*6.25);
        }
        const mat = new THREE.MeshBasicMaterial({map:materials.get('living_xiangqi_pieces').map});
        mat.color.setScalar(1.65);
        mesh = new THREE.Mesh(geo,mat);
      }
      shapes.set(id,mesh);
    }
    return shapes.get(id).clone();
  }
  function drawBoard(animate = false) {
    const n = solo ? 7 : 9, step = solo ? .0238 : .0445, waiting = !solo && level===null;
    const last = history.at(-1), active = document.activeElement?.dataset.cell;
    board.replaceChildren(); group.clear(); motion = null;
    moves = solo ? R.holes.flatMap(i => R.jumps(state,i).map(j => [i,j])) : R.legal(state,busy ? -1 : 1);
    const count = state.filter(Boolean).length;
    const win = !moves.length;
    const repeated = !solo && history.filter((h,i) => i%2===history.length%2 && h.board.every((p,j)=>p===state[j])).length>=2;
    over = win || repeated;
    undo.disabled = !history.length;
    if (solo) {
      info.textContent = count+' marble'+(count===1?'':'s')+' left';
      note.textContent = win ? (count===1 ? 'Solved'+(state[24] ? ' · Perfect centre finish' : '') : 'No more jumps · Undo or start again') :
        selected===null ? 'Jump over a marble into an empty hole. Leave just one.' : 'Choose a highlighted hole';
    } else if (!waiting) {
      info.textContent = 'Red · '+levels[level]+' AI';
      note.textContent = win ? (busy ? 'You win' : 'Computer wins') : repeated ? 'Draw · Repeated position' :
        busy ? 'Computer is thinking…' : (R.check(state,1) ? 'Check · ' : '')+
        (selected===null ? 'Your turn · Select a red piece' : R.names[state[selected]]+' · Choose a marked point');
    }
    for (let i=0;i<state.length;i++) {
      if (solo && !R.holes.includes(i)) continue;
      const p = state[i], x = (i%n-(n-1)/2)*step, z = (Math.floor(i/n)-(solo?3:4.5))*step;
      const target = moves.some(([a,b]) => a===selected && b===i);
      const pick = moves.some(([a]) => a===i);
      const btn = button('',() => select(i,target));
      btn.dataset.cell = i;
      btn.disabled = waiting || over || busy || !(target || pick);
      btn.className = ['cell',p?'occupied':'empty',target?'target':'',selected===i?'chosen':'',
        !solo && last?.move.includes(i)?'recent':''].join(' ');
      const name = !p ? 'Empty' : solo ? 'Marble' : (p>0?'Red ':'Green ')+R.names[Math.abs(p)];
      btn.title = name+' '+square(i,n);
      btn.setAttribute('aria-label',btn.title+(target?' · Move here':''));
      btn.style.left = (50+100*x/span)+'%'; btn.style.top = (50+100*z/span)+'%';
      board.append(btn);
      if (btn.dataset.cell===active && !btn.disabled) btn.focus({preventScroll:true});
      if (p) {
        const mesh = piece(p);
        mesh.position.set(x,.007,z);
        if (solo) mesh.rotation.y = p*2.4;
        if (animate && last?.move[1]===i && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
          const a = last.move[0], from = mesh.position.clone();
          from.x += (a%n-i%n)*step; from.z += (Math.floor(a/n)-Math.floor(i/n))*step;
          motion = {mesh,from,to:mesh.position.clone(),start:performance.now()};
        }
        group.add(mesh);
      }
    }
  }
  function select(i,target) {
    if (!target) { selected = i===selected ? null : i; drawBoard(); return; }
    const m = [selected,i];
    history.push({board:state,move:m});
    state = R.move(state,...m,solo);
    selected = null; busy = !solo;
    drawBoard(true);
    if (solo || over) return;
    worker = new Worker(new URL('./chess-worker.js',import.meta.url),{type:'module'});
    worker.onmessage = ({data}) => {
      timer = setTimeout(() => {
        stopAI();
        history.push({board:state,move:data});
        state = R.move(state,...data);
        drawBoard(true);
      },380);
    };
    worker.onerror = () => { undo.click(); note.textContent = 'AI unavailable · Move undone'; };
    worker.postMessage({board:state,level});
  }
  undo.onclick = () => {
    if (!history.length) return;
    stopAI();
    if (!solo && history.length%2===0) history.pop();
    state = history.pop().board; selected = null;
    drawBoard();
  };

  // Alternate row direction so the matching halves meet at each bend.
  function tile(pair,click) {
    const el = click ? button('',click) : document.createElement('div');
    el.className = 'tile';
    el.setAttribute('aria-label',pair.join('–'));
    for (const n of pair) {
      const half = document.createElement('span');
      for (const k of ['','5','19','159','1379','13579','134679'][n]) {
        const pip = document.createElement('i');
        pip.style.gridArea = (Math.ceil(k/3))+' / '+((k-1)%3+1);
        half.append(pip);
      }
      el.append(half);
    }
    return el;
  }
  function play(i,end) {
    R.place(state,i,end);
    selected = null;
    drawDominoes();
  }
  function drawDominoes() {
    board.replaceChildren(); rack.replaceChildren(); ends.replaceChildren();
    const {hands,turn,pool,chain} = state;
    const options = R.plays(state), finish = R.result(state);
    const cols = Math.max(4,Math.ceil(Math.sqrt(chain.length*1.15)));
    const rows = Math.ceil(chain.length/cols);
    const width = Math.min(92/cols,79/rows);
    chain.forEach((pair,i) => {
      const row = Math.floor(i/cols), col = row%2 ? cols-1-i%cols : i%cols;
      const el = tile(row%2 ? [...pair].reverse() : pair);
      el.style.width = width+'%';
      el.style.left = (50+(col-Math.min(cols,chain.length)/2)*width)+'%';
      el.style.top = (50+(row-(rows-1)/2)*width*1.16)+'%';
      if (i && i%cols===0) el.classList.add(row%2 ? 'turn-right' : 'turn-left');
      if (!i || i===chain.length-1) el.classList.add('tip');
      board.append(el);
    });
    info.textContent = levels[level]+' AI · '+hands[1].length+' tiles · '+pool.length+' to draw';
    const labels = ['Start','End'];
    if (chain.length) {
      const values = R.ends(chain);
      note.textContent = 'Open ends  '+values.join('  /  ')+'   ·   ';
    } else note.textContent = '';
    note.textContent += finish || (turn ? 'Computer is thinking…' : selected!==null ? 'Choose an end' :
      !chain.length ? 'Your turn · Play any tile' : options.length ? 'Play a matching tile' : 'No match');
    if (finish) note.textContent += ' · Pips '+R.pips(hands[0])+' to '+R.pips(hands[1]);
    hands[0].forEach((pair,i) => {
      const choices = options.filter(m => m[0]===i);
      const el = tile(pair,() => {
        if (choices.length===1) play(...choices[0]);
        else { selected = selected===i ? null : i; drawDominoes(); }
      });
      el.disabled = !!(finish || turn || !choices.length);
      el.classList.toggle('chosen',selected===i);
      rack.append(el);
    });
    if (finish) return;
    if (turn) {
      timer = setTimeout(() => {
        while (state.pool.length && !R.plays(state).length) hands[1].push(state.pool.pop());
        const action = R.choose(state,level);
        if (action) play(...action);
        else { state.turn = 0; drawDominoes(); }
      },650);
    } else if (!options.length) {
      ends.append(button(pool.length?'Draw tile':'Pass',() => {
        if (pool.length) hands[0].push(pool.pop()); else state.turn = 1;
        drawDominoes();
      }));
    } else if (selected!==null) {
      for (const [i,end] of options) if (i===selected)
        ends.append(button(labels[end]+' · '+R.ends(chain)[end],() => play(i,end)));
    }
  }

  return { start, view, title, get active() { return dialog.open; } };
}
