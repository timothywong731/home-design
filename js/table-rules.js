// English peg solitaire. Cells are numbered across the enclosing 7 × 7 square.
export const holes = Array.from({length:49}, (_,i) => i).filter(i =>
  Math.abs(i%7-3) <= 1 || Math.abs(Math.floor(i/7)-3) <= 1);
export const marbles = () => Array.from({length:49}, (_,i) => holes.includes(i) && i !== 24 ? i+1 : 0);
export function jumps(b, i) {
  if (!b[i]) return [];
  return [-14,14,-2,2].filter(d => holes.includes(i+d) && !b[i+d] && b[i+d/2] &&
    (Math.abs(d) === 14 || Math.abs((i+d)%7 - i%7) === 2)).map(d => i+d);
}
export function move(b, from, to, jump = false) {
  const next = b.slice();
  next[to] = b[from]; next[from] = 0;
  if (jump) next[(from+to)/2] = 0;
  return next;
}

// Xiangqi. Red is positive, moves up the board and starts at the bottom.
export const names = ['','Chariot','Horse','Elephant','Advisor','General','Cannon','Soldier'];
export function chess() {
  const b = Array(90).fill(0);
  for (const [i,p] of [1,2,3,4,5,4,3,2,1].entries()) b[i] = -(b[89-i] = p);
  for (const i of [19,25]) b[i] = -(b[89-i] = 6);
  for (let i=27; i<=35; i+=2) b[i] = -(b[89-i] = 7);
  return b;
}
const axes = [[1,0],[-1,0],[0,1],[0,-1]], diagonals = [[1,1],[1,-1],[-1,1],[-1,-1]];
function targets(b,i) {
  const p = Math.abs(b[i]), side = Math.sign(b[i]), x = i%9, y = Math.floor(i/9), out = [];
  function add(dx,dy) {
    const c = x+dx, r = y+dy, t = c+9*r;
    if (c<0 || c>8 || r<0 || r>9 || b[t]*side>0) return;
    if ((p===4 || p===5) && (c<3 || c>5 || (side>0 ? r<7 : r>2))) return;
    if (p===3 && (side>0 ? r<5 : r>4)) return;
    out.push(t);
  }
  if (p===1 || p===6) {
    for (const [dx,dy] of axes) {
      let screen = false;
      for (let c=x+dx,r=y+dy; c>=0 && c<9 && r>=0 && r<10; c+=dx,r+=dy) {
        const t = c+r*9;
        if (!b[t]) { if (!screen) out.push(t); continue; }
        if (p===6 && !screen) { screen = true; continue; }
        if (b[t]*side<0) out.push(t);
        break;
      }
    }
  } else if (p===2) {
    for (const [dx,dy] of axes) if (!b[i+dx+9*dy]) {
      add(2*dx+dy,2*dy+dx); add(2*dx-dy,2*dy-dx);
    }
  } else if (p===3) {
    for (const [dx,dy] of diagonals) if (!b[i+dx+9*dy]) add(dx*2,dy*2);
  } else if (p===4 || p===5) {
    for (const [dx,dy] of p===4 ? diagonals : axes) add(dx,dy);
    if (p===5) {
      let t = i-9*side;
      while (b[t]===0) t-=9*side;
      if (b[t]===-5*side) out.push(t);
    }
  } else if (p===7) {
    add(0,-side);
    if (side>0 ? y<5 : y>=5) { add(1,0); add(-1,0); }
  }
  return out;
}
export function check(b,side) {
  const k = b.indexOf(5*side);
  if (k<0) return true;
  return b.some((p,i) => p*side<0 && targets(b,i).includes(k));
}
export function legal(b,side) {
  const moves = [];
  for (let i=0;i<90;i++) if (b[i]*side>0) {
    for (const j of targets(b,i)) if (!check(move(b,i,j),side)) moves.push([i,j]);
  }
  return moves;
}

const value = [0,900,425,210,210,20000,455,100];
function score(b,side) {
  let total = 0;
  for (let i=0;i<90;i++) if (b[i]) {
    const p = Math.abs(b[i]), s = Math.sign(b[i]), advance = Math.floor((s>0 ? 89-i : i)/9);
    const centre = 4-Math.abs(i%9-4);
    let v = value[p];
    if (p===7) v += advance*6 + (advance>=5 ? 84+centre*9 : 0);
    if (p===1 || p===2 || p===6) v += centre*4 + Math.min(advance,5)*4;
    total += v*s;
  }
  return total*side;
}
// Alpha-beta in a dedicated worker so the board stays responsive during search.
export function reply(b,level) {
  const options = legal(b,-1);
  if (!options.length || !level) return options[Math.floor(Math.random()*options.length)];
  const order = (board,moves) => moves.sort((a,c) => value[Math.abs(board[c[1]])]-value[Math.abs(board[a[1]])]);
  function search(board,side,depth,alpha,beta) {
    if (!board.includes(side*5)) return -50000-depth;
    if (!depth) return score(board,side);
    const moves = order(board,legal(board,side));
    if (!moves.length) return -50000-depth;
    for (const [a,c] of moves) {
      const v = -search(move(board,a,c),-side,depth-1,-beta,-alpha);
      alpha = Math.max(alpha,v);
      if (alpha>=beta) break;
    }
    return alpha;
  }
  let best = -Infinity, chosen;
  for (const m of order(b,options)) {
    const v = -search(move(b,...m),1,level===2 ? 3 : 1,-Infinity,-best);
    if (v>best) { best=v; chosen=m; }
  }
  return chosen;
}

// Two-player double-six draw dominoes. Each end of the chain is oriented left to right.
export const pips = hand => hand.reduce((n,[a,b]) => n+a+b,0);
export function deal() {
  const pool = [];
  for (let a=0;a<=6;a++) for (let b=a;b<=6;b++) pool.push([a,b]);
  for (let i=27;i>0;i--) {
    const j = Math.floor(Math.random()*(i+1));
    [pool[i],pool[j]] = [pool[j],pool[i]];
  }
  return { hands:[pool.splice(0,7),pool.splice(0,7)], pool, chain:[], turn:0 };
}
export const ends = chain => [chain[0]?.[0],chain.at(-1)?.[1]];
export function plays({hands,chain,turn}) {
  const options = [], [l,r] = ends(chain);
  hands[turn].forEach((tile,i) => {
    if (!chain.length || tile.includes(l)) options.push([i,0]);
    if (r!==l && tile.includes(r)) options.push([i,1]);
  });
  return options;
}
export function place(game,i,end) {
  const {hands,turn,chain} = game;
  const [tile] = hands[turn].splice(i,1);
  if (chain.length && tile[1-end] !== ends(chain)[end]) tile.reverse();
  if (end) chain.push(tile); else chain.unshift(tile);
  game.turn = 1-turn;
}
export function result(game) {
  const {hands,pool} = game;
  if (!hands[0].length) return 'You win';
  if (!hands[1].length) return 'Computer wins';
  if (pool.length || plays(game).length || plays({...game,turn:1-game.turn}).length) return '';
  const diff = pips(hands[0])-pips(hands[1]);
  return 'Blocked · '+(diff===0 ? 'Draw' : diff<0 ? 'You win' : 'Computer wins');
}
export function choose(game,level) {
  const options = plays(game);
  if (!level) return options[Math.floor(Math.random()*options.length)];
  const {hands,chain,turn} = game;
  function weight([i,end]) {
    const [a,b] = hands[turn][i];
    if (level===1) return a+b;
    // Favour flexible ends and suits nearly exhausted by visible tiles and our own hand.
    const open = ends(chain);
    if (chain.length) open[end] = a===open[end] ? b : a;
    else open.splice(0,2,a,b);
    const left = hands[turn].filter((_,k) => k!==i);
    const suits = new Set(open);
    const mobility = left.filter(t => t.some(n => suits.has(n))).length;
    const seen = [...chain,...hands[turn]].filter(t => t.some(n => suits.has(n))).length;
    return a+b+(a===b ? 3 : 0)+mobility*5-(suits.size===1 ? 7-seen : 13-seen);
  }
  return options.sort((a,b) => weight(b)-weight(a))[0];
}
