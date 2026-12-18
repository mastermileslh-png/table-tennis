// Runs the app's REAL code (the <script> in index.html) in Node on every test video, frame by frame.
// The video is decoded with ffmpeg to 480x270 frames (the size the app analyses).
// Usage: node tests/run_scenarios.js [filter] [runs]
const fs = require('fs'), path = require('path'), vm = require('vm'), { execFileSync } = require('child_process');
const root = path.join(__dirname, '..'), vids = path.join(__dirname, 'videos');
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
let js0 = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].pop()[1];
let js = js0;
if (process.env.DIAG) js = js.replace("ev('lost',t,","ev('lostB','x',Math.round(B.x/K),'vx',Math.round(B.vx/K),'Bt',B.t,'id',B.id,'trk',trk&&trk.id,'tX',Math.round(S.x1*PW/K));ev('lost',t,");
if (process.env.DIAG2) { js = js.replace("if(trk.id===rallyBall.id&&!hit.onPerson","if(trk.id===rallyBall.id&&t>5.2)ev('rb',t.toFixed(2),'B',Math.round(rallyBall.x/K),Math.round(rallyBall.y/K),rallyBall.t.toFixed(2),'h',Math.round(hit.x/K),Math.round(hit.y/K),'v',Math.round(trk.vx/K),Math.round(trk.vy/K),'p',!!hit.onPerson);if(trk.id===rallyBall.id&&!hit.onPerson"); js = js.replace("tr.ok=true;tr.dead=false;trk=tr;hit=a.hit;","ev('switch',tr.id,'from',trk&&trk.id,'x',Math.round(tr.x/K),'vx',Math.round(tr.vx/K),'rb',rallyBall.id);tr.ok=true;tr.dead=false;trk=tr;hit=a.hit;"); js = js.replace("if(dt>=-0.05&&dt<0.5&&(nearExpected||nearBat))rallyBall.id=trk.id;","ev('handoff?',trk.id,'dt',dt,'f',Math.round(f.x/K),Math.round(f.y/K),'B',Math.round(rallyBall.x/K),Math.round(rallyBall.y/K),'exp',nearExpected,'bat',nearBat);if(dt>=-0.05&&dt<0.5&&(nearExpected||nearBat))rallyBall.id=trk.id;"); }
js = js.replace(/requestAnimationFrame\(tick\);\n\}\s*$/, `
globalThis.__app={processFrame,startSearch(){tableSearch=true;tableAt=-9},S,setArmed,
  get game(){return game},get pending(){return pending},get evlog(){return evlog},get counts(){return counts}};
}`);

function makeSandbox(FRAME) {
  const els = {};
  const defaults = { unsure: { value: 'ask' }, say: { checked: false }, dbg: { checked: false } };
  const el = id => new Proxy(Object.assign({ classList: { toggle() {}, add() {}, remove() {} }, style: {}, children: [] }, defaults[id] || {}), {
    get(t, k) { if (k in t) return t[k]; if (k === 'getContext') return () => ctx; if (/^(add|remove)EventListener$|^append$|^click$|^focus$/.test(k)) return () => {}; return undefined },
    set(t, k, v) { t[k] = v; return true } });
  const ctx = new Proxy({}, { get: (t, k) => k === 'getImageData' ? () => FRAME.cur : (k in t ? t[k] : () => {}), set: (t, k, v) => (t[k] = v, true) });
  const document = { getElementById: id => els[id] || (els[id] = el(id)), createElement: () => el('_'), querySelectorAll: () => [], querySelector: () => el('_q'),
    addEventListener() {}, documentElement: el('_d'), hidden: false };
  const sb = { document, window: {}, navigator: { webdriver: true }, localStorage: { getItem: () => null, setItem() {}, removeItem() {} },
    performance: { now: () => 0 }, HTMLVideoElement: { prototype: {} }, requestAnimationFrame() {}, setInterval() {}, setTimeout() {},
    console, Math, JSON, Date, Promise, Uint8Array, Uint8ClampedArray, Int16Array, Float32Array, Uint32Array, Set, Map, Array, Object, Number, String, RegExp, isNaN };
  sb.globalThis = sb; sb.window = sb; sb.addEventListener = () => {};
  return sb;
}

function runOne(name, expect) {
  const mp4 = path.join(vids, name + '.mp4');
  const raw = execFileSync('ffmpeg', ['-loglevel', 'error', '-i', mp4, '-vf', 'scale=480:270:flags=bilinear', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'], { maxBuffer: 2 ** 31 });
  const FS = 480 * 270 * 4, n = raw.length / FS, FRAME = { cur: null };
  const sb = makeSandbox(FRAME);
  vm.runInNewContext(js, sb, { filename: 'index.html' });
  const A = sb.__app;
  A.startSearch(); A.setArmed(true);
  for (let i = 0; i < n; i++) { FRAME.cur = { data: new Uint8ClampedArray(raw.buffer, raw.byteOffset + i * FS, FS) }; A.processFrame(i / 30); }
  // decisions in order, from the app's own decision log
  const got = A.evlog.filter(l => /^POINT |^UNSURE /.test(l)).map(l => (l.startsWith('UNSURE') ? '?' : '') + l.split(' ')[1]);
  // an UNSURE decision is followed by nothing else (it waits); a sure one is "POINT"
  const ok = JSON.stringify(got) === JSON.stringify(expect);
  return { ok, got, table: A.S.table ? A.S.how : 'not found', log: A.evlog };
}

const filter = process.argv[2] || '', runs = +(process.argv[3] || 1);
const list = fs.readdirSync(vids).filter(f => f.endsWith('.json') && f.includes(filter)).sort();
let pass = 0, total = 0;
for (const f of list) {
  const meta = JSON.parse(fs.readFileSync(path.join(vids, f)));
  let okRuns = 0, last;
  for (let r = 0; r < runs; r++) { last = runOne(meta.name, meta.expect); if (last.ok) okRuns++; }
  total++; if (okRuns === runs) pass++;
  console.log(`${okRuns === runs ? 'PASS' : 'FAIL'} [${meta.kind}] ${meta.name}  expected ${JSON.stringify(meta.expect)} got ${JSON.stringify(last.got)}  (${okRuns}/${runs} runs, table: ${last.table})`);
  if (okRuns !== runs && process.env.VERBOSE) console.log('   ' + last.log.slice(-15).join('\n   '));
}
console.log(`\n${pass}/${total} scenarios passed`);
