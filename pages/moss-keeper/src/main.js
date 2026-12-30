// Player: paints the backgrounds in slices, then runs the film at 24 frames a second,
// locked to the soundtrack's clock.
import { Film, cutAt } from './film.js';
import { Post } from './post.js';
import { FPS, DURATION } from './timeline.js';
import { scheduleSoundtrack } from './audio.js';

const $ = (id) => document.getElementById(id);
const q = new URLSearchParams(location.search);
const screen = $('screen');
const film = new Film({ celScale: Number(q.get('cel') || 1.5) });
const post = new Post(screen);
let ctx2d = null; if (!post.ok) ctx2d = screen.getContext('2d');
function present(t) { const c = film.renderAt(t); const f = Math.floor(t * FPS + 1e-4); if (post.ok) post.draw(c, f); else ctx2d.drawImage(c, 0, 0); }

let playing = false, started = false, tFilm = 0, lastFrame = -1, muted = false;
let actx = null, track = null, master = null, tBase = 0, stalled = false; // tBase: clock time at film time 0
const now = () => performance.now() / 1000; // the picture runs on the page clock; sound is started in step with it
function startAudio(offset) {
  try {
    if (!actx) { actx = new (window.AudioContext || window.webkitAudioContext)(); master = actx.createGain(); master.connect(actx.destination); }
    if (actx.state === 'suspended') actx.resume();
    if (track) track.stop();
    master.gain.value = muted ? 0 : 1;
    track = scheduleSoundtrack(actx, { when: actx.currentTime + 0.15, offset, destination: master });
  } catch (e) { console.warn('sound unavailable', e); }
  tBase = now() + 0.15 - offset;
}
function stopAudio() { if (track) { try { track.stop(); } catch (e) {} track = null; } }
function play() { if (tFilm >= DURATION - 0.05) tFilm = 0; startAudio(tFilm); playing = true; $('pp').textContent = '❚❚'; }
function pause() { playing = false; stopAudio(); $('pp').textContent = '▶'; }
function seek(t) { tFilm = Math.max(0, Math.min(DURATION - 0.05, t)); lastFrame = -1; if (playing) startAudio(tFilm); }

function loop() {
  requestAnimationFrame(loop);
  const t0 = performance.now();
  if (!started) { // paint before the first run; the first sets are enough to start
    const done = film.paintSome(22);
    const p = film.paintProgress(); $('prog').firstElementChild.style.width = Math.round(p * 100) + '%';
    if ((p >= 0.3 || done) && $('play').disabled) { $('play').disabled = false; $('play').textContent = 'PLAY'; present(4.5); }
    return;
  }
  if (playing && !stalled) {
    const t = now() - tBase;
    if (t >= DURATION) { tFilm = DURATION - 0.05; pause(); $('frame').classList.add('ui'); }
    else if (t >= 0) tFilm = t;
  }
  const waiting = !film.ready(tFilm);
  $('wait').classList.toggle('on', waiting);
  if (waiting) { // the painter has not reached this shot yet: hold the film and paint
    if (playing && !stalled) { stalled = true; stopAudio(); }
    film.paintSome(30, cutAt(tFilm).bg); return;
  }
  if (stalled) { stalled = false; if (playing) startAudio(tFilm); }
  const f = Math.floor(tFilm * FPS + 1e-4);
  if (f !== lastFrame) { lastFrame = f; present(f / FPS + 1e-4); updateBar(); }
  // spend the rest of the frame painting what comes next
  const left = 15 - (performance.now() - t0); if (left > 2) film.paintSome(left);
}
function fmt(s) { s = Math.floor(s); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); }
function updateBar() { $('seek').querySelector('i').style.width = (tFilm / DURATION) * 100 + '%'; $('time').textContent = fmt(tFilm) + ' / ' + fmt(DURATION); }

$('play').addEventListener('click', (e) => { e.stopPropagation(); started = true; $('veil').classList.add('hide'); tFilm = 0; play(); });
$('pp').addEventListener('click', (e) => { e.stopPropagation(); playing ? pause() : play(); });
$('mute').addEventListener('click', (e) => { e.stopPropagation(); muted = !muted; if (master) master.gain.value = muted ? 0 : 1; $('mute').style.opacity = muted ? 0.4 : 1; });
$('fs').addEventListener('click', (e) => { e.stopPropagation(); const d = document, el = $('frame'); try { if (d.fullscreenElement || d.webkitFullscreenElement) (d.exitFullscreen || d.webkitExitFullscreen).call(d); else { const p = (el.requestFullscreen || el.webkitRequestFullscreen).call(el); if (p && p.catch) p.catch(() => {}); } } catch (err) {} });
$('seek').addEventListener('click', (e) => { e.stopPropagation(); const r = $('seek').getBoundingClientRect(); seek(((e.clientX - r.left) / r.width) * DURATION); });
$('bar').addEventListener('click', (e) => e.stopPropagation());
let uiTimer = 0; const showUI = () => { $('frame').classList.add('ui'); clearTimeout(uiTimer); uiTimer = setTimeout(() => { if (playing) $('frame').classList.remove('ui'); }, 2200); };
$('frame').addEventListener('mousemove', showUI); $('frame').addEventListener('touchstart', showUI, { passive: true });
$('frame').addEventListener('click', () => { if (!started) return; playing ? pause() : play(); showUI(); });
addEventListener('keydown', (e) => {
  if (!started) return;
  if (e.key === ' ' || e.key === 'k') { e.preventDefault(); playing ? pause() : play(); }
  else if (e.key === 'ArrowRight') seek(tFilm + 5); else if (e.key === 'ArrowLeft') seek(tFilm - 5);
  else if (e.key === 'm') $('mute').click(); else if (e.key === 'f') $('fs').click();
  showUI();
});
document.addEventListener('visibilitychange', () => { if (document.hidden && playing) pause(); });

// hooks for offline rendering and tests
window.__film = film;
window.__shot = (o) => { film.background(cutAt(o.t)); present(o.t); return true; };
window.__canvas = screen;
window.__ready = true;
if (!q.has('test')) loop();
