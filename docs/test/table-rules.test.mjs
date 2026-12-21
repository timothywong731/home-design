import assert from 'node:assert/strict';
import * as R from '../js/table-rules.js';

const marbles = R.marbles();
assert.equal(R.holes.length,33);
assert.equal(marbles.filter(Boolean).length,32);
assert.deepEqual(R.holes.filter(i=>R.jumps(marbles,i).length),[10,22,26,38]);
const jumped = R.move(marbles,10,24,true);
assert.equal(jumped.filter(Boolean).length,31);
assert.equal(jumped[17],0);
assert.deepEqual(R.jumps(jumped,24),[]);
assert(!R.jumps(Array.from({length:49},(_,i)=>+(i===20 || i===21)),20).includes(22));

const initial = R.chess(), first = R.legal(initial,1);
assert.equal(first.length,44);
assert.equal(first.reduce((n,m) => n+R.legal(R.move(initial,...m),-1).length,0),1920);
const b = Array(90).fill(0);
b[4]=-5; b[85]=5; b[40]=1;
const can = (i,j) => R.legal(b,1).some(([a,c]) => i===a && j===c);
assert(!can(40,41)); // exposes the generals
assert(can(40,31));
b[19]=6; b[1]=-1;
assert(!can(19,1)); b[10]=7; assert(can(19,1)); // screen
b[82]=2; b[73]=7; assert(!can(82,63)); b[73]=0; assert(can(82,63));
b[47]=3; assert(!can(47,27)); assert(can(47,63)); b[55]=7; assert(!can(47,63));
// Both stalemate and checkmate lose in Xiangqi.
const trapped = Array(90).fill(0);
trapped[4]=-5; trapped[85]=5; trapped[12]=trapped[14]=1; trapped[40]=7;
assert(!R.check(trapped,-1));
assert.deepEqual(R.legal(trapped,-1),[]);
trapped[40]=1;
assert(R.check(trapped,-1));
assert.deepEqual(R.legal(trapped,-1),[]);
const after = R.move(initial,54,45);
for (const level of [0,1,2]) {
  const [i,j] = R.reply(after,level);
  assert(R.legal(after,-1).some(([a,c]) => a===i && c===j));
}

const blocked = {hands:[[[0,1]],[[4,5]]],chain:[[2,3]],pool:[],turn:0};
assert.equal(R.result(blocked),'Blocked · You win');
for (let run=0; run<100; run++) {
  const game = R.deal();
  assert.equal(new Set([...game.hands.flat(),...game.pool].map(String)).size,28);
  for (let n=0; !R.result(game); n++) {
    assert(n<100);
    const action = R.choose(game,(run+n)%3);
    if (action) R.place(game,...action);
    else if (game.pool.length) game.hands[game.turn].push(game.pool.pop());
    else game.turn = 1-game.turn;
    assert.equal(game.hands.flat().length+game.pool.length+game.chain.length,28);
    assert(game.chain.every(([a],i) => !i || game.chain[i-1][1]===a));
  }
}
console.log('TABLE RULES OK');
