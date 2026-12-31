/* LOAD: open assets made by others (see references/open-assets.md for where to get them, and keep CREDITS.md). All paths are relative to film.html. */
import { THREE, world, BEFORE, actor } from './core.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';

/* const car = await loadModel('assets/car.glb', { size: 1.2, at: [3, 0, 1], ry: 1.2 })
   size: height in units (the model is scaled to it and stands on the ground). o.moves: true for things that move with the camera (keeps them sharp).
   Animated models: car.play('Walk', t => t * 1.1)   the time of the clip as a function of film time, so any frame can still be asked for in any order.
   car.copy({ at, ry, size }) puts another one down. */
export async function loadModel(url, o = {}) {
  const g = await new GLTFLoader().loadAsync(url);
  const make = q => {
    const root = new THREE.Group(), m = SkeletonUtils.clone(g.scene), box = new THREE.Box3().setFromObject(m), s = (q.size ?? 1) / Math.max(1e-6, box.max.y - box.min.y);
    m.scale.multiplyScalar(s); m.position.set(-(box.min.x + box.max.x) / 2 * s + m.position.x * s, -box.min.y * s + m.position.y * s, -(box.min.z + box.max.z) / 2 * s + m.position.z * s); root.add(m); root.position.set(...(q.at ?? [0, 0, 0])); root.rotation.y = q.ry ?? 0;
    m.traverse(x => { if (!x.isMesh) return; x.castShadow = x.receiveShadow = true; x.frustumCulled = !x.isSkinnedMesh; if (q.moves) x.material = Array.isArray(x.material) ? x.material.map(y => actor(y.clone())) : actor(x.material.clone()); });
    (q.parent ?? world).add(root); const mix = new THREE.AnimationMixer(m);
    return { group: root, model: m, clips: g.animations.map(c => c.name), copy: n => make({ ...o, ...n }),
      play(name, time = t => t) { const c = g.animations.find(c => c.name === name) ?? g.animations.find(c => c.name.toLowerCase().includes(String(name).toLowerCase())); if (!c) throw new Error(`no clip "${name}" in ${url}; there are: ${g.animations.map(c => c.name).join(', ')}`); mix.stopAllAction(); mix.clipAction(c).play(); BEFORE.push(t => mix.setTime(((time(t) % c.duration) + c.duration) % c.duration)); return this; } };
  };
  return make(o);
}
/* A photographed sky or room as the light of the scene: await loadLight('assets/room.hdr', { show: false, strength: .6 }) */
export async function loadLight(url, o = {}) { const t = await new RGBELoader().loadAsync(url); t.mapping = THREE.EquirectangularReflectionMapping; world.environment = t; world.environmentIntensity = o.strength ?? .6; if (o.turn) world.environmentRotation.y = o.turn; if (o.show) { world.background = t; world.backgroundIntensity = o.strength ?? .6; if (o.turn) world.backgroundRotation.y = o.turn; const s = world.getObjectByName('sky'); if (s) s.visible = false; } return t; }
/* A photographed surface. files: { map, normalMap, roughnessMap, aoMap ... } or a folder of ambientCG / Poly Haven names. repeat: tiles per uv unit. */
export async function loadSurface(files, o = {}) { const m = new THREE.MeshStandardMaterial({ roughness: 1, ...(o.mat ?? {}) }), L = new THREE.TextureLoader(); for (const [k, u] of Object.entries(files)) { const t = await L.loadAsync(u); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.setScalar(o.repeat ?? 1); t.anisotropy = 8; if (k === 'map') t.colorSpace = THREE.SRGBColorSpace; m[k] = t; } return m; }
