/* FX: snow, rain, petals, leaves, dust, steam, ribbons of scent, sparks, confetti, fire, fireworks. All are closed formulas of the film time, so any frame can be asked for in any order.
     import { fall, steam, burst, fireworks, flame } from './kit/fx.js';
     fall('snow', { dry: [{ min: [0, 0, -3], max: [6, 3, 3] }] });              // snow around the camera, none inside the house
     steam([[2, 1, 0]], { size: .4 });                                           // rises for ever
     burst([4, 1, 0], { t: 5.2, kind: 'confetti', n: 600 });                     // at 5.2 s
     fireworks([{ t: 8, at: [20, 14, -10], color: 0xffa040 }]);
   Every function returns { mesh, amount: { value: 1 } }; set amount.value in animate(t) to fade the effect. group: a power group that switches it. */
import { THREE, V3, U, NOISE, mix, hash, smooth, world, power, mulberry, lamp, BEFORE, BEFORE_CAMERA, look } from './core.js';

const POINT = `attribute vec4 aS,aV,aK; uniform float uT,uAmount; uniform float uPow[16]; varying vec2 q; varying vec4 k;
  float h1(float n){ return fract(sin(n*127.1+11.7)*43758.5453); }`;
/* many small squares that look at the camera (or turn in the air); vs sets gl_Position and k, fs sets the colour */
function cloud(n, data, vs, fs, o = {}) {
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.instanceCount = n;
  for (const [name, a] of Object.entries(data)) g.setAttribute(name, new THREE.InstancedBufferAttribute(new Float32Array(a), 4));
  const amount = { value: o.amount ?? 1 }, m = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: { ...U, uAmount: amount, ...(o.uniforms ?? {}) }, transparent: true, depthWrite: false, side: THREE.DoubleSide,
    blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, vertexShader: POINT + vs, fragmentShader: NOISE + `varying vec2 q; varying vec4 k; uniform float uT; ` + fs }));      // colours are premultiplied: alpha 0 adds light, alpha 1 covers
  m.frustumCulled = false; m.renderOrder = o.order ?? 7; m.raycast = () => {}; world.add(m); return { mesh: m, amount };
}
const rgb = c => new THREE.Color(c), pick = (list, u) => rgb(list[Math.min(list.length - 1, Math.floor(u * list.length))]);
const DOT = `void main(){ float d=max(0.,1.-dot(q,q)); gl_FragColor=vec4(k.rgb*k.a*d,k.a*d); }`, FLAKE = `void main(){ if(length(q*vec2(1.,.8))>.8-.25*smoothstep(.2,0.,abs(q.x))*step(0.,q.y)) discard; gl_FragColor=vec4(k.rgb,k.a); }`;

/* ---------- things that fall all around the camera ---------- */
const FALL = {      //      how many, speed, size, sideways drift, turns in the air, colours
  snow: { n: 2600, speed: .8, size: .02, drift: .4, turn: 0, colors: [0x9fb0dc, 0xc4cfee] }, rain: { n: 2600, speed: 11, size: .006, drift: .3, turn: 0, colors: [0x8fa4c8], streak: .16 },
  petals: { n: 260, speed: .42, size: .034, drift: .45, turn: 1, colors: [0xf08aa0, 0xffc4cc] }, leaves: { n: 200, speed: .6, size: .06, drift: .6, turn: 1, colors: [0xb8420e, 0xd98a18, 0x8a2a10] },
  dust: { n: 420, speed: .03, size: .007, drift: .06, turn: 0, colors: [0xffd9a0], glow: 1 }, embers: { n: 160, speed: -.5, size: .012, drift: .4, turn: 0, colors: [0xff7a20, 0xffb050], glow: 6 }, fireflies: { n: 90, speed: .02, size: .022, drift: .25, turn: 0, colors: [0xc8ff60], glow: 5, blink: 1 } };
/* o: kind 'snow' 'rain' 'petals' 'leaves' 'dust' 'embers' 'fireflies'; n, speed (minus = rises), size, drift, turn, colors, glow, blink, streak; box: [x, y, z] size of the cloud around the camera, dry: [{min, max}, ...] boxes where nothing falls (houses), wind: [x, z] units a second, group */
export function fall(kind = 'snow', o = {}) {
  const f = { ...(FALL[kind] ?? fail(kind, FALL)), ...o }, bx = o.box ?? (kind === 'dust' || kind === 'fireflies' ? [12, 5, 12] : [18, 9, 16]), S = [], V = [], C = { value: V3() }, dry = (o.dry ?? []).slice(0, 8);
  for (let i = 0; i < f.n; i++) { S.push(hash(i * 1.37 + 5), hash(i * 2.71 + 1), hash(i * 3.19 + 9), hash(i * 4.77 + 3)); const c = pick(f.colors, hash(i * 7.1)); V.push(c.r, c.g, c.b, hash(i * 9.3)); }
  const F = x => Number(x).toFixed(4), v3 = a => `vec3(${a.map(F)})`, wind = o.wind ?? [.25, 0], hide = dry.map(d => `if(all(greaterThan(p,${v3(d.min)}))&&all(lessThan(p,${v3(d.max)}))) a=0.;`).join(' ');
  const r = cloud(f.n, { aS: S, aV: V }, `uniform vec3 uC; void main(){ q=position.xy; vec3 B=${v3(bx)}; float w=aS.w; vec3 p=aS.xyz*B+vec3(uT*${F(wind[0])}*(.5+w)+sin(uT*(.7+aS.x)+aS.y*40.)*${F(f.drift)},-uT*${F(f.speed)}*(.7+.6*w),uT*${F(wind[1])}*(.5+w)+cos(uT*(.6+aS.z)+aS.x*30.)*${F(f.drift)});
      p=mod(p-uC+B*.5,B)-B*.5+uC; float a=smoothstep(.5,.42,max(max(abs(p.x-uC.x)/B.x,abs(p.z-uC.z)/B.z),abs(p.y-uC.y)/B.y)); ${hide} if(p.y<.02) a=0.; float s=${F(f.size)}*(.6+.8*w); vec4 v=viewMatrix*vec4(p,1.); a*=smoothstep(.25,1.1,-v.z)*uAmount*uPow[${o.group ?? 0}]; ${f.blink ? 'a*=pow(.5+.5*sin(uT*(1.5+aS.x*2.)+aS.y*40.),4.);' : ''}
      ${f.turn ? `float m=uT*(1.+2.*w)+aS.x*40.,b=uT*1.7*w+aS.z*20.; vec3 X=vec3(cos(m),sin(m)*.5,sin(m)*.8),Y=normalize(vec3(-sin(b)*.6,cos(b),.5)); p+=(X*q.x+Y*q.y)*s*smoothstep(.4,1.4,-v.z); k=vec4(aV.rgb*(.4+.5*abs(X.x)),step(.3,a)); v=viewMatrix*vec4(p,1.);` : f.streak ? `v.xy+=vec2(q.x*s,q.y*${F(f.streak)}); k=vec4(aV.rgb,a*.35);` : `v.xy+=q*s; k=vec4(aV.rgb*${F(f.glow ?? .8)},a*.85);`} gl_Position=a>.004?projectionMatrix*v:vec4(2.,2.,2.,1.); }`,
    f.turn ? FLAKE : f.glow ? `void main(){ float d=max(0.,1.-dot(q,q)); gl_FragColor=vec4(k.rgb*k.a*d*d,0.); }` : DOT, { uniforms: { uC: C }, order: 6 }); BEFORE_CAMERA.push((t, c) => C.value.copy(c.position)); return r;
}
const fail = (k, list) => { throw new Error(`there is no "${k}"; there are: ${Object.keys(list).join(', ')}`); };

/* ---------- steam, smoke, breath, chimney ---------- points: [[x, y, z], ...]; o: { size: .4 (.1 for a cup), rise: 1.4, n: 9 puffs each, color, gain: thickness .16 (.06 a hint, .3 a chimney; near a face stay under .1), speed, wind: [x, z], group } */
export function steam(points, o = {}) {
  const n = o.n ?? 9, P = [], A = [], C = [], c = rgb(o.color ?? 0xffe2c4), W = o.wind ?? [0, 0]; for (const [i, p] of points.entries()) for (let k = 0; k < n; k++) { P.push(...p, o.size ?? .4); A.push(k / n, hash(i * 31 + k * 3.1), o.rise ?? 1.4, 0); C.push(c.r, c.g, c.b, o.gain ?? .16); }
  return cloud(points.length * n, { aS: P, aV: A, aK: C }, `varying float s; void main(){ float u=fract(uT*${(o.speed ?? 1).toFixed(3)}*.4/max(.4,aV.z)+aV.x+aV.y*.1); q=position.xy; s=aV.y*40.; vec3 p=aS.xyz+vec3(sin(u*5.+aV.y*30.)*.22*aS.w,aV.z*u,cos(u*4.+aV.y*20.)*.22*aS.w)+vec3(${W[0].toFixed(3)},0.,${W[1].toFixed(3)})*u*u; vec4 v=viewMatrix*vec4(p,1.); v.xy+=q*aS.w*mix(.28,1.,u); k=vec4(aK.rgb,aK.a*smoothstep(0.,.18,u)*(1.-u)*(1.-u)*1.6*smoothstep(.35,1.6,-v.z)*uAmount*mix(.35,1.,uPow[${o.group ?? 0}])); gl_Position=projectionMatrix*v; }`,
    `varying float s; void main(){ float d=1.-dot(q,q); if(d<0.) discard; float n=fb(vec3(q*1.5,s+uT*.25)),a=clamp(k.a*d*smoothstep(.25,.75,n+d*.25)*2.4,0.,1.); gl_FragColor=vec4(k.rgb*.62*a,a); }`, { order: 5 });
}

/* ---------- a scent, a melody, magic, a breath of wind ---------- soft ribbons of light that swim along a path: [[x, y, z], ...]
   o: { color, width, n ribbons, wave how far they swing, speed, t: when it starts to grow, dur: how long it takes to reach the end, group }.  A smell of bread: ribbon([[2, 1, 0], [0, 1.5, .4], [-3, 1, 0]], { t: 1, dur: 2 }) */
export function ribbon(path, o = {}) {
  const N = 200, n = o.n ?? 3, w = o.width ?? .08, c0 = rgb(o.color ?? 0xffcf80), curve = new THREE.CatmullRomCurve3(path.map(p => V3(...p)), false, 'centripetal'), P = [], Q = [], I = [], k = [], G = curve.getLength(), amount = { value: o.amount ?? 1 };
  for (let j = 0; j < n; j++) for (let i = 0; i <= N; i++) { const p = curve.getPointAt(i / N); for (const s of [-1, 1]) { P.push(p.x, p.y, p.z); Q.push(i / N, s); k.push(j * 2.1, 1 - .25 * (j % 3)); } if (i < N) { const a = 2 * (j * (N + 1) + i); I.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(Q, 2)); g.setAttribute('aR', new THREE.Float32BufferAttribute(k, 2)); g.setIndex(I); const f = x => Number(x).toFixed(4);
  const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: { ...U, uAmount: amount, uC: { value: c0 } }, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
    vertexShader: `attribute vec2 aR; varying vec2 q; varying vec3 r; uniform float uT; void main(){ q=uv; float s=uv.x*${f(G)},a=s*2.6-uT*${f(2.6 * (o.speed ?? 1))}+aR.x; vec3 p=position+vec3(0.,sin(a),cos(a*.8+aR.x))*${f(o.wave ?? .12)}; p.y+=uv.y*${f(w)}*aR.y*(.6+.4*sin(a*.7+1.)); p.z+=uv.y*${f(w * .3)}; vec4 v=viewMatrix*vec4(p,1.); r=vec3(aR.x,s,smoothstep(.5,1.8,-v.z)); gl_Position=projectionMatrix*v; }`,
    fragmentShader: `varying vec2 q; varying vec3 r; uniform float uT,uAmount,uPow[16]; uniform vec3 uC; void main(){ float e=1.-q.y*q.y,l=.45+.55*sin(r.y*1.5-uT*2.4+r.x),g=${o.t === undefined ? '1.' : `smoothstep(0.,.12,(uT-${f(o.t)})/${f(o.dur ?? 1.5)}*1.12-q.x)`},a=e*e*max(0.,l)*smoothstep(0.,.05,q.x)*smoothstep(1.,.94,q.x)*g*r.z*uAmount*uPow[${o.group ?? 0}]; gl_FragColor=vec4(uC*a*.95,a*.6); }` }));
  m.frustumCulled = false; m.renderOrder = 6; m.raycast = () => {}; world.add(m); return { mesh: m, amount };
}

/* ---------- something bursts, once ---------- at: [x, y, z] or f(u 0..1) -> [x, y, z] when it runs along a line (a fuse, a string of crackers).
   o: { t: start, dur: how long it goes on, kind: 'sparks' | 'confetti' | 'paper' | 'dust' | 'water', n, speed, up, size, colors, floor: height where paper comes to rest, light: false, flat: true (pure colours; by itself when look.tone is 'flat') } */
const BURST = { sparks: { n: 500, speed: 4, up: 1, size: .014, life: .55, colors: [0xffc060, 0xff7a20] }, confetti: { n: 700, speed: 4.5, up: 3, size: .035, colors: [0xe8281c, 0xffb727, 0x2a8fd0, 0x3cae5a, 0xf4f0e4] },
  paper: { n: 900, speed: 5, up: 2, size: .035, colors: [0xa01010, 0xc81a10, 0xd8961e] }, dust: { n: 60, speed: 1.1, up: .35, size: .22, life: 1.3, colors: [0xa8a29a] }, water: { n: 260, speed: 2.6, up: 2.4, size: .016, life: .9, colors: [0x9fc4e8] } };
export function burst(at, o = {}) {
  const kind = o.kind ?? 'sparks', f = { ...(BURST[kind] ?? fail(kind, BURST)), ...o }, t0 = o.t ?? 0, dur = o.dur ?? .05, r = mulberry(Math.round(t0 * 997) + f.n), S = [], V = [], C = [], paper = kind === 'confetti' || kind === 'paper';
  for (let i = 0; i < f.n; i++) { const u = r(), p = typeof at === 'function' ? at(u) : at, a = r() * 6.2832, z = r() * 2 - 1, w = Math.sqrt(1 - z * z), s = f.speed * (.25 + .75 * r()), c = pick(f.colors, r()), j = () => (r() - .5) * .08; S.push(p[0] + j(), p[1] + j(), p[2] + j(), t0 + u * dur); V.push(Math.cos(a) * w * s, z * s * .8 + f.up, Math.sin(a) * w * s, r()); C.push(c.r, c.g, c.b, f.size * (.6 + .8 * r())); }
  const life = (paper ? 99 : f.life).toFixed(3), floor = (o.floor ?? 0).toFixed(3);
  const e = cloud(f.n, { aS: S, aV: V, aK: C }, `void main(){ float t=uT-aS.w,L=${life}*(.5+.5*aV.w),s=aK.a; q=position.xy; if(t<0.||t>L||uAmount<=0.){ gl_Position=vec4(2.,2.,2.,1.); return; } float f=t/L,d=${paper ? '2.6' : kind === 'dust' ? '2.2' : kind === 'water' ? '.5' : '3.5'}; vec3 p=aS.xyz+aV.xyz*(1.-exp(-d*t))/d;
    ${paper ? `float T=uT*(3.+5.*aV.w)+aV.w*90.; p.y-=(.9+.5*aV.w)*(t-(1.-exp(-d*t))/d); p.xz+=vec2(sin(t*3.+aV.w*30.),cos(t*2.6+aV.w*50.))*.14*min(1.,t); float g=${floor}+.012+.02*aV.w; bool down=p.y<g; if(down){ p.y=g; T=aV.w*9.; } vec3 up=down?normalize(vec3(sin(T)*.2,1.,cos(T)*.2)):normalize(vec3(sin(T),cos(T*.83),cos(T*1.1))),a=normalize(cross(up,vec3(.3,.1,1.))),b=cross(a,up); p+=(a*q.x+b*q.y*.7)*s*smoothstep(.7,1.6,distance(p,cameraPosition)); k=vec4(aK.rgb*${o.flat ?? look.tone === 'flat' ? '1.' : '(.3+.6*abs(up.y))'},1.); gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);`
      : kind === 'dust' ? `vec4 v=viewMatrix*vec4(p,1.); v.xy+=q*s*(.5+1.4*f); k=vec4(aK.rgb*.5,.2*(1.-f)*(1.-f)); gl_Position=projectionMatrix*v;`
      : `p.y-=${kind === 'water' ? '4.9' : '2.5'}*t*t; p.y=max(p.y,${floor}+s); vec4 v=viewMatrix*vec4(p,1.); vec2 w=(viewMatrix*vec4(aV.xyz*exp(-d*t)-vec3(0.,5.*t,0.),0.)).xy; float l=length(w); w=l>.01?w/l:vec2(1.,0.); v.xy+=w*q.x*(s+min(l*.022,.16))+vec2(-w.y,w.x)*q.y*s; k=${kind === 'water' ? 'vec4(aK.rgb,.5*(1.-f))' : 'vec4(aK.rgb*mix(9.,3.,f)*(1.-f)*(1.-f),0.)'}; gl_Position=projectionMatrix*v;`} }`,
    paper ? `void main(){ gl_FragColor=k; }` : kind === 'sparks' ? `void main(){ float d=max(0.,1.-dot(q,q)); gl_FragColor=vec4(k.rgb*d*d,0.); }` : DOT, { order: 7 });
  if (kind === 'sparks' && o.light !== false) { const p0 = typeof at === 'function' ? at(.5) : at, l = lamp(...p0, { color: 0xffb060, i: 0, range: 5, pri: 6 }); BEFORE.push(t => { const u = t - t0; if (typeof at === 'function') l.p.set(...at(Math.min(1, Math.max(0, u / dur)))); l.i = u < 0 || u > dur + .35 ? 0 : (o.lightPower ?? 5) * (.4 + .9 * hash(Math.floor(t * 30))) * (1 - smooth(dur, dur + .35, u)); }); }
  return e;
}

/* ---------- a flame with its light ---------- at: [x, y, z]; o: { size height, color, light strength, range, group } */
export function flame(at, o = {}) {
  const s = o.size ?? .12, G = o.group ?? 0, c = rgb(o.color ?? 0xff8a2a), l = lamp(at[0], at[1] + s * .7, at[2], { color: 0xffa050, i: 0, range: o.range ?? 3.2, group: G, pri: 1.5 }), sd = hash(at[0] * 3.1 + at[2] * 7.7) * 50;
  const e = cloud(1, { aS: [...at, s], aK: [c.r, c.g, c.b, 1] }, `void main(){ q=position.xy; vec4 v=viewMatrix*vec4(aS.xyz+vec3(0.,aS.w*.95,0.),1.); v.xy+=q*vec2(.62,1.1)*aS.w; k=vec4(aK.rgb,uAmount*uPow[${G}]); gl_Position=projectionMatrix*v; }`,
    `void main(){ float y=q.y*.5+.5,n=(n3(vec3(q.x*2.,y*2.6-uT*3.4,${sd.toFixed(2)}))-.5)*.75*y; float w=.62*pow(max(0.,1.-y),.55)*smoothstep(-.02,.22,y),d=abs(q.x+n)/max(.02,w),b=smoothstep(1.,.35,d)*smoothstep(1.,.8,y+n*.3); vec3 c=mix(k.rgb,vec3(1.,.86,.5),smoothstep(.9,.1,d)*(1.-y*.7))*(1.2+2.4*b); float halo=exp(-dot(q*vec2(1.6,1.),q*vec2(1.6,1.))*4.)*.22*smoothstep(1.,.6,max(abs(q.x),abs(q.y))); gl_FragColor=vec4((c*b+k.rgb*halo)*k.a,0.); }`, { order: 7 });
  BEFORE.push(t => { l.i = (o.light ?? 2.4) * e.amount.value * (.86 + .1 * Math.sin(t * 11 + sd) * Math.sin(t * 7.3 + sd * 2) + .06 * Math.sin(t * 23 + sd)); }); e.lamp = l; return e;
}

/* ---------- fireworks ---------- list: [{ t: when it opens, at: [x, y, z], color, color2, size radius, kind: 'peony' | 'willow' | 'ring' | 'heart', from: [x, y, z] where the rocket starts }] ; each lights the scene */
export function fireworks(list, o = {}) {
  const S = [], V = [], C = [], n = o.n ?? 420, all = [];
  list.forEach((b, j) => { const r = mulberry(j * 77 + 5), c1 = rgb(b.color ?? [0xffa040, 0xff4a4a, 0x60c8ff, 0xffe080, 0xb080ff][j % 5]), c2 = rgb(b.color2 ?? 0xffe6b0), R = b.size ?? 5, kd = b.kind ?? 'peony';
    for (let i = 0; i < n; i++) { let z = 1 - 2 * (i + .5) / n, w = Math.sqrt(1 - z * z), a = i * 2.39996, d = [Math.cos(a) * w, z, Math.sin(a) * w], s = R * (.86 + .22 * r()); if (kd === 'ring') { a = i / n * 6.2832; d = [Math.cos(a), Math.sin(a) * .35, Math.sin(a)]; } if (kd === 'heart') { a = i / n * 6.2832; d = [.95 * Math.sin(a) ** 3, .82 * (.8125 * Math.cos(a) - .3125 * Math.cos(2 * a) - .125 * Math.cos(3 * a) - .0625 * Math.cos(4 * a)), 0]; s = R; } const c = r() < .25 ? c2 : c1;
      S.push(...b.at, b.t + r() * .03); V.push(d[0] * s, d[1] * s, d[2] * s, (kd === 'willow' ? 2.9 : 1.7) * (.75 + .5 * r())); C.push(c.r, c.g, c.b, kd === 'willow' ? 1 : 0); }
    const f = b.from ?? [b.at[0], 0, b.at[2]]; for (let i = 0; i < 40; i++) { const u = i / 40; S.push(mix(f[0], b.at[0], u), mix(f[1], b.at[1], u) - (1 - u) * 0, mix(f[2], b.at[2], u), b.t - 1.1 * Math.pow(1 - u, 1.6)); V.push((r() - .5) * .3, -.4, (r() - .5) * .3, .5); C.push(1, .7, .35, 0); }
    const l = lamp(...b.at, { color: c1, i: 0, range: 0, pri: 0 }), flash = new THREE.PointLight(c1, 0, 60, 1.2); flash.position.set(...b.at); if (j < 2) world.add(flash); all.push([b, flash, c1]); });
  const F = all.slice(0, 2).map(x => x[1]);      // two real lights follow the two latest bursts
  BEFORE.push(t => { const on = all.filter(([b]) => t >= b.t && t < b.t + 1.8).sort((x, y) => y[0].t - x[0].t); F.forEach((l, i) => { const e = on[i]; if (!e) { l.intensity = 0; return; } l.position.set(...e[0].at); l.color.copy(e[2]); l.intensity = (o.light ?? 26) * smooth(0, .05, t - e[0].t) * Math.exp(-(t - e[0].t) * 2.4) * e_.amount.value; }); });
  const e_ = cloud(S.length / 4, { aS: S, aV: V, aK: C }, `void main(){ float t=uT-aS.w,f=t/aV.w; q=position.xy; if(t<0.||f>1.){ gl_Position=vec4(2.,2.,2.,1.); return; } float d=aK.a>.5?1.5:2.6; vec3 v0=aV.xyz*d; vec3 p=aS.xyz+v0*(1.-exp(-d*t))/d-vec3(0.,(aK.a>.5?.9:.55)*t*t,0.); vec4 v=viewMatrix*vec4(p,1.); vec3 u=v0*exp(-d*t)-vec3(0.,1.4*t,0.); vec2 w=(viewMatrix*vec4(u,0.)).xy; float l=length(w); w=l>.01?w/l:vec2(1.,0.); float s=max(.045,-v.z*.0022); v.xy+=w*q.x*(s+min(l*(aK.a>.5?.16:.07),2.2))+vec2(-w.y,w.x)*q.y*s; float tw=f>.55?.45+.55*step(.5,h1(aV.x*3.1+floor(uT*24.))):1.; k=vec4(mix(vec3(1.,.95,.85),aK.rgb,smoothstep(0.,.22,f))*mix(6.,2.4,smoothstep(0.,.3,f))*mix(.15,1.,smoothstep(0.,.14,f))*(aK.a>.5?mix(.3,1.,smoothstep(.1,.45,f)):1.)*pow(1.-f,1.4)*tw*uAmount,0.); gl_Position=projectionMatrix*v; }`,
    `void main(){ float d=max(0.,1.-dot(q,q)); gl_FragColor=vec4(k.rgb*d*d,0.); }`, { order: 3 }); return e_;
}
