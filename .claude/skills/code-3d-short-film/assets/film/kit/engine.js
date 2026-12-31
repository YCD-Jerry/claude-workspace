/* ENGINE: camera, lens, lamps. You should not need to edit this file.
   Everything is a pure function of film time t (seconds): any frame can be asked for, in any order. */
import * as THREE from 'three';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
export { THREE };
let FPS = 30, LEN = 1, SHOTS = [], animate = () => {}, fade = () => 1;
const CAPTURE = /capture=1/.test(location.search);
export const V3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), mix = (a, b, k) => a + (b - a) * k;
export const smooth = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
export const pulse = (t, a, b, c, d) => smooth(a, b, t) * (1 - smooth(c, d, t));          // 0 -> 1 over a..b, back to 0 over c..d
export const pop = u => u <= 0 ? 0 : 1 - Math.exp(-9 * u) * Math.cos(17 * u);               // jumps to 1, overshoots, settles: pop(t - start), good for scale
export const beat = (t, bpm) => Math.exp(-7 * (t * bpm / 60 - Math.floor(t * bpm / 60 + 1e-6)));          // 1 on every beat, then falls: pictures that move with the music
export const hash = n => { const s = Math.sin(n * 127.1 + 11.7) * 43758.5453; return s - Math.floor(s); };   // use this, never Math.random()
/* Keyed curve: K([[t, v...], ...])(t) -> number or array. Passes through every key. mono: never overshoots (positions along a path, fov);
   mono = false: keeps its speed through the keys (camera moves). */
export function K(keys, mono = true) {
  const n = keys.length, m = keys[0].length - 1, T = keys.map(k => k[0]), D = [];
  for (let c = 1; c <= m; c++) {
    const v = keys.map(k => k[c]), d = [], g = new Array(n).fill(0);
    for (let i = 0; i < n - 1; i++) d.push((v[i + 1] - v[i]) / (T[i + 1] - T[i]));
    for (let i = 1; i < n - 1; i++) { const a = T[i] - T[i - 1], b = T[i + 1] - T[i]; g[i] = !mono ? (d[i - 1] * b + d[i] * a) / (a + b) : d[i - 1] * d[i] <= 0 ? 0 : 3 * (a + b) / ((2 * b + a) / d[i - 1] + (b + 2 * a) / d[i]); }
    D.push([v, g]);
  }
  return t => { t = clamp(t, T[0], T[n - 1]); let i = 0; while (i < n - 2 && t > T[i + 1]) i++; const h = T[i + 1] - T[i], u = (t - T[i]) / h, u2 = u * u, u3 = u2 * u;
    const r = D.map(([v, g]) => (2 * u3 - 3 * u2 + 1) * v[i] + (u3 - 2 * u2 + u) * h * g[i] + (3 * u2 - 2 * u3) * v[i + 1] + (u3 - u2) * h * g[i + 1]); return m === 1 ? r[0] : r; };
}

export const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: CAPTURE, powerPreference: 'high-performance' });
renderer.setPixelRatio(1); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; renderer.toneMapping = THREE.NoToneMapping; renderer.info.autoReset = false; document.body.append(renderer.domElement);
export const world = new THREE.Scene(), camera = new THREE.PerspectiveCamera();
/* Give the material of anything that moves WITH the camera to actor(): the camera's motion blur then leaves it sharp. */
let actorN = 0;
export const actor = m => {
  if (m.userData.actor) return m; m.userData.actor = 1; const old = m.onBeforeCompile, key = m.customProgramCacheKey.bind(m);
  m.onBeforeCompile = (s, r) => { old?.call(m, s, r); s.fragmentShader = s.fragmentShader.replace('#include <dithering_fragment>', '#include <dithering_fragment>\ngl_FragColor.a=0.;'); };
  const own = old === THREE.Material.prototype.onBeforeCompile ? 'actor' : 'actor' + actorN++; m.customProgramCacheKey = () => own + key(); return m;
};

/* Lamps: register as many as you like, 10 real point lights go to those that matter most near the shot. They fade in and out, so none pops.
   { p: Vector3, color, i: intensity, range, group: index into power[], pri } */
export const LAMPS = [], power = new Array(16).fill(1), pool = [...Array(10)].map(() => { const l = new THREE.PointLight(0xffffff, 0, 1, 1.7); world.add(l); return l; });
function lendLamps(c) {
  const L = LAMPS.map(l => { const e = l.i * (power[l.group ?? 0] ?? 1); return [e * l.range * l.range * (l.pri ?? 1) / (2 + l.p.distanceToSquared(c)), l, e]; }).filter(x => x[2] > 1e-3).sort((a, b) => b[0] - a[0]), cut = L[pool.length]?.[0] ?? 0;
  pool.forEach((q, i) => { const e = L[i]; if (!e) { q.intensity = 0; return; } q.position.copy(e[1].p); q.color.set(e[1].color); q.distance = e[1].range * 2.4; q.intensity = e[2] * (1 - cut / e[0]); });
}

/* Lens: contact shadow -> clean + haze -> depth of field -> soften -> camera motion blur -> bloom -> film */
const HF = { type: THREE.HalfFloatType }, RT = o => new THREE.WebGLRenderTarget(4, 4, { ...HF, depthBuffer: false, ...o });
const rtA = RT({ depthBuffer: true, samples: 4 }), rtO = RT(), rtM = RT(), rtB = RT(), rtN = RT(), rtC = RT(); rtA.depthTexture = new THREE.DepthTexture(4, 4, THREE.UnsignedIntType);
const bloom = new UnrealBloomPass(new THREE.Vector2(4, 4), .4, .5, 1); bloom.renderToScreen = false;
const flat = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), tri = new THREE.BufferGeometry(); tri.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
const LENS = { tD: { value: rtA.depthTexture }, uR: { value: new THREE.Vector2() }, uTan: { value: new THREE.Vector2() }, uN: { value: .05 }, uZ: { value: 400 } };
const LIN = `varying vec2 v; uniform sampler2D tD; uniform vec2 uR,uTan; uniform float uN,uZ;
  float lin(vec2 u){ float d=texture2D(tD,u).r; return 2.*uN*uZ/(uZ+uN-(d*2.-1.)*(uZ-uN)); } vec3 vpos(vec2 u){ float z=lin(u); return vec3((u*2.-1.)*uTan*z,-z); }
  float ign(){ return fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))); } `;
const quad = (f, u = {}) => { const s = new THREE.Scene(), m = new THREE.Mesh(tri, new THREE.ShaderMaterial({ vertexShader: `varying vec2 v; void main(){ v=position.xy*.5+.5; gl_Position=vec4(position.xy,0.,1.); }`, fragmentShader: LIN + f, uniforms: { ...LENS, ...u }, depthTest: false, depthWrite: false })); m.frustumCulled = false; s.add(m); return { s, u }; };
const pAO = quad(`uniform float uRad; void main(){ vec3 P=vpos(v); float z=-P.z; if(z>60.){ gl_FragColor=vec4(1.); return; } vec2 e=1./uR; vec3 l=P-vpos(v-vec2(e.x,0.)),r=vpos(v+vec2(e.x,0.))-P,b=P-vpos(v-vec2(0.,e.y)),t=vpos(v+vec2(0.,e.y))-P; vec3 n=normalize(cross(abs(l.z)<abs(r.z)?l:r,abs(b.z)<abs(t.z)?b:t)); float j=ign(),o=0.; vec2 s=min(uRad/z/uTan*.5,vec2(.18));
  for(int i=0;i<14;i++){ float a=(float(i)+j)*2.39996,q=(float(i)+.5+j*.5)/14.5; vec3 d=vpos(v+vec2(cos(a),sin(a))*q*s)-P; float L=length(d); o+=max(0.,dot(n,d)/(L+1e-4)-.12)*smoothstep(uRad*1.6,uRad*.3,L); } o=1.-o/14.*2.1; gl_FragColor=vec4(o>=0.?min(o,1.):(o<0.?0.:1.)); }`, { uRad: { value: .5 } });
/* One broken pixel (NaN, or a single very bright one) becomes a hard white disc in the depth of field. Clean the picture first. */
const pMix = quad(`uniform sampler2D tC,tO; uniform vec4 uFog; uniform float uAO,uInk,uInkW; uniform vec3 uInkC; void main(){ vec4 c=texture2D(tC,v);
  for(int i=0;i<8;i++){ if(!any(isnan(c))&&!any(isinf(c))) break; float a=float(i)*.7854; c=i==7?vec4(0.,0.,0.,1.):texture2D(tC,v+vec2(cos(a),sin(a))*2./uR); } c=clamp(c,vec4(0.),vec4(200.));
  float l=max(c.r,max(c.g,c.b)); if(l>3.){ vec4 m=vec4(0.); for(int i=0;i<4;i++){ vec4 n=texture2D(tC,v+(i<2?vec2(float(i)*2.-1.,0.):vec2(0.,float(i)*2.-5.))*1.5/uR); if(!any(isnan(n))&&!any(isinf(n))) m=max(m,n); } if(max(m.r,max(m.g,m.b))<l*.18) c.rgb=m.rgb; }
  float z=lin(v),o=0.,w=0.; for(int i=-1;i<=2;i++)for(int j=-1;j<=2;j++){ vec2 q=v+(vec2(i,j)-.5)*1.5/uR; float k=exp(-abs(lin(q)-z)*6./max(1.,z*.4)); o+=texture2D(tO,q).r*k; w+=k; } o=w>0.?o/w:1.; c.rgb*=mix(1.,o,uAO*(1.-smoothstep(.9,2.4,l))); if(z<uZ*.28) c.rgb=mix(c.rgb,uFog.rgb,1.-exp(-max(0.,z-2.)*uFog.a));
  if(uInk>0.){ vec2 e=max(1.,floor(uInkW*uR.y/1080.+.5))/uR; vec3 p=vpos(v),a=vpos(v-vec2(e.x,0.)),b=vpos(v+vec2(e.x,0.)),d=vpos(v-vec2(0.,e.y)),g=vpos(v+vec2(0.,e.y)); float q=max(abs(1./a.z+1./b.z-2./p.z),abs(1./d.z+1./g.z-2./p.z))*z; vec3 n1=normalize(cross(p-a,p-d)+1e-9),n2=normalize(cross(b-p,g-p)+1e-9); float k=max(smoothstep(.012,.03,q),smoothstep(.25,.6,1.-dot(n1,n2))); if(z>uZ*.28) k*=step(min(min(-a.z,-b.z),min(-d.z,-g.z)),uZ*.28); c.rgb=mix(c.rgb,uInkC,k*uInk); } gl_FragColor=c; }`, { tC: { value: rtA.texture }, tO: { value: rtO.texture }, uFog: { value: new THREE.Vector4(.02, .022, .05, .012) }, uAO: { value: .9 }, uInk: { value: 0 }, uInkW: { value: 2 }, uInkC: { value: new THREE.Vector3() } });
const pDof = quad(`uniform sampler2D tC; uniform float uF,uA,uDead; float coc(float z){ float c=z-uF,d=sign(c)*max(0.,abs(c)-uDead); return clamp(d/z*uA*(c<0.?.045:.028),-.0125,.0125); }
  void main(){ float z0=lin(v),c0=coc(z0); vec3 s=min(texture2D(tC,v).rgb,vec3(9.)); float w=1.,mx=.0135,asp=uR.x/uR.y,j=ign(); for(int i=1;i<64;i++){ float r=sqrt((float(i)-.5+j*.6)/64.),a=float(i)*2.39996+j*6.28318; vec2 q=v+vec2(cos(a)/asp,sin(a))*r*mx*1.25; float z=lin(q),c=abs(coc(z)); if(z>z0+uDead*.2+.02) c=min(c,abs(c0)); float k=smoothstep(r*mx-.0009,r*mx+.0009,c); s+=min(texture2D(tC,q).rgb,vec3(9.))*k; w+=k; } gl_FragColor=vec4(s/w,smoothstep(3.,25.,w)); }`, { tC: { value: rtM.texture }, uF: { value: 4 }, uA: { value: .5 }, uDead: { value: .3 } });
const pSoft = quad(`uniform sampler2D t; void main(){ vec4 c=texture2D(t,v); vec3 s=c.rgb*2.; float w=2.; for(int i=0;i<12;i++){ float a=float(i)*2.39996,r=(i<4?1.2:2.6)*uR.y/1080.; vec4 q=texture2D(t,v+vec2(cos(a),sin(a))*r/uR); s+=q.rgb*q.a; w+=q.a; } gl_FragColor=vec4(mix(c.rgb,s/w,c.a),1.); }`, { t: { value: rtB.texture } });
const pMove = quad(`uniform sampler2D t,tA; uniform mat4 uCam,uPrev; uniform float uShut; void main(){ vec4 c0=texture2D(t,v); if(uShut<=0.||texture2D(tA,v).a<.5){ gl_FragColor=c0; return; } vec4 p=uPrev*(uCam*vec4(vpos(v),1.)); vec2 d=(v-(p.xy/p.w*.5+.5))*uShut; float L=length(d*vec2(uR.x/uR.y,1.)); if(p.w<=0.||L<.0006){ gl_FragColor=c0; return; } if(L>.09) d*=.09/L; float j=ign(); vec3 s=c0.rgb; float w=1.;
  for(int i=0;i<14;i++){ vec2 q=v+d*((float(i)+j)/14.-.5); if(q.x<0.||q.x>1.||q.y<0.||q.y>1.) continue; float k=step(.5,texture2D(tA,q).a); s+=texture2D(t,q).rgb*k; w+=k; } gl_FragColor=vec4(s/w,1.); }`, { t: { value: rtN.texture }, tA: { value: rtA.texture }, uCam: { value: new THREE.Matrix4() }, uPrev: { value: new THREE.Matrix4() }, uShut: { value: .5 } });
const pFilm = quad(`uniform sampler2D t; uniform float uT,uFade,uVig,uGrain,uSat,uCon,uFlat; uniform vec3 uGain; vec3 aces(vec3 x){ return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.); } float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
  void main(){ vec2 p=(v-.5)*vec2(uR.x/uR.y,1.); vec3 c=texture2D(t,v).rgb*max(0.,1.-uVig*dot(p,p))*uGain; c=uFlat>.5?clamp(c,0.,1.):aces(c); c=max(mix(vec3(dot(c,vec3(.2126,.7152,.0722))),c,uSat),0.); c=.18*pow(c/.18,vec3(uCon)); c=min(c,1.); c=mix(12.92*c,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c)); c+=(h(gl_FragCoord.xy+fract(uT)*91.)-.5)*uGrain; gl_FragColor=vec4(c*uFade,1.); }`, { t: { value: rtC.texture }, uT: { value: 0 }, uFade: { value: 1 }, uVig: { value: 0 }, uGrain: { value: 0 }, uSat: { value: 1 }, uCon: { value: 1 }, uFlat: { value: 0 }, uGain: { value: new THREE.Vector3() } });
function resize() { const w = innerWidth, h = innerHeight; renderer.setSize(w, h); for (const r of [rtA, rtO, rtM, rtB, rtN, rtC]) r.setSize(w, h); bloom.setSize(w, h); LENS.uR.value.set(w, h); } addEventListener('resize', resize); resize();
const pass = (p, rt) => { renderer.setRenderTarget(rt); renderer.render(p.s, flat); }, camB = new THREE.PerspectiveCamera();
function aim(c, s) { c.fov = s.fov ?? 45; c.aspect = innerWidth / innerHeight; c.near = s.near ?? .06; c.far = s.far ?? 400; c.position.set(...s.pos); c.up.set(...(s.up ?? [0, 1, 0])); c.lookAt(...s.look); if (s.roll) c.rotateZ(s.roll); c.updateProjectionMatrix(); c.updateMatrixWorld(); }
/* The look of the whole film: set it once (Object.assign(look, {...})); any shot may bring its own value of the same name.
   fog [r, g, b, density] | ao contact shadows 0..1, aoRadius in units | bloom glow 0..1 | shutter camera motion blur, 0 none .. .5 film
   exposure | contrast 1 | saturation 1 (0 black and white) | tint [r, g, b] | vignette .45 | grain .018 | tone 'film' soft highlights, 'flat' colours exactly as given (graphics, cartoons)
   ink 0..1 drawn outlines, inkColor [r, g, b], inkWidth in 1/1080 of the height */
export const look = { fog: [.02, .022, .05, .012], ao: .9, aoRadius: .5, bloom: .4, shutter: .5, exposure: .95, contrast: 1, saturation: 1, tint: [1, 1, 1], vignette: .45, grain: .018, tone: 'film', ink: 0, inkColor: [.02, .02, .03], inkWidth: 2 };
export const BEFORE_CAMERA = [];                  // f(t, camera, shot), called when the camera stands: things that follow it or face it
export const BEFORE = [];                         // f(t) called before every frame: kit parts that move by themselves
const shotAt = t => SHOTS.find(s => t >= s.a - 1e-6 && t < s.b - 1e-6) || SHOTS[SHOTS.length - 1];
/* What stands in which shot: { a, b, f, show: [group, ...], bg: 0xffc62e }. An object that is in the show list of any shot is seen only in the shots that list it; bg: one plain colour in place of the sky. */
function stage(S) { for (const o of new Set(SHOTS.flatMap(s => s.show ?? []))) o.visible = !!S.show?.includes(o); if (!SHOTS.some(s => s.bg !== undefined)) return; const sky = world.getObjectByName('sky'); if (sky) sky.visible = S.bg === undefined; world.background = S.bg === undefined ? null : new THREE.Color(S.bg); }
/* One frame of the film: any t, in any order. */
export function filmFrame(t) {
  const S = shotAt(t); stage(S); for (const f of BEFORE) f(t); animate(t); world.updateMatrixWorld(true); const s = S.f(t); aim(camera, s); for (const f of BEFORE_CAMERA) f(t, camera, s); lendLamps(V3(...(s.care ?? s.look)));
  const th = Math.tan(camera.fov * Math.PI / 360); LENS.uN.value = camera.near; LENS.uZ.value = camera.far; LENS.uTan.value.set(th * camera.aspect, th);
  renderer.info.reset(); renderer.setClearColor(world.background?.isColor ? world.background : 0, 1); renderer.setRenderTarget(rtA); renderer.render(world, camera); const g = { ...look, ...s }; for (const k in s) if (s[k] === undefined) g[k] = look[k]; pAO.u.uRad.value = g.aoRadius; pass(pAO, rtO); Object.assign(pMix.u.uInk, { value: g.ink }); pMix.u.uInkW.value = g.inkWidth; pMix.u.uInkC.value.set(...g.inkColor); if (s.fog ?? look.fog) pMix.u.uFog.value.set(...(s.fog ?? look.fog)); pMix.u.uAO.value = s.ao ?? look.ao; pass(pMix, rtM);
  const f = s.focus ?? s.look; pDof.u.uF.value = Array.isArray(f) ? camera.position.distanceTo(V3(...f)) : f; pDof.u.uA.value = s.aperture ?? .45; pDof.u.uDead.value = s.dead ?? pDof.u.uF.value * .1; pass(pDof, rtB); pass(pSoft, rtN);
  const q = t - 1 / FPS; pMove.u.uShut.value = q >= S.a - 1e-6 ? g.shutter : 0; if (pMove.u.uShut.value) { aim(camB, S.f(q)); pMove.u.uCam.value.copy(camera.matrixWorld); pMove.u.uPrev.value.multiplyMatrices(camB.projectionMatrix, camB.matrixWorldInverse); } pass(pMove, rtC);
  bloom.strength = s.bloom ?? look.bloom; bloom.render(renderer, null, rtC, 1 / FPS, false); pFilm.u.uT.value = t; pFilm.u.uVig.value = g.vignette; pFilm.u.uGrain.value = g.grain; pFilm.u.uSat.value = g.saturation; pFilm.u.uCon.value = g.contrast; pFilm.u.uFlat.value = g.tone === 'flat' ? 1 : 0; pFilm.u.uGain.value.set(...g.tint).multiplyScalar(g.tone === 'flat' ? g.exposure / .95 : g.exposure); pFilm.u.uFade.value = fade(t); renderer.setRenderTarget(null); renderer.render(pFilm.s, flat); return renderer.info.render.triangles;
}

/* Start the film. Call it last.
   o: { LEN, FPS, SHOTS: [{ a, b, show: [groups seen only here], bg: plain colour instead of the sky, f(t) -> { pos, look, fov 45, roll, up [0, 1, 0] (needed when looking straight down), focus (point or distance; default: look), aperture .45 (0 all sharp), dead (depth that stays sharp),
        near .06, far 400, care (the point that lamps and shadows serve; default: look), light 0..1, turn (see setSky), and anything out of `look` } }],
        animate(t), hero(t) -> [x, y, z] what the picture is about at t, for the probe (null: nothing in particular), heroSize: its radius (.45), fade(t) 0..1 } */
export function run(o) {
  ({ LEN, SHOTS } = o); FPS = o.FPS ?? 30; animate = o.animate ?? animate; fade = o.fade ?? fade;
  window.film = { LEN, FPS, SHOTS, shotAt, stage, animate: t => { for (const f of BEFORE) f(t); animate(t); }, hero: o.hero ?? (() => null), heroSize: o.heroSize, world, camera, THREE }; window.filmFrame = filmFrame;
  /* any picture from anywhere, for looking at a set or a character: filmView({ t, pos, look, fov, ... }) */
  window.filmView = v => { const old = SHOTS, S = shotAt(v.t ?? 0); stage(S); SHOTS = [{ ...S, show: undefined, a: -1e9, b: 1e9, f: () => v }]; pMove.u.uShut.value = 0; const n = filmFrame(v.t ?? 0); SHOTS = old; return n; };
  if (!CAPTURE) { const t0 = +(new URLSearchParams(location.search).get('t') ?? 0); renderer.setAnimationLoop(n => filmFrame((t0 + n / 1000) % LEN)); }
  window.ready = 1;
}
