/* Seitentests für den Adventskalender (simulierter Browser, kein echter Handytest).
   Start:  cd tools/test && npm install && node run_tests.js
   Die Tests bauen die Seite mit tools/make_single_file.py und prüfen Türchen, Zeitlogik,
   Antwortabgabe und die Sperre für Autor-Teams. */
const { JSDOM, VirtualConsole } = require('jsdom');
const { spawnSync } = require('child_process');
const fs = require('fs'), os = require('os'), path = require('path');
const root = path.resolve(__dirname, '..', '..');
const py = process.platform === 'win32' ? 'python' : 'python3';
const sleep = ms => new Promise(r => setTimeout(r, ms));
let failed = 0;
function check(name, ok, extra) { console.log((ok ? 'PASS ' : 'FAIL ') + name + (ok ? '' : '  -> ' + (extra || ''))); if (!ok) failed++; }

function build(args, out) {
  const r = spawnSync(py, [path.join(root, 'tools', 'make_single_file.py'), ...args, '--out', out], { encoding: 'utf8' });
  if (r.status !== 0) { console.error(r.stderr || r.stdout); process.exit(2); }
}
function load(html, opts = {}) {
  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', e => errors.push(String(e.stack || e).split('\n')[0]));
  const dom = new JSDOM(html, {
    runScripts: 'dangerously', pretendToBeVisual: true, url: 'https://test.local/', virtualConsole: vc,
    beforeParse(w) {
      const noop = () => {};
      w.HTMLCanvasElement.prototype.getContext = () => new Proxy({}, { get: () => noop, set: () => true });
      w.matchMedia = () => ({ matches: false, addListener: noop });
      if (opts.now) {
        const Real = w.Date, fixed = new Real(opts.now).getTime(), start = Real.now();
        class FD extends Real { constructor(...a) { if (a.length === 0) super(fixed + (Real.now() - start)); else super(...a); } static now() { return fixed + (Real.now() - start); } }
        w.Date = FD;
      }
      w.fetch = opts.fetch || (() => Promise.reject(new Error('no fetch')));
      w.scrollTo = noop;
    }
  });
  return { w: dom.window, d: dom.window.document, errors };
}
const closeCard = t => { t.d.getElementById('overlay').hidden = true; t.w.busy = false; };

(async () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'advent-'));
  const prev = path.join(tmp, 'preview.html'), live = path.join(tmp, 'live.html');
  build(['--all', '--preview'], prev);
  build([], live);

  // 1) Vorschau mit allen Fragen
  let t = load(fs.readFileSync(prev, 'utf8')); await sleep(300);
  check('Vorschau lädt ohne Fehler', t.errors.length === 0, t.errors.join('; '));
  check('24 Türchen, alle offen in der Vorschau', t.d.querySelectorAll('.door').length === 24 && t.d.querySelectorAll('.door.ready').length === 24);
  check('4 Teams im Punktestand', t.d.querySelectorAll('.teams li').length === 4);
  let withQuestion = 0;
  for (let d = 1; d <= 24; d++) {
    closeCard(t);
    t.d.querySelectorAll('.door')[d - 1].click(); await sleep(700);
    const title = t.d.querySelector('#sheet h2')?.textContent;
    check('Türchen ' + d + ' öffnet die Karte', title === 'Tag ' + d, title);
    if (t.d.querySelector('.answer .btn')) withQuestion++;
  }
  check('mindestens 16 Türchen mit Antwortfeld', withQuestion >= 16, 'gefunden: ' + withQuestion);
  t.w.close();

  // 2) Livebetrieb am 2. Dezember (Gerätezeit): Sperre, Abgabe
  const calls = [];
  const html = fs.readFileSync(live, 'utf8').replace(/var SUBMIT_URL = "[^"]*";/, 'var SUBMIT_URL = "https://example.test/exec";')
    .replace(/var SOLUTIONS = \{[\s\S]*?\n\};/, 'var SOLUTIONS = {};');  // simuliert den 2.12.: noch keine Lösungen
  t = load(html, { now: '2026-12-02T10:00:00', fetch: (u, o) => { calls.push(JSON.parse(o.body)); return Promise.resolve({ json: () => Promise.resolve({ ok: true }) }); } });
  await sleep(300);
  check('Livebetrieb lädt ohne Fehler', t.errors.length === 0, t.errors.join('; '));
  check('am 2. Dezember sind genau 2 Türchen offen', t.d.querySelectorAll('.door.ready').length === 2);
  t.d.querySelectorAll('.door')[5].click(); await sleep(100);
  check('Türchen 6 ist am 2. Dezember gesperrt', /Noch nicht/.test(t.d.getElementById('toast').textContent));
  t.d.querySelectorAll('.door')[1].click(); await sleep(900);
  const sel = t.d.querySelector('.answer select');
  check('Teamauswahl mit 4 Teams', sel && sel.options.length === 5);
  sel.value = 'Team Filibuster'; sel.dispatchEvent(new t.w.Event('change')); await sleep(50);
  const input = t.d.querySelector('.answer input[type=text], .answer textarea');
  if (input) input.value = '2,4';
  else { const r = t.d.querySelector('.choices input'); if (r) { r.checked = true; r.dispatchEvent(new t.w.Event('change')); } }
  t.d.querySelector('.answer .btn').click(); await sleep(300);
  check('Antwort wird gesendet', calls.length === 1 && calls[0].team === 'Team Filibuster' && calls[0].day === 2 && calls[0].localDate === '2026-12-02', JSON.stringify(calls));
  check('keine Personenangabe in der Abgabe', calls[0] && !('person' in calls[0]));
  closeCard(t);
  t.d.querySelectorAll('.door')[0].click(); await sleep(900);
  check('Abgabe für gestern ist geschlossen', /nur am Tag selbst/.test(t.d.querySelector('.answer .status-line')?.textContent || ''));
  t.w.close();

  // 3) Autor-Team darf nicht mitraten
  // nach den echten Fragen setzen, damit eine echte Tag-10-Frage die Testfrage nicht überschreibt
  const html2 = fs.readFileSync(live, 'utf8').replace('var SOLUTIONS = ', 'QUESTIONS["10"] = {"de":"Teamfrage?","en":"Team question?","input":"text","author":"Team Windschatten"};\nvar SOLUTIONS = ');
  t = load(html2, { now: '2026-12-10T09:00:00' }); await sleep(300);
  if (t.w.SOLUTIONS) delete t.w.SOLUTIONS['10']; // echte Auflösung von Tag 10 stört hier
  t.w.localStorage.setItem('advent-team', 'Team Windschatten');
  t.d.querySelectorAll('.door')[9].click(); await sleep(900);
  check('Autor-Team sieht keine Abgabe', /von eurem Team/.test(t.d.querySelector('.answer .status-line')?.textContent || '') && !t.d.querySelector('.answer .btn'));
  t.w.close();

  console.log(failed ? '\n' + failed + ' Test(s) fehlgeschlagen.' : '\nAlle Tests bestanden.');
  process.exit(failed ? 1 : 0);
})();
