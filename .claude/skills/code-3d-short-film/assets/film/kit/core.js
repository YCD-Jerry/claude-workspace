/* CORE: build things out of code. One material paints wood, plaster, stone, tiles, snow, cloth, glass, light ... so a whole set is a few draw calls.
     const B = new Builder();
     B.add(softBox(1, .1, .6), M4(0, .75, 0), { t: T.WOOD, c: 0x7a4a26 });       // geometry, matrix, surface
     B.mesh();                                                                      // one mesh in the world
   Choose the scale so that the main thing is about 1 unit high: a watch, a person, a planet. x, z on the ground, y up. */
import { THREE, V3, clamp, mix, smooth, hash, world, renderer, camera, LAMPS, power, BEFORE, BEFORE_CAMERA, actor, look } from './engine.js';
export * from './engine.js';
export const PI = Math.PI, TAU = PI * 2, DEG = PI / 180;
/* random numbers that are the same in every run: const r = mulberry(7); r() */
export function mulberry(a) {
  return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
}
const cellHash = (x, y, z) => { let h = Math.imul(x, 73856093) ^ Math.imul(y, 19349663) ^ Math.imul(z, 83492791);
  h = Math.imul(h ^ h >>> 13, 1274126177); return ((h ^ h >>> 16) >>> 0) / 4294967296; };
/* smooth noise 0..1 */
export function noise(x, y, z) {
  const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z); let u = x - i, v = y - j, w = z - k;
  u *= u * (3 - 2 * u); v *= v * (3 - 2 * v); w *= w * (3 - 2 * w); let r = 0;
  for (let c = 0; c < 8; c++) { const a = c & 1, b = c >> 1 & 1, d = c >> 2;
    r += cellHash(i + a, j + b, k + d) * (a ? u : 1 - u) * (b ? v : 1 - v) * (d ? w : 1 - w); }
  return r;
}
const _e = new THREE.Euler(), _q = new THREE.Quaternion();
/* position, rotation (radians), scale */
export const M4 = (x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0, sx = 1, sy = sx, sz = sx) =>
  new THREE.Matrix4().compose(V3(x, y, z), _q.setFromEuler(_e.set(rx, ry, rz)), V3(sx, sy, sz));

/* ---------- surfaces ----------
   { t: type, c: colour, z: roughness 0..1, w: metal (PLAIN) or strength of the light (WINDOW, LIGHT, LANTERN), id: power group 0..15 }
   PLAIN is slightly uneven, like paint by hand. Perfectly clean (studio, graphics): B.mesh({ mat: std(0xffffff, .8, 0, { vertexColors: true }) }) or a mesh with std().
   Patterns are in the local units of the piece: a brick is .2 x .1, a cobble about .13. */
export const T = { PLAIN: 0, PAINT: 1, WOOD: 1, PLASTER: 2, STONE: 3, TILE: 4, SNOW: 5, WINDOW: 6, BARK: 7, PETAL: 8, ICE: 9, LIGHT: 10, GROUND: 11, TEXT: 12, LANTERN: 13, WOOL: 14, CLOTH: 15, GRASS: 16 };
export const U = { uT: { value: 0 }, uPow: { value: power }, uAtlas: { value: null } };
BEFORE.push(t => { U.uT.value = t; });
export const NOISE = `
float h31(vec3 p){p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);return fract((p.x+p.y)*p.z);}
vec3 h33(vec3 p){p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);return fract((p.xxy+p.yxx)*p.zyx);}
float n3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fb(vec3 p){return n3(p)*.5+n3(p*2.03+7.)*.27+n3(p*4.1+3.)*.15+n3(p*8.3)*.08;}
vec3 bumpN(vec3 P,vec3 N,float h){vec3 sx=dFdx(P),sy=dFdy(P),a=cross(sy,N),b=cross(N,sx);float d=dot(sx,a);vec3 g=sign(d)*(dFdx(h)*a+dFdy(h)*b);return normalize(abs(d)*N-g);}
`;
/* Add your own shading to a standard three.js material. o: { key, uniforms, vp, v (vertex), fp, f: { chunk: code put after it } }. vT, vTN: position and normal in the world. */
export function patch(mat, o) {
  mat.onBeforeCompile = s => { Object.assign(s.uniforms, U, o.uniforms || {});
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nvarying vec3 vT,vTN; ${o.vp || ''}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${o.v || ''}\n{ mat4 mm=modelMatrix;\n#ifdef USE_INSTANCING\nmm=mm*instanceMatrix;\n#endif\nvT=(mm*vec4(transformed,1.)).xyz; vTN=normalize(mat3(mm)*objectNormal); }`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vT,vTN; uniform float uT; uniform float uPow[16];\n${NOISE}${o.fp || ''}`);
    for (const k in o.f) s.fragmentShader = s.fragmentShader.replace(`#include <${k}>`, `#include <${k}>\n${o.f[k]}`); };
  mat.customProgramCacheKey = () => o.key; return mat;
}
const setMaterial = () => patch(new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide, envMapIntensity: .35 }), { key: 'set',
  vp: `attribute vec4 aA; attribute vec3 aL; flat varying vec4 vA; varying vec3 vL;`, v: `vA=aA; vL=aL;`,
  fp: `flat varying vec4 vA; varying vec3 vL; uniform sampler2D uAtlas; float gR,gM,gB,gS; vec3 gE;`,
  f: { color_fragment: `{ int ty=int(vA.x+.5); float pw=uPow[int(vA.y+.5)],fw=length(fwidth(vL)); vec3 c=diffuseColor.rgb,N=normalize(vTN); gR=vA.z; gM=0.; gB=0.; gE=vec3(0.); gS=0.; 
    if(ty==0){ gM=vA.w; c*=.9+.2*n3(vL*14.); }
    else if(ty==1){ c*=.82+.3*n3(vL*vec3(24.,5.,24.)); gR+=.1*n3(vL*30.); }
    else if(ty==2){ float n=fb(vL*3.2); c*=.78+.4*n; c*=mix(.8,1.,smoothstep(0.,.35,vT.y)); gR=.85; gB=.004*n; }
    else if(ty==3){ vec2 q=vec2(vL.x+vL.z,vL.y)/vec2(.2,.1); if(abs(N.y)>.6)q=vL.xz/.17; q.x+=.5*mod(floor(q.y),2.); vec2 f=abs(fract(q)-.5); float m=smoothstep(.49,.42,max(f.x,f.y)),k=clamp(1.5-fw*12.,0.,1.); c*=mix(1.,(.78+.4*h31(vec3(floor(q),5.)))*mix(.55,1.,m),k); c*=.84+.3*n3(vL*17.); gB=.006*m*k; gR=.8; }
    else if(ty==4){ float a=vL.x/.088,row=vL.y/.11,f=fract(a),hump=sqrt(max(0.,1.-pow(abs(f-.5)*2.6,2.))),k=clamp(1.5-fw*9.,0.,1.),st=fract(row); c*=mix(1.,(.42+.8*hump)*(.8+.35*h31(vec3(floor(a),floor(row),vL.z)))*mix(.62,1.,smoothstep(0.,.22,st)),k); gB=(.03*hump+.007*st)*k; gR=.42; c+=vec3(.012,.016,.022)*hump; }
    else if(ty==5||ty==11){ gS=1.; gR=.86; float n=fb(vL*5.); gB=.03*n+.007*n3(vL*33.); c*=.9+.14*n;
      if(ty==11){ float pm=vL.y; if(pm>.03){ vec2 q=vL.xz*7.6,g=floor(q); float a=9.,b=9.; vec2 id=g; for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){ vec2 o=g+vec2(i,j),r=h33(vec3(o,4.)).xy; float d=length(o+.15+.7*r-q); if(d<a){b=a;a=d;id=o;}else if(d<b)b=d; }
        float s=smoothstep(.03,.24,b-a),dust=smoothstep(.36,.66,fb(vL*2.1+3.)+(1.-pm)*.5); vec3 cob=mix(vec3(.17,.15,.15),vec3(.36,.31,.28),h31(vec3(id,7.)))*mix(.42,1.,s); float k=clamp(pm*1.3-dust,0.,1.)*mix(.7,1.,s); c=mix(c*mix(1.,.86,pm),cob,k*.82); gB=mix(gB,gB*.5+.016*s,pm); gR=mix(gR,.6,k); gS=1.-k; } } }
    else if(ty==6){ vec2 u=vL.xy,q=vec2(u.x*vL.z,u.y); float sty=floor(vA.z),cell=sty<.5?.24:.2; vec2 g=abs(fract(q/cell+(sty<.5?0.:.0))-.5); float bar=sty<.5?min(.5-g.x,.5-g.y):min(abs(fract((q.x+q.y)/cell)-.5),abs(fract((q.x-q.y)/cell)-.5)); float px=fwidth(q.x)/cell+.001; float w=smoothstep(.07-px,.07+px,bar); w=mix(w,.8,clamp(px*3.-.6,0.,1.)); float edge=smoothstep(0.,.05,min(min(u.x,1.-u.x)*vL.z,min(u.y,1.-u.y)));
      vec2 h=(u-vec2(.5,.38))*vec2(1.2,1.); float glow=.45+.95*exp(-dot(h,h)*5.)+.12*n3(vec3(q*30.,1.)); gE=c*glow*1.15*vA.w*pw*w*edge; c=mix(vec3(.05,.02,.012),vec3(.09,.07,.055),w); gR=.6; }
    else if(ty==7){ float g=n3(vL*vec3(40.,9.,40.)); c*=.6+.7*g; gR=.75; gB=.004*g; }
    else if(ty==8){ c*=.75+.5*n3(vL*40.); gE=c*.07; gR=.7; }
    else if(ty==9){ float w=0.; for(int k=0;k<12;k++){ vec3 r=h33(vec3(float(k),1.,6.)); float d=abs(length(vL.xz-(r.xy-.5)*2.2)-.3-1.2*r.z); w+=smoothstep(.012+fw,.002,d)*smoothstep(.42,.6,n3(vec3(vL.xz*1.7,float(k)*3.))); } float n=fb(vL*2.4); c=mix(c*vec3(.3,.46,.6)*(.6+.8*n),vec3(.75,.84,.92),clamp(w*.65+.25*smoothstep(.5,.8,n),0.,1.)); gR=.08+.3*min(w,1.)+.2*n; }
    else if(ty==10){ gE=c*vA.w*pw*(vA.z<0.?1.:.8+.25*sin(6.2832*(uT*.25+vA.z*5.))); c=c*.15; gR=.3; }
    else if(ty==12){ float a=texture2D(uAtlas,vL.xy).r; if(a<.35)discard; c*=.9; gM=.35; gR=.35; gE=c*.12; }
    else if(ty==13){ float a=atan(vL.z,vL.x),rib=abs(fract(a*2.546)-.5)*2.,fc=abs(dot(normalize(vNormal),normalize(vViewPosition))); float body=.35+1.1*pow(fc,1.6); vec3 hot=mix(c,vec3(1.,.55,.20),.42*pow(fc,3.)); gE=hot*body*mix(.62,1.,smoothstep(0.,.35,rib))*vA.w*pw*(.93+.07*sin(uT*7.54+vT.x*9.+vT.z*7.))*.62; c*=.45; gR=.6; }
    else if(ty==14){ float n=fb(vL*13.); c*=.72+.5*n; gB=.03*n; gR=.95; gS=.6; }
    else if(ty==15){ vec2 q=vL.xy*60.; float k=clamp(1.4-fw*30.,0.,1.),w=.5+.5*sin(q.x*3.14159)*sin(q.y*3.14159); c*=mix(1.,.82+.3*w,k)*(.86+.24*fb(vL*5.)); gB=.0012*w*k; gR=.9; }
    else if(ty==16){ float n=fb(vL*2.),m=n3(vL*vec3(60.,8.,60.)); c*=.62+.5*n+.3*m; c=mix(c,c*vec3(1.35,1.2,.6),smoothstep(.55,.8,fb(vL*.7+4.))*.6); gB=.02*n+.012*m; gR=.95; }
    diffuseColor.rgb=c; }`,
    roughnessmap_fragment: `roughnessFactor=gR;`, metalnessmap_fragment: `metalnessFactor=gM;`, normal_fragment_maps: `gB*=clamp(1.5-length(fwidth(vL))*(vA.x==11.?22.:12.),0.,1.); if(gB>0.) normal=bumpN(-vViewPosition,normal,gB);`,
    emissivemap_fragment: `totalEmissiveRadiance+=gE; if(gS>0.){ float rim=pow(1.-abs(dot(normal,normalize(vViewPosition))),3.); totalEmissiveRadiance+=gS*diffuseColor.rgb*vec3(.05,.065,.1)*(.3+rim); }` } });
export const setMat = setMaterial(), setActorMat = actor(setMaterial());      // the second one is for things that move with the camera
/* any real material: std(colour, roughness, metal, more), more = options of THREE.MeshPhysicalMaterial
   steel std(0xc8ccd0, .25, 1) | gold std(0xffc36b, .2, 1) | car paint std(0xa01018, .4, .3, { clearcoat: 1 }) | rubber std(0x111111, .9) | screen std(0, 1, 0, { emissive: 0x3080ff, emissiveIntensity: 3 })
   thin glass std(0xffffff, .03, 0, { transparent: true, opacity: .14 }) | solid glass { transmission: 1, thickness: .4, ior: 1.5 } (slow, use it for one thing) */
export const std = (c, r = .6, m = 0, o = {}) => new THREE.MeshPhysicalMaterial({ color: c, roughness: r, metalness: m, ...o });
export const mesh = (g, m, parent = world, cast = true, receive = true) => { const o = new THREE.Mesh(g, m); o.castShadow = cast; o.receiveShadow = receive; parent.add(o); return o; };

/* ---------- the builder ---------- */
const _v = V3(), _n = V3(), _nm = new THREE.Matrix3(), _m = new THREE.Matrix4(), _mw = new THREE.Matrix4();
const colors = new Map();
export const col = c => { if (c.isColor) return c; if (!colors.has(c)) colors.set(c, new THREE.Color(c)); return colors.get(c); };
export class Builder {
  constructor() { this.p = []; this.n = []; this.c = []; this.a = []; this.l = []; this.i = []; this.reset(); }
  reset(m = new THREE.Matrix4()) { this.M = m; this.stack = []; return this; }
  push(m) { this.stack.push(this.M.clone()); this.M = this.M.clone().multiply(m); return this; }
  pop() { this.M = this.stack.pop(); return this; }
  at(x, y, z) { return V3(x, y, z).applyMatrix4(this.M); }
  add(g, m, o = {}) {                                // o: t type, c colour, id group, z roughness, w metal or gain, uv use uv as local position
    const P = g.attributes.position, N = g.attributes.normal, U = g.attributes.uv, base = this.p.length / 3, c = col(o.c ?? 0xffffff), t = o.t ?? 0;
    _m.copy(this.M); if (m) _m.multiply(m); _nm.getNormalMatrix(_m); const L = m || _mw.identity();
    for (let k = 0; k < P.count; k++) {
      _v.fromBufferAttribute(P, k); if (o.uv) this.l.push(U.getX(k), U.getY(k), o.uv === true ? 1 : o.uv); 
      else { _n.copy(_v).applyMatrix4(L); this.l.push(_n.x, _n.y, _n.z); }
      _v.applyMatrix4(_m); this.p.push(_v.x, _v.y, _v.z); _n.fromBufferAttribute(N, k).applyMatrix3(_nm).normalize(); this.n.push(_n.x, _n.y, _n.z);
      this.c.push(c.r, c.g, c.b); this.a.push(t, o.id ?? 0, o.z ?? .6, o.w ?? 0);
    }
    if (g.index) for (let k = 0; k < g.index.count; k++) this.i.push(base + g.index.getX(k)); else for (let k = 0; k < P.count; k++) this.i.push(base + k);
    return this;
  }
  /* A curved sheet from a function of two parameters, facing the hint direction. */
  sheet(nu, nv, f, hint, o) {
    const base = this.p.length / 3, c = col(o.c ?? 0xffffff), pts = [], e = .002; let flip = 0; const du = V3(), dv = V3(), h = V3(...hint);
    for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) {
      const u = i / nu, v = j / nv, p = f(u, v), pu = u < .5 ? f(u + e, v) : f(u - e, v), pv = v < .5 ? f(u, v + e) : f(u, v - e);
      du.set(pu[0] - p[0], pu[1] - p[1], pu[2] - p[2]).multiplyScalar(u < .5 ? 1 : -1); dv.set(pv[0] - p[0], pv[1] - p[1], pv[2] - p[2]).multiplyScalar(v < .5 ? 1 : -1);
      _n.crossVectors(du, dv).normalize(); if (_n.lengthSq() < .5) _n.copy(h); const s = _n.dot(h) < 0 ? -1 : 1; flip += s; _n.multiplyScalar(s).transformDirection(this.M);
      const q = o.uvf ? o.uvf(u, v) : p; this.l.push(q[0], q[1], q[2] ?? 0); _v.set(p[0], p[1], p[2]).applyMatrix4(this.M); this.p.push(_v.x, _v.y, _v.z); this.n.push(_n.x, _n.y, _n.z);
      this.c.push(c.r, c.g, c.b); this.a.push(o.t ?? 0, o.id ?? 0, o.z ?? .6, o.w ?? 0);
    }
    for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = base + j * (nu + 1) + i, b = a + 1, d = a + nu + 1, q = d + 1; if (flip > 0) this.i.push(a, b, d, b, q, d); else this.i.push(a, d, b, b, d, q); }
    return this;
  }
  geometry() { const g = new THREE.BufferGeometry(), F = (n, a, s) => g.setAttribute(n, new THREE.BufferAttribute(new Float32Array(a), s));
    F('position', this.p, 3); F('normal', this.n, 3); F('color', this.c, 3); F('aA', this.a, 4); F('aL', this.l, 3); g.setIndex(new THREE.BufferAttribute(new Uint32Array(this.i), 1)); return g; }
  /* put it into the world. o: { parent, mat, cast, receive, list: [matrix, ...] for many copies } */
  mesh(o = {}) { const g = this.geometry(), m = o.mat ?? setMat, p = o.parent ?? world; if (!o.list) return mesh(g, m, p, o.cast ?? true, o.receive ?? true);
    const I = new THREE.InstancedMesh(g, m, o.list.length); o.list.forEach((k, i) => I.setMatrixAt(i, k)); I.castShadow = o.cast ?? true; I.receiveShadow = o.receive ?? true; I.frustumCulled = false; p.add(I); return I; }
}
/* ---------- shapes ---------- */
export function softBox(w, h, d, r = .02, k = 1) {     // a box whose edges are rounded off
  const n = 2 * k + 1, g = new THREE.BoxGeometry(1, 1, 1, n, n, n), P = g.attributes.position, N = g.attributes.normal; r = Math.min(r, w * .49, h * .49, d * .49);
  const f = (t, s) => { const i = Math.round((t + .5) * n), H = s / 2; return i <= k ? -H + r * i / k : H - r * (n - i) / k; }, a = V3(), b = V3();
  for (let i = 0; i < P.count; i++) { a.set(f(P.getX(i), w), f(P.getY(i), h), f(P.getZ(i), d)); b.set(clamp(a.x, r - w / 2, w / 2 - r), clamp(a.y, r - h / 2, h / 2 - r), clamp(a.z, r - d / 2, d / 2 - r));
    a.sub(b).normalize(); N.setXYZ(i, a.x, a.y, a.z); b.addScaledVector(a, r); P.setXYZ(i, b.x, b.y, b.z); }
  return g;
}
export const cyl = (a, b, h, s = 10) => new THREE.CylinderGeometry(a, b, h, s), ball = (r, a = 14, b = 10) => new THREE.SphereGeometry(r, a, b);
export const tube = (pts, r, seg = 12, rad = 6) => new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(p => p.isVector3 ? p : V3(...p))), seg, r, rad);
export const lathe = (pts, s = 20) => new THREE.LatheGeometry(pts.map(p => new THREE.Vector2(...p)), s);
export const plane = (w, h) => new THREE.PlaneGeometry(w, h);
/* lick: a tapering lock along a curve (fur, flames, horns, leaves). grid: any sheet, f(u, v) -> [x, y, z] */
export const FLAME = t => Math.sin(PI * Math.pow(.1 + .9 * t, .62)), HORN = t => 1 - .82 * t;
export const lick = (pts, r, f = FLAME, seg = 6, rad = 6) => { const g = tube(pts, 1, seg, rad), c = g.parameters.path, P = g.attributes.position, q = V3(); for (let i = 0; i <= seg; i++) { const o = c.getPointAt(i / seg), k = Math.max(0, r * f(i / seg)); for (let j = 0; j <= rad; j++) { const n = i * (rad + 1) + j; q.fromBufferAttribute(P, n).sub(o).multiplyScalar(k).add(o); P.setXYZ(n, q.x, q.y, q.z); } } return g; };
export const grid = (nu, nv, f, flip = 0) => { const g = new THREE.BufferGeometry(), p = [], ix = []; for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) p.push(...f(i / nu, j / nv)); for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = j * (nu + 1) + i, b = a + 1, d = a + nu + 1, e = d + 1; if (flip) ix.push(a, b, d, b, e, d); else ix.push(a, d, b, b, d, e); } g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix); g.computeVertexNormals(); return g; };

/* ---------- lamps ----------
   Register as many as you like; the engine lends real lights to the ones that matter. group: power[group] switches them. Returns the lamp: move it by changing p. */
export const lamp = (x, y, z, o = {}) => { const l = { p: V3(x, y, z), color: o.color ?? 0xffa24a, i: o.i ?? 3, range: o.range ?? 4, group: o.group ?? 0, pri: o.pri ?? 1 }; LAMPS.push(l); return l; };
/* a lamp inside a Builder piece, at its local place */
export const lampAt = (B, x, y, z, o) => { const p = B.at(x, y, z); return lamp(p.x, p.y, p.z, o); };

/* ---------- lettering in any language ----------
   await useFont('font.ttf') first (an open font: see references/open-assets.md), or it falls back to the system's font. text(B, 'words', x, y, z, size) */
const AT = 8, PXL = 256, cells = new Map(), board = document.createElement('canvas'); board.width = board.height = AT * PXL; const pen = board.getContext('2d'); let family = 'serif', atlas = null;
export async function useFont(url, name = 'Film') { const f = await new FontFace(name, `url(${url})`).load(); document.fonts.add(f); family = name; cells.clear(); pen.clearRect(0, 0, board.width, board.height); }
const cellOf = ch => { const k = family + ch; if (!cells.has(k)) { const i = cells.size; if (i >= AT * AT) throw new Error('more than 64 different characters on the set: raise AT in core.js'); cells.set(k, i); if (!atlas) { pen.fillStyle = '#000'; pen.fillRect(0, 0, board.width, board.height); atlas = new THREE.CanvasTexture(board); atlas.anisotropy = 8; atlas.flipY = false; U.uAtlas.value = atlas; }
    pen.fillStyle = '#fff'; pen.textAlign = 'center'; pen.textBaseline = 'middle'; pen.font = `${PXL * .82}px ${family}`; pen.fillText(ch, (i % AT + .5) * PXL, (Math.floor(i / AT) + .53) * PXL); atlas.needsUpdate = true; } const i = cells.get(k); return [i % AT, Math.floor(i / AT)]; };
const advance = ch => { pen.font = `${PXL * .82}px ${family}`; return pen.measureText(ch).width / PXL + .02; };
/* o: { c: colour, vertical, ry } ; the text looks along +z and is centred on x, y */
export function text(B, str, x, y, z, s, o = {}) {
  const L = [...str], w = L.map(advance), W = w.reduce((a, b) => a + b, 0); let run = -W / 2; B.push(M4(x, y, z, 0, o.ry ?? 0, 0));
  L.forEach((ch, i) => { if (ch !== ' ') { const g = plane(s, s), V = g.attributes.uv, [cx, cy] = cellOf(ch); for (let k = 0; k < 4; k++) V.setXY(k, (cx + V.getX(k)) / AT, (cy + 1 - V.getY(k)) / AT);
      B.add(g, M4(o.vertical ? 0 : (run + w[i] / 2) * s, o.vertical ? ((L.length - 1) / 2 - i) * s : 0, 0), { t: T.TEXT, c: o.c ?? 0xffcf6a, uv: true, z: .4 }); } run += w[i]; }); B.pop();
}

/* ---------- sky, moon and the light that everything reflects ----------
   Presets night, dusk, day, overcast | studio (white), dark (black, bright edges): for products and objects | space; change any value: setSky('dusk', { sun: [.4, .2, -1] })
   sun: direction to it (a street in the shade wants it high: y .9) | hemi: [colour from above, from below, strength] = light in the shade | key: [colour, strength] of sun or moon
   fog: [r, g, b, density] | top, low, glow: colours of the sky | stars, clouds: 0..1 | env: strength of reflections
   reach: half the size of the ground that gets shadows from the sun, around the shot (13; a table top 2, a landscape 80) | ground: false = stars also below the horizon (space has it)
   cards: softboxes seen only in reflections, [[x, y, z, width, height, colour, brightness], ...]: they draw the bright edges on metal, glass, eyes. 15 to 25 units away; they face the middle
   In a shot's f(t): light: 0..1 dims all of this (not the lamps), turn: angle moves the reflections round the things: that is what makes metal and glass alive */
const SKIES = {
  night: { top: [.008, .014, .05], low: [.026, .032, .085], glow: [.075, .028, .022], sun: [-.62, .62, -.48], disc: [.75, .78, .82], size: .06, stars: 1, clouds: .5, key: [0x86a4ff, 1.5], hemi: [0x3f5fae, 0x2a1512, .55], env: 1.6 },
  dusk: { top: [.05, .07, .2], low: [.55, .25, .2], glow: [1.1, .38, .1], sun: [-.7, .22, -.65], disc: [3, 1.6, .7], size: .05, stars: .25, clouds: .9, key: [0xffa060, 2.2], hemi: [0x7a80c8, 0x5a3020, .8], env: .8, fog: [.2, .12, .13, .008] },
  day: { top: [.045, .15, .46], low: [.26, .42, .62], glow: [.16, .13, .08], sun: [-.34, .9, .24], disc: [6, 5.6, 4.6], size: .035, stars: 0, clouds: 1, key: [0xfff0d8, 3.2], hemi: [0xbcd6ff, 0x86724e, 1.7], env: .55, fog: [.42, .52, .64, .004] },
  overcast: { top: [.32, .35, .4], low: [.5, .52, .54], glow: [.05, .05, .05], sun: [-.4, .8, -.4], disc: [0, 0, 0], size: .01, stars: 0, clouds: 1, key: [0xe8eeff, 1.1], hemi: [0xc8d4e8, 0x6a625a, 1.3], env: .7, fog: [.4, .42, .45, .01] },
  studio: { top: [.62, .62, .63], low: [.8, .8, .8], glow: [0, 0, 0], sun: [-.5, .8, .5], disc: [0, 0, 0], size: .01, stars: 0, clouds: 0, key: [0xffffff, 2.2], hemi: [0xffffff, 0xd8d8d8, 1.3], env: 1.8, fog: [.8, .8, .8, 0], cards: [[-14, 12, 12, 14, 12, 0xffffff, 3], [16, 6, 8, 5, 16, 0xffffff, 2.5], [0, 14, -16, 20, 5, 0xffffff, 3]] },
  dark: { top: [.004, .004, .005], low: [.012, .012, .014], glow: [0, 0, 0], sun: [-.5, .8, .3], disc: [0, 0, 0], size: .01, stars: 0, clouds: 0, key: [0xffffff, 1.6], hemi: [0xffffff, 0x222222, .12], env: 2.6, fog: [.01, .01, .012, 0], cards: [[-16, 10, 6, 5, 18, 0xffffff, 7], [16, 8, 4, 3, 18, 0xffffff, 5], [0, 18, -8, 22, 3, 0xffffff, 6]] },
  space: { top: [.0012, .0014, .003], low: [.0012, .0014, .003], glow: [0, 0, 0], sun: [-.7, .35, .5], disc: [9, 8.6, 8], size: .02, stars: 1, clouds: 0, key: [0xfff6e8, 3.6], hemi: [0x8090b0, 0x202028, .06], env: .5, fog: [0, 0, 0, 0] } };
const skyU = Object.fromEntries(['top', 'low', 'glow', 'sun', 'disc'].map(k => ['u_' + k, { value: V3() }])); for (const k of ['size', 'stars', 'clouds']) skyU['u_' + k] = { value: 0 };
const skyMat = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { ...skyU, uT: U.uT, u_all: { value: 0 } }, vertexShader: `varying vec3 vP; void main(){ vP=position; gl_Position=projectionMatrix*viewMatrix*vec4(position+cameraPosition,1.); }`,
  fragmentShader: NOISE + `varying vec3 vP; uniform float uT,u_size,u_stars,u_clouds,u_all; uniform vec3 u_top,u_low,u_glow,u_sun,u_disc; void main(){ vec3 d=normalize(vP),s=normalize(u_sun); float e=d.y,a=max(0.,dot(normalize(d.xz+1e-4),normalize(s.xz+1e-4))); vec3 c=mix(u_low,u_top,smoothstep(-.02,.55,e)); c+=u_glow*exp(-max(0.,e)*7.)*(.45+.55*a);
    float cl=smoothstep(.45,.78,fb(vec3(d.xz/max(.12,e+.18)*1.1+uT*.004,2.)))*smoothstep(.0,.25,e)*u_clouds; vec3 cc=mix(u_low*1.25+u_glow*.35,u_top*1.4,.35)+u_disc*.05*pow(max(0.,dot(d,s)),6.);
    float gs=mix(190.,330.,u_all); vec3 g=floor(d*gs); c+=step(.9955,h31(g))*(.3+h31(g+3.))*vec3(.75,.82,1.)*1.6*smoothstep(.5,.08,length(fract(d*gs)-.5))*max(u_all,smoothstep(.12,.5,e))*u_stars*(1.-cl); float m=length(d-s); c+=u_disc*(smoothstep(u_size,u_size*.9,m)*(.8+.3*n3(d*40.))+.07*exp(-m*7.)); c=mix(c,cc,cl*.6); gl_FragColor=vec4(c,1.); }` });
export const skyDome = new THREE.Mesh(new THREE.SphereGeometry(120, 48, 32), skyMat); skyDome.frustumCulled = false; skyDome.renderOrder = -2; skyDome.name = 'sky'; skyDome.raycast = () => {}; world.add(skyDome);
export const keyLight = new THREE.DirectionalLight(0xffffff, 1); keyLight.castShadow = true; keyLight.shadow.mapSize.set(2048, 2048); keyLight.shadow.normalBias = .04; keyLight.shadow.bias = -.0005; keyLight.shadow.radius = 5; export const fillLight = new THREE.HemisphereLight(0xffffff, 0x444444, 1); world.add(keyLight, keyLight.target, fillLight);
const keyDir = V3(); let reach = 13;
export function setSky(preset = 'night', o = {}) {
  const s = { ...SKIES[preset], ...o }; look.fog = s.fog ?? [.02, .022, .05, .012]; for (const k in skyU) { const v = s[k.slice(2)]; if (Array.isArray(v)) skyU[k].value.set(...v); else skyU[k].value = v; } reach = s.reach ?? 13;      // reach: half the size of the ground the moon or sun throws shadows on, around the shot
  keyLight.color.set(s.key[0]); keyLight.intensity = s.key[1]; fillLight.color.set(s.hemi[0]); fillLight.groundColor.set(s.hemi[1]); fillLight.intensity = s.hemi[2]; keyDir.set(...s.sun).normalize(); Object.assign(keyLight.shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: .5, far: 34 + 3.2 * reach }); keyLight.shadow.camera.updateProjectionMatrix(); keyLight.shadow.normalBias = .003 * reach;
  const e = new THREE.Scene(), dome = new THREE.Mesh(new THREE.SphereGeometry(40, 32, 20), skyMat); e.add(dome); const card = (x, y, z, w, h, c, i) => { const m = new THREE.Mesh(plane(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(i), side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); e.add(m); };
  skyMat.uniforms.u_all.value = s.ground === false || preset === 'space' ? 1 : 0; for (const c of s.cards ?? (preset === 'night' || preset === 'dusk' ? [[-26, 14, 20, 15, 12, 0xffa65c, 5], [24, 18, -20, 12, 16, 0x7fa2ff, 3]] : [])) card(...c);      // softboxes that are seen only in reflections: they make eyes, horns and glazes shine
  const pm = new THREE.PMREMGenerator(renderer); world.environment?.dispose?.(); world.environment = pm.fromScene(e, .015, .1, 100).texture; pm.dispose(); world.environmentIntensity = s.envIntensity ?? .32 * s.env; base = null;
}
let base = null;      // a shot may dim the whole sky light and turn the reflections round: f(t) -> { ..., light: 0..1, turn: angle }
BEFORE_CAMERA.push((t, c, s) => { if (s.light !== undefined || s.turn !== undefined) base ??= [world.environmentIntensity, keyLight.intensity, fillLight.intensity, world.environmentRotation.y]; if (!base) return; const k = s.light ?? 1; world.environmentIntensity = base[0] * k; keyLight.intensity = base[1] * k; fillLight.intensity = base[2] * k; world.environmentRotation.y = s.turn ?? base[3]; });
BEFORE_CAMERA.push((t, c, s) => { const p = s.care ?? s.look; keyLight.target.position.set(p[0], 0, p[2]); keyLight.position.copy(keyDir).multiplyScalar(16 + 1.5 * reach).add(keyLight.target.position); keyLight.target.updateMatrixWorld(); keyLight.updateMatrixWorld(); });

/* ---------- letters that move one by one ---------- flat cards, for titles and graphics; needs useFont first
   letters('words', { size: 1, fill: '#fff' or i => colour, line: outline colour, lineWidth: .06, gap: 0, parent, lit: false }) -> { list: [{ mesh, x, ch, i }], width, group }
   Each mesh stands on y = 0, looks along +z; animate mesh.position, scale, rotation: L.list.forEach(l => l.mesh.scale.setScalar(pop(t - 2 - l.i * .1))) */
export function letters(str, o = {}) {
  const s = o.size ?? 1, R = 512, F = R * .74, group = new THREE.Group(), list = []; (o.parent ?? world).add(group); let run = 0;
  [...str].forEach((ch, i) => { const c = document.createElement('canvas'); c.width = c.height = R; const p = c.getContext('2d'); Object.assign(p, { font: `${F}px ${family}`, textAlign: 'center', textBaseline: 'middle', lineJoin: 'round', lineWidth: (o.lineWidth ?? .06) * R, strokeStyle: o.line ?? '#000', fillStyle: typeof o.fill === 'function' ? o.fill(i) : o.fill ?? '#fff' });
    const w = p.measureText(ch).width / F * s + (o.gap ?? 0); if (ch !== ' ') { if (o.line) p.strokeText(ch, R / 2, R * .52); p.fillText(ch, R / 2, R * .52); const map = new THREE.CanvasTexture(c); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8; const k = s * R / F;
      const m = new THREE.Mesh(plane(k, k).translate(0, s * .5, 0), o.lit ? std(0xffffff, .6, 0, { map, alphaTest: .5, side: THREE.DoubleSide }) : new THREE.MeshBasicMaterial({ map, alphaTest: .5, side: THREE.DoubleSide })); group.add(m); list.push({ mesh: m, x: run + w / 2, ch, i }); } run += w; });
  for (const l of list) { l.x -= run / 2; l.mesh.position.x = l.x; } return { list, width: run, group };
}

/* ---------- words over the picture ---------- captions, titles, labels. They lie on top of the film (ordinary HTML, which is filmed with it): never blurred, never hidden
   say('text', from, to, o)   from, to: seconds; '\n' starts a new line. o: { at: [50, 88] in % of the frame, or () => [x, y, z] a point in the world that the label hangs on, size: 5.5 % of the shorter side of the frame,
     color: '#fff', align: 'center', fade: .3, css: 'any more CSS' }. Font: the one of useFont. Reading time: about a second for 5 Chinese characters or 3 words, and one second at least. */
const words = [];
export function say(str, from, to, o = {}) {
  const e = document.createElement('div'); e.textContent = str; e.style.cssText = `position:fixed;transform:translate(-50%,-50%);white-space:pre;line-height:1.35;font-family:${family},sans-serif;font-size:${o.size ?? 5.5}vmin;color:${o.color ?? '#fff'};text-align:${o.align ?? 'center'};text-shadow:0 0 1.2vmin #0009,0 0 .3vmin #0009;${o.css ?? ''}`;
  document.body.append(e); words.push({ e, from, to, at: o.at ?? [50, 88], fade: o.fade ?? .3 }); return e;
}
BEFORE_CAMERA.push((t, cam) => { for (const { e, from, to, at, fade: f } of words) { let [x, y] = Array.isArray(at) ? at : [0, 0], k = t < from || t >= to ? 0 : Math.min(smooth(from, from + f, t), 1 - smooth(to - f, to, t)); if (f === 0) k = +(t >= from && t < to);
  if (!Array.isArray(at)) { const p = V3(...at(t)).project(cam); [x, y] = [50 + 50 * p.x, 50 - 50 * p.y]; if (p.z > 1) k = 0; } Object.assign(e.style, { left: x + '%', top: y + '%', opacity: k, display: k ? '' : 'none' }); } });

/* ---------- two subjects in one picture ---------- for the f of a shot: { ...both(pos, p, q), aperture: .3 }: looks between p and q, with a lens as wide as they need. fill: the part of the frame between them */
export function both(pos, p, q, fill = .6, minFov = 18) {
  const c = V3(...pos), u = V3(...p).sub(c), v = V3(...q).sub(c), d = (u.length() + v.length()) / 2; u.normalize(); v.normalize(); const a = u.clone().sub(v), flat = Math.hypot(a.x, a.z) / Math.max(1e-6, a.length()), asp = mix(1, innerWidth / innerHeight, flat);
  return { pos, look: u.add(v).normalize().multiplyScalar(d).add(c).toArray(), fov: Math.min(110, Math.max(minFov, 2 * Math.atan(Math.tan(V3(...p).sub(c).angleTo(V3(...q).sub(c)) / 2) / fill / asp) / DEG)) };
}

/* ---------- a surface that you paint yourself ---------- paint('void main(){ gl_FragColor=vec4(vec3(.2,.5,1.)*n3(vP*4.),1.); }', { uniforms }, { transparent: true, depthWrite: false })
   No light falls on it unless you write it. Given: vU uv, vP place and vN normal in the world, uT time, cameraPosition, uPow[16], and the noises h31(vec3), h33(vec3), n3(vec3), fb(vec3). Colours are linear; more than 1 glows. */
export const paint = (fragmentShader, uniforms = {}, more = {}) => new THREE.ShaderMaterial({ uniforms: { uT: U.uT, uPow: U.uPow, ...uniforms }, vertexShader: `varying vec2 vU; varying vec3 vP,vN; void main(){ vU=uv; mat4 m=modelMatrix;
#ifdef USE_INSTANCING
m=m*instanceMatrix;
#endif
vec4 p=m*vec4(position,1.); vP=p.xyz; vN=normalize(mat3(m)*normal); gl_Position=projectionMatrix*viewMatrix*p; }`, fragmentShader: NOISE + `varying vec2 vU; varying vec3 vP,vN; uniform float uT; uniform float uPow[16];\n` + fragmentShader, ...more });

/* ---------- turned metal, glass, china ---------- a lathe part whose faces stay flat and whose edges are narrow polished bevels: turned([[radius, height], ...], bevel, segments)
   Points run from the bottom up along the outside, then inwards over the top (the other way round is seen from inside: use side: THREE.DoubleSide). lathe() rounds every corner off instead. */
export const turned = (P, e = .01, s = 128) => { const out = []; P.forEach((p, i) => { const go = (q, d) => { const l = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, k = Math.min(d, l * .45) / l; return [p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k]; };
  if (!i || i === P.length - 1) out.push(p); else out.push(go(P[i - 1], 3 * e), go(P[i - 1], e), go(P[i + 1], e), go(P[i + 1], 3 * e)); }); return lathe(out, s); };

/* ---------- a texture drawn by hand ---------- drawn(512, 512, (g, w, h) => { canvas 2D commands }, repeatX, repeatY): for map (add { color: true }), bumpMap, roughnessMap: brushed metal, stripes, leather, screens, labels */
export const drawn = (w, h, f, rx = 1, ry = 1, o = {}) => { const c = document.createElement('canvas'); c.width = w; c.height = h; f(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rx, ry); t.anisotropy = 8; if (o.color) t.colorSpace = THREE.SRGBColorSpace; return t; };
