import { paintForest } from './world.js';
const W = 1920, H = 1040;
const c = document.createElement('canvas'); c.width = W; c.height = H; document.body.style.margin = '0'; document.body.appendChild(c);
const ctx = c.getContext('2d');
window.__shot = (o = {}) => {
  const t0 = performance.now();
  const L = paintForest({ pos: o.pos || [-6, 2.4, 58], look: o.look || [1, 8.5, 0], fov: o.fov || 27 }, W, H, o);
  console.log('paint ms', Math.round(performance.now() - t0));
  ctx.clearRect(0, 0, W, H); ctx.drawImage(L.back, 0, 0);
  if (o.sun !== 0) ctx.drawImage(L.sun, 0, 0);
  ctx.drawImage(L.front, 0, 0);
  return true;
};
window.__ready = true;
