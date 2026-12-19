// Run the stage's judgement and display code with small stand-ins for FNF.
// Execute with node tools/test_kage_fight.js. No game or save files are changed.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const read = file => fs.readFileSync(path.join(__dirname, '../mods/kage', file), 'utf8').replace(/\r/g, '');
const stage = read('scripts/stages/last-stop.hxc');
const rounds = JSON.parse(read('data/kage-fight.json'));
const timeline = JSON.parse(read('data/kage-drops.json'));

function body(name) {
  const start = stage.indexOf('function ' + name + '(');
  assert(start >= 0, name);
  return stage.slice(start, stage.indexOf('\n  }', start) + 4)
    .replace(/:(Bool|Float|String|Dynamic|Int|\w*Event|Void)\b/g, '')
    .replace(/super\.on\w+\(event\);/g, '')
    .replace(/for \((\w+) in 0\.\.\.([\w.]+)\)/g, 'for(let $1=0;$1<$2;$1++)')
    .replace(/for \((\w+) in /g, 'for(let $1 of ');
}

function sprite() {
  const set = function(x, y) { this.x = x; this.y = y; };
  return {x: 0, y: 0, alpha: 0, animation: {}, scale: {set}, origin: {set}, setPosition: set};
}
const group = length => Array.from({length}, sprite);
const controls = ['breakStreak', 'onNoteHit', 'onNoteMiss', 'onNoteHoldDrop', 'onNoteGhostMiss',
  'hideCharge', 'drawCharge', 'ease', 'clearMeter', 'leaveFight', 'keyAt', 'moveFighter', 'collision', 'drawFight'];
const ctx = {
  Conductor: {instance: {songPosition: 0}}, Preferences: {downscroll: true, flashingLights: true},
  meterLive: true, inIntro: false, hitTime: [-10000, -10000], holdTime: [0, 0],
  streakCount: 0, lastBreak: -10000, clashing: false, lastScene: 0, rise: 98, lift: 1
};
for (const name of ['lights', 'sky', 'relight', 'fighterX', 'fighterLift', 'chargeSteps']) {
  const values = stage.match(new RegExp('var ' + name + ' = (\\[.*\\]);'))[1];
  ctx[name] = JSON.parse(values.replace(/0x[0-9a-f]+/gi, value => String(Number(value))));
}
for (const name of ['meter', 'meterValue', 'comboGlow', 'comboFloor', 'comboArc', 'comboFlare', 'shadow',
  'otherShadow', 'clashStar', 'strike', 'wave', 'halo', 'orbit', 'seal']) ctx[name] = sprite();
for (const name of ['outfits', 'replies', 'bodies', 'masks', 'players', 'releases']) ctx[name] = group(6);
Object.assign(ctx, {pips: group(5), comboMotes: group(12), duelActors: group(10), trails: group(10),
  sparks: group(12), ripples: group(2), pools: group(2)});
require('node:vm').runInNewContext(controls.map(body).join('\n'), ctx);

function note(judgement, player = true, eventCanceled = false) {
  return {judgement, eventCanceled, note: {noteData: {getMustHitNote: () => player, length: 0}}};
}
for (const judgement of ['good', 'sick', 'perfect']) ctx.onNoteHit(note(judgement));
ctx.onNoteHit(note('perfect', false));
ctx.onNoteHit(note('bad', true, true));
ctx.onNoteMiss(note('', false));
ctx.onNoteMiss(note('', true, true));
ctx.onNoteGhostMiss({healthChange: 0, scoreChange: 0});
ctx.onNoteHoldDrop({isComboBreak: false});
assert.equal(ctx.streakCount, 3);
for (const reset of [
  () => ctx.onNoteHit(note('bad')),
  () => ctx.onNoteHit(note('shit')),
  () => ctx.onNoteMiss(note('')),
  () => ctx.onNoteGhostMiss({healthChange: -1, scoreChange: 0}),
  () => ctx.onNoteHoldDrop({isComboBreak: true})
]) {
  ctx.onNoteHit(note('good'));
  ctx.drawCharge(1, 200, 1);
  assert(ctx.comboGlow.alpha > 0);
  reset();
  ctx.drawCharge(1, 215, 1);
  assert.equal(ctx.streakCount, 0);
  assert.equal(ctx.meterValue.text, '0');
  for (const effect of [ctx.comboGlow, ctx.comboFloor, ctx.comboArc, ctx.comboFlare, ...ctx.comboMotes, ...ctx.pips])
    assert.equal(effect.alpha, 0);
}
let brightness = 0;
for (let streak = 1; streak <= 687; streak++) {
  ctx.onNoteHit(note('sick'));
  ctx.drawCharge(0, 315, 2);
  assert(ctx.comboGlow.alpha > brightness);
  brightness = ctx.comboGlow.alpha;
  assert.equal(ctx.meterValue.text, String(streak));
  assert.equal(ctx.pips.filter(p => p.alpha).length, [1,10,25,50,100].filter(n => n <= streak).length);
}

let frames = 0;
for (const full of [true, false]) {
  ctx.Preferences.flashingLights = full;
  ctx.Preferences.downscroll = full;
  for (const [i, round] of rounds.entries()) {
    const drop = timeline.drops[i];
    for (let ms = drop.start; ms < drop.end; ms += 1000/60) {
      const t = (ms-drop.start)*timeline.bpm/60000;
      const scene = full && drop.cuts.filter(c => c <= ms).length % 2 === 0 ? drop.answer : drop.primary;
      ctx.lastScene = scene;
      ctx.drawFight(round, scene, t);
      ctx.drawCharge(scene, ms, t);
      const actors = ctx.duelActors.filter(a => a.alpha);
      assert.equal(actors.length, 2);
      assert.equal(actors[1].color, ctx.relight[scene]);
      assert.equal(ctx.comboGlow.color, ctx.lights[scene]);
      assert.equal(ctx.comboGlow.x, ctx.fighterX[1]-360);
      assert.equal(ctx.comboGlow.y, 665-ctx.fighterLift[1]-360);
      assert.equal(ctx.meter.y, full ? 566 : 62);
      assert.equal(ctx.streakCount, 687);
      if (!full) {
        for (const effect of [ctx.strike, ctx.wave, ctx.clashStar, ...ctx.trails, ...ctx.comboMotes])
          assert.equal(effect.alpha, 0);
      }
      frames++;
    }
    ctx.leaveFight();
    assert(!ctx.clashing && ctx.duelActors.every(a => !a.alpha) && ctx.trails.every(a => !a.alpha));
  }
}
ctx.clearMeter();
assert(!ctx.meterLive && !ctx.streakCount && !ctx.comboGlow.alpha && !ctx.meterValue.visible);
console.log('Passed judgement, reset, charge and fight checks across', frames, 'simulated frames.');
