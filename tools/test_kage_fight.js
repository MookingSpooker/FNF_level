// Run the stage's judgement and display code with small stand-ins for FNF.
// Execute with node tools/test_kage_fight.js. No game or save files are changed.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const read = file => fs.readFileSync(path.join(__dirname, '../mods/kage', file), 'utf8').replace(/\r/g, '');
const stage = read('scripts/stages/last-stop.hxc');
const {rounds, scales} = JSON.parse(read('data/kage-fight.json'));
const timeline = JSON.parse(read('data/kage-drops.json'));

function body(name) {
  const start = stage.indexOf('function ' + name + '(');
  assert(start >= 0, name);
  return stage.slice(start, stage.indexOf('\n  }', start) + 4)
    .replace(/:(FlxSprite|Bool|Float|String|Dynamic|Int|\w*Event|Void)\b/g, '')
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
  'hideCharge', 'drawCharge', 'ease', 'clearMeter', 'placeFloor', 'leaveFight', 'keyAt', 'battleCel', 'clearCels', 'dashLines', 'hover', 'collision', 'finishShot', 'recoilWave', 'drawFight'];
const zooms = [], focuses = [];
const ctx = {
  timeline, shotPhase: 0, floorShift: 0, FlxEase: {sineInOut: 1, quadOut: 2},
  PlayState: {instance: {
    tweenCameraZoom: (...args) => zooms.push(args),
    tweenCameraToPosition: (...args) => focuses.push(args)
  }},
  Conductor: {instance: {songPosition: 0}}, Preferences: {downscroll: true, flashingLights: true},
  meterLive: true, inIntro: false, hitTime: [-10000, -10000], holdTime: [0, 0],
  streakCount: 0, lastBreak: -10000, clashing: false, nod: 0, suitScale: scales, lastScene: 0, rise: 98, lift: 1
};
for (const name of ['lights', 'sky', 'fighterX', 'fighterLift', 'chargeSteps']) {
  const values = stage.match(new RegExp('var ' + name + ' = (\\[.*\\]);'))[1];
  ctx[name] = JSON.parse(values.replace(/0x[0-9a-f]+/gi, value => String(Number(value))));
}
for (const name of ['pulseRing', 'meter', 'meterValue', 'comboGlow', 'comboFloor', 'comboArc', 'comboFlare', 'shadow',
  'otherShadow', 'clashStar', 'strike', 'wave', 'halo', 'orbit', 'seal']) ctx[name] = sprite();
for (const name of ['outfits', 'replies', 'bodies', 'masks', 'players', 'releases']) ctx[name] = group(6);
Object.assign(ctx, {pips: group(5), comboMotes: group(12), fighters: group(10), echoes: group(10), steps: group(10), stepEchoes: group(10), duelActors: group(8), speedLines: group(12),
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
for (const fps of [24, 60, 144]) for (const full of [true, false]) {
  ctx.Preferences.flashingLights = full;
  ctx.Preferences.zoomCamera = true;
  ctx.Preferences.downscroll = full;
  for (const [i, round] of rounds.entries()) {
    const drop = timeline.drops[i];
    const landing = [];
    zooms.length = focuses.length = 0;
    let lastRadius = 0;
    for (let ms = drop.start; ms < drop.end+40000/timeline.bpm; ms += 1000/fps) {
      const t = (ms-drop.start)*timeline.bpm/60000;
      const scene = ms>=drop.end ? 0 : full && drop.cuts.filter(c => c <= ms).length % 2 === 0 ? drop.answer : drop.primary;
      // The singer layer refreshes these before handing off to the fight.
      for (const mask of ctx.masks) mask.alpha = 0;
      ctx.lastScene = scene;
      ctx.drawFight(round, scene, t, t);
      ctx.drawCharge(scene, ms, t);
      if (t > 1 && t < round.hits.at(-1).t-1)
        assert.equal(ctx.floorShift, full ? 67 : 0);
      assert.equal(ctx.comboFloor.y, 565-ctx.floorShift);
      const live = [...ctx.fighters,...ctx.steps].filter(a => a.alpha);
      const final = round.hits.at(-1);
      const age = t - final.t;
      if (full && age>=.105 && age<.855) {
        assert(ctx.pulseRing.alpha > 0);
        assert.equal(ctx.pulseRing.x+320, final.x);
        assert.equal(ctx.pulseRing.y+320, final.y);
        assert(ctx.pulseRing.scale.x > lastRadius);
        lastRadius = ctx.pulseRing.scale.x;
      } else assert.equal(ctx.pulseRing.alpha, 0);
      const opening = ctx.duelActors.filter(a => a.alpha);
      const hover = t < .25;
      assert.equal(ctx.masks[scene].alpha, hover ? 1 : 0);
      assert.equal(live.length, scene ? (hover ? 1 : 2) : 0);
      assert.equal(opening.length, scene ? 0 : 2);
      for (const [side, track] of [round.sumi, round.bf].entries()) {
        if (hover && !side) continue;
        const frame = track[Math.min(track.length-1, Math.floor(t*round.rate))][0];
        if (scene) {
          const slot = scene-1+side*5;
          const actor = (frame>=12 ? ctx.steps : ctx.fighters)[slot];
          assert(actor.alpha);
          assert.equal(actor.animation.frameIndex, frame>=12 ? 4*side+frame-12 : frame);
          assert.equal(actor.scale.x, scales[slot][frame]);
        } else {
          // Flight, tuck, landing and recovery use the opening's streetwear.
          if (side && landing.at(-1) !== frame) landing.push(frame);
          const poses = side ? {11:2, 8:16, 7:3, 0:15} : {11:3, 8:23, 7:4, 0:0};
          const pose = poses[frame];
          const actor = ctx.duelActors[side*4+Math.floor(pose/6)];
          assert(actor && actor.alpha, 'missing landing pose for frame '+frame);
          assert.equal(actor.animation.frameIndex, pose%6);
        }
      }
      for (const actor of [...live,...opening]) {
        assert(Number.isFinite(actor.x + actor.y + actor.angle + actor.scale.x));
        assert(actor.scale.x > 0);
      }
      if (t > round.end+.58) {
        assert(Math.abs(ctx.fighterX[0]-305)<2 && Math.abs(ctx.fighterX[1]-1095)<2);
        assert(ctx.fighterLift.every(h => h < 1));
      }
      assert.equal(ctx.comboGlow.color, ctx.lights[scene]);
      assert.equal(ctx.comboGlow.x, ctx.fighterX[1]-360);
      assert.equal(ctx.comboGlow.y, 665-ctx.fighterLift[1]-360);
      assert.equal(ctx.meter.y, full ? 566 : 62);
      assert.equal(ctx.streakCount, 687);
      if (!full) {
        for (const effect of [ctx.strike, ctx.wave, ctx.clashStar, ...ctx.speedLines, ...ctx.echoes, ...ctx.stepEchoes, ...ctx.comboMotes])
          assert.equal(effect.alpha, 0);
      }
      frames++;
    }
    assert.deepEqual(landing, [11,8,7,0], `drop ${i+1} at ${fps} fps`);
    assert.deepEqual(zooms.map(z => z[0]), full ? [1.24,.78] : []);
    if (full) {
      assert(lastRadius>3);
      assert(zooms[0][1] > 0 && zooms[0][1] < .1);
      assert(zooms[1][1] > 0 && zooms[1][1] < .18);
      assert.deepEqual(focuses.map(f => f[0]), [700,700]);
    }
    ctx.leaveFight();
    assert(!ctx.clashing && ctx.floorShift===0 && ctx.shadow.y===834);
    for (const actor of [...ctx.duelActors, ...ctx.fighters,...ctx.echoes,...ctx.steps,...ctx.stepEchoes,...ctx.speedLines]) assert(!actor.alpha);
  }
}
// Zoom preference and premature exit must not leave the camera punched in.
ctx.Preferences.flashingLights = true;
ctx.Preferences.zoomCamera = false;
zooms.length = 0;
const finish = rounds[0].hits.at(-1).t;
ctx.finishShot(rounds[0], finish-.1);
assert.equal(zooms.length,0);
ctx.Preferences.zoomCamera = true;
ctx.clashing = true;
ctx.finishShot(rounds[0], finish-.1);
ctx.leaveFight();
assert.deepEqual(zooms.map(z => z[0]), [1.24,.8]);
ctx.clearMeter();
assert(!ctx.meterLive && !ctx.streakCount && !ctx.comboGlow.alpha && !ctx.meterValue.visible);
console.log('Passed judgement, reset, charge and fight checks across', frames, 'simulated frames.');

// Exercise the actual stage hooks without modifying a save file.
const log = [];
function sound() {
  return {
    playing:false, time:0, starts:0,
    play(force, ms) { this.starts++; this.time=ms; this.playing=true; },
    stop() { this.playing=false; this.time=0; },
    pause() { this.playing=false; },
    resume() { this.playing=true; },
    destroy() { this.destroyed=true; }
  };
}
const win = JSON.parse(read('data/kage-victory.json'));
const play = ctx.PlayState.instance;
Object.assign(ctx, {
  trace: msg => log.push(msg), bouts: rounds.map(sound), sounding:-1, resumeBout:false, duelSound:null,
  duel:{beatSeconds:60/timeline.bpm}, victory:win, inVictory:false, won:false, winTime:0,
  nextShot:0, winner:{...sprite(), frameWidth:1672,frameHeight:941},
  skipLabel:sprite(), bars:group(2), dancers:group(6), trails:group(8), light:sprite(),
  rays:sprite(), echo:sprite(), shockwave:sprite(), train:sprite(), moon:sprite(), dusk:sprite(), leds:sprite(),
  backdrop(){}, atmosphere(){}, setTheme(){}, Paths:{sound:n=>n},
  FunkinSound:{load(){return {...sound(),playing:true};}}
});
const event = () => ({eventCanceled:false,cancel(){this.eventCanceled=true;}});
let results=0;
Object.assign(play, {
  controls:{CUTSCENE_ADVANCE:false}, camHUD:{visible:true}, camCutscene:{}, mayPauseGame:true,
  endSong() {
    const followup=event();
    ctx.onSongEnd(followup);
    assert(!followup.eventCanceled);
    results++;
  }
});
const methods = ['onSongEnd','drawVictory','updateVictory','stopDuelSound','stopBout',
  'syncBout','onPause','onResume','onSongRetry','moveFighter'];
require('node:vm').runInNewContext(methods.map(body).join('\n'), ctx);
ctx.meterLive = true;
for (let i=0;i<5;i++) {
  const stem=ctx.bouts[i];
  ctx.syncBout(i,212);
  assert(stem.playing && stem.time===212);
  ctx.syncBout(i,220);
  assert.equal(stem.time,212);
  ctx.syncBout(i,828);
  assert.equal(stem.time,828);
  ctx.onPause(event());
  assert(!stem.playing);
  ctx.onResume(event());
  assert(stem.playing && stem.starts===1);
  ctx.syncBout(-1,0);
  assert(!stem.playing && ctx.sounding===-1);
}
ctx.syncBout(0,0);
ctx.onSongRetry(event());
assert(!ctx.bouts[0].playing);
for (const flag of ['isChartingMode','isMinimalMode']) {
  play[flag]=true;
  const e=event();
  ctx.onSongEnd(e);
  assert(!e.eventCanceled && !ctx.inVictory);
  play[flag]=false;
}
for (const fps of [24,60,144]) for (const full of [true,false]) {
  for (const skipAt of [null,.02,.58,2.1,4.2]) {
    const prior=results;
    ctx.onSongRetry(event());
    ctx.Preferences.flashingLights=full;
    ctx.Preferences.zoomCamera=full;
    const e=event();
    ctx.onSongEnd(e);
    assert(e.eventCanceled && ctx.inVictory && !play.camHUD.visible);
    const duplicate=event();
    ctx.onSongEnd(duplicate);
    assert(duplicate.eventCanceled);
    const audio=ctx.duelSound;
    let card=false;
    for (let frame=0;frame<6*fps && ctx.inVictory;frame++) {
      const t=frame/fps;
      play.controls.CUTSCENE_ADVANCE = skipAt!=null && t>=skipAt && t<skipAt+.08;
      if (full) audio.time=(frame+1)*1000/fps;
      else audio.playing=false;
      ctx.updateVictory(1/fps);
      if (ctx.winner.alpha) card=true;
      if (ctx.inVictory) assert.equal(ctx.duelActors.filter(a=>a.alpha).length,2);
    }
    assert.equal(card,skipAt==null || skipAt<.2 || skipAt>3.51);
    assert.equal(results,prior+1);
    assert(audio.destroyed && !ctx.inVictory && ctx.won && !play.isInCutscene);
    assert(!ctx.winner.alpha && !ctx.skipLabel.visible && play.camHUD.visible && play.mayPauseGame);
  }
}
console.log('Passed five audio tracks and',results,'watch/skip and Results transitions.');
