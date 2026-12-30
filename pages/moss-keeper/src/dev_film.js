import { Film } from './film.js';
const film = new Film({ celScale: 1 });
document.body.style.margin = '0'; document.body.style.background = '#000'; document.body.appendChild(film.canvas);
window.__canvas = film.canvas;
window.__shot = (o) => { const t0 = performance.now(); film.renderAt(o.t); console.log('t', o.t, 'ms', Math.round(performance.now() - t0)); return true; };
window.__ready = true;
import * as THREE from 'three';
import { POSES } from './robot.js';
window.__where = (pose = 'kneel') => {
  const R = film.robot; R.setPose(POSES[pose]); R.root.updateMatrixWorld(true); const o = {};
  for (const k of ['head', 'heart', 'shoulderL', 'shoulderR', 'wristL', 'wristR', 'eyeL', 'footL', 'footR', 'kneeR', 'kneeL', 'engineL', 'chest']) { const v = new THREE.Vector3(); R.j[k].getWorldPosition(v); o[k] = v.toArray().map((x) => +x.toFixed(2)); }
  const f = new THREE.Vector3(0, 0, 1).transformDirection(R.j.head.matrixWorld); o.headFwd = f.toArray().map((x) => +x.toFixed(2));
  film.lastCelKey = ''; return o;
};
