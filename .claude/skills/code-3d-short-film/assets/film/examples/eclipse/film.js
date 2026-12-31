/* EXAMPLE, an explainer: HOW A TOTAL SOLAR ECLIPSE HAPPENS, 12 s. Diagram in space -> the shadow -> why the sizes match -> what you see from inside the shadow.
   Not to scale (said on screen): really the moon is 30 earths away and the sun 400 times farther. But the cones are the true tangent cones of the spheres drawn here. */
import { THREE, V3, K, M4, mix, smooth, look, world, Builder, ball, cyl, mesh, setSky, useFont, say, paint, both, BEFORE_CAMERA, run } from '../../kit/core.js';

/* ---------- times ---------- */
const LEN = 12, SHADOW = 2.7, SIZES = 5.4, GROUND = 8, TOTAL = 9.9;

/* ---------- look ---------- black space, one warm light from the left, one blue planet; words are white, set over the picture by the page */
setSky('space'); Object.assign(look, { ao: 0, bloom: .5, vignette: .3, exposure: 1 });
await useFont('examples/eclipse/assets/noto-sans-sc.ttf');      // cut down to the characters used
BEFORE_CAMERA.push((t, cam) => glow.quaternion.copy(cam.quaternion));      // the glow of the sun faces the camera

/* ---------- space ---------- earth radius 1 at the origin, moon .27 (true ratio), sun far to the left */
const SUN = V3(-19.2, 0, 0), RS = 1.73, RM = .27, FAR = 3.2, MOON = V3(), space = new THREE.Group(), land = new THREE.Group(); world.add(space, land);
const map = async f => { const t = await new THREE.TextureLoader().loadAsync('examples/eclipse/assets/' + f); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return { value: t }; };
/* every surface here is painted by hand: all of them know where the sun (uS) and the moon (uM) are */
const skin = (f, uniforms = {}, more = {}) => paint(`uniform vec3 uS,uM; float h(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
  float n(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y); }\n` + f, { uS: { value: SUN }, uM: { value: MOON }, ...uniforms }, more);
const sphere = (r, m) => mesh(new THREE.SphereGeometry(r, 96, 64), m, space, false, false), glass = { transparent: true, depthWrite: false };
const sun = sphere(RS, skin(`void main(){ float m=max(0.,dot(normalize(vN),normalize(cameraPosition-vP))); gl_FragColor=vec4(vec3(1.,.62,.2)*(1.+3.*m)*(.85+.3*n(vU*vec2(90.,50.))),1.); }`)); sun.position.copy(SUN);
const glow = mesh(new THREE.PlaneGeometry(22, 22), skin(`void main(){ float r=length(vU-.5)*2.; gl_FragColor=vec4(vec3(1.,.55,.2)*.55*pow(max(0.,1.-r),4.),1.); }`, {}, { ...glass, blending: THREE.AdditiveBlending }), space, false, false); glow.position.copy(SUN);
const moon = sphere(RM, skin(`uniform sampler2D m; void main(){ float d=dot(normalize(vN),normalize(uS-vP)); gl_FragColor=vec4(texture2D(m,vU).rgb*(vec3(.012,.015,.024)+vec3(1.7,1.6,1.45)*max(0.,d)),1.); }`, { m: await map('moon.jpg') }));
const earth = sphere(1, skin(`uniform sampler2D m; void main(){ vec3 V=normalize(cameraPosition-vP),L=normalize(uS-vP),A=normalize(uM-uS),q=vP-uM; float d=dot(q,A),r=length(q-A*d);
  float lit=d<0.?1.:smoothstep(${RM}-d*${(RS - RM) / 16},${RM}+d*${(RS + RM) / 16},r), day=smoothstep(-.12,.5,dot(vN,L)), rim=pow(1.-max(0.,dot(vN,V)),3.);
  gl_FragColor=vec4((texture2D(m,vU).rgb*vec3(1.15,1.1,1.05)+vec3(.2,.45,1.)*rim)*day*mix(.012,1.,pow(lit,1.6))+vec3(.004,.008,.02)+vec3(.02,.05,.13)*rim,1.); }`, { m: await map('earth.jpg') })); earth.rotation.order = 'ZYX'; earth.rotation.z = .3;
const orbit = mesh(new THREE.TorusGeometry(FAR, .006, 6, 200), new THREE.MeshBasicMaterial({ color: 0x7f9fd8, opacity: .45, ...glass }), space, false, false); orbit.rotation.x = Math.PI / 2; orbit.position.y = .3;
/* the two shadows as cones that start at the moon and point away from the sun: umbra (no sun at all) black, penumbra (part of the sun) a thin blue haze */
const shade = new THREE.Group(); space.add(shade);
const cone = (r, L, c, a) => { const m = mesh(new THREE.CylinderGeometry(r, RM * 1.02, L, 64, 1, true).translate(0, L / 2, 0).rotateX(Math.PI / 2), skin(`uniform vec4 c; void main(){ gl_FragColor=vec4(c.rgb,c.a*pow(1.-vU.y,.6)); }`, { c: { value: new THREE.Vector4(...c, a) } }, { ...glass, side: THREE.DoubleSide }), shade, false, false); return m; };
cone(RM + 4.2 * (RS + RM) / 16, 4.2, [.16, .26, .55], .2).renderOrder = 1; cone(.004, RM * 16 / (RS - RM), [0, 0, 0], .85).renderOrder = 2;

/* ---------- the view from the ground ---------- the sky is one painted picture; o = where the moon is, in radii of the sun */
const o = { value: 2 }, day = { value: 1 };
mesh(new THREE.PlaneGeometry(120, 60), skin(`uniform float o,day; void main(){ vec2 p=(vU-.5)*vec2(120.,60.)/3.3-vec2(1.9,1.5); float r=length(p),q=length(p-vec2(o,0.)),e=clamp((vU.y-.27)*3.,0.,1.),dark=1.-smoothstep(.0,.34,day);
  vec3 sky=mix(vec3(.30,.46,.66),vec3(.05,.16,.42),e)*day+(vec3(.5,.2,.07)*exp(-e*9.)+vec3(.05,.07,.15)*exp(-e*3.)+vec3(.004,.008,.024))*dark;
  float in_moon=smoothstep(1.035,1.055,q), ray=.5+.85*n(p/r*2.3+40.)+.35*n(p/r*9.+90.), total=1.-smoothstep(.05,.3,o);
  vec3 cor=vec3(.86,.93,1.)*(1.5*exp(-(r-1.)*5.5)+.42*pow(max(r,1.),-2.6)*ray*ray)*total;
  vec3 disc=vec3(1.,.9,.66)*4.*smoothstep(1.01,.99,r), pink=vec3(1.,.12,.2)*2.*exp(-abs(r-1.05)*70.)*smoothstep(.62,.8,n(p/r*6.+9.))*total;
  float b=length(p-vec2(-1.02,.0)), bead=smoothstep(.03,.07,o)*(1.-smoothstep(.12,.45,o));
  gl_FragColor=vec4(sky+(cor+disc+pink)*in_moon+vec3(1.,.9,.7)*day*.35*exp(-max(0.,r-1.)*1.6)+vec3(1.,.95,.85)*bead*(9.*exp(-b*b*40.)+.5*exp(-b*3.)),1.); }`, { o, day }), land, false, false).position.set(0, 12, -60);
const ink = new THREE.MeshBasicMaterial(), far = new THREE.MeshBasicMaterial();
const ridge = (z, y, f, h, m) => { const s = new THREE.Shape().moveTo(-60, -20); for (let x = -60; x <= 60; x += .25) s.lineTo(x, y + h * (Math.sin(x * f + z) + .5 * Math.sin(x * f * 2.3 + 1) + .12 * Math.sin(x * f * 9))); s.lineTo(60, -20); const g = mesh(new THREE.ShapeGeometry(s), m, land, false, false); g.position.z = z; };
ridge(-40, -2.6, .16, 1.1, far); ridge(-1, -1.35, .3, .12, ink);
const B = new Builder();                                                   // people on the hill, small and black; one looks through a telescope with a filter
for (const [x, s] of [[-2.9, 1], [-2.45, .8], [-.55, .95]]) { B.push(M4(x, -1.5, 0, 0, 0, 0, s, s, s)); B.add(cyl(.075, .13, .62, 12), M4(0, .4, 0), {}); B.add(ball(.1), M4(.02, .82, 0), {}); B.pop(); }
B.add(cyl(.05, .07, .7, 12), M4(-.08, -.55, 0, 0, 0, -.9), {}); for (const a of [-.35, 0, .35]) B.add(cyl(.014, .014, .8, 6), M4(-.08 + a * .4, -.95, 0, 0, 0, a), {}); B.mesh({ mat: ink, parent: land });

/* ---------- movement ---------- seen from the north the moon goes round anticlockwise; from the north side of the earth it enters the sun's disc from the right */
const angle = K([[0, -1.15], [SHADOW, -.1], [SIZES, .035], [LEN, .035]]), slide = K([[GROUND, 1.8], [TOTAL - .25, .16], [TOTAL + .1, .03], [LEN, -.03]]);
function animate(t) {
  const a = t < SIZES ? angle(t) : 0, d = V3(); MOON.set(-FAR * Math.cos(a), .3, FAR * Math.sin(a)); moon.position.copy(MOON); moon.rotation.y = a; earth.rotation.y = 1.15 + t * .05;
  shade.position.copy(MOON); shade.lookAt(d.copy(MOON).multiplyScalar(2).sub(SUN)); earth.visible = t < SIZES; shade.visible = earth.visible && t >= SHADOW; orbit.visible = t < SHADOW;
  o.value = slide(t); day.value = Math.pow(Math.min(1, Math.max(0, (o.value - .045) / 1.8)), .55); ink.color.setRGB(.004, .005, .01).lerp(new THREE.Color(.03, .05, .06), day.value); far.color.setRGB(.012, .014, .03).lerp(new THREE.Color(.10, .17, .24), day.value);
}

/* ---------- words ---------- */
const LOW = [50, 88], SMALL = { size: 3, at: [50, 5], color: '#b5c1d6' };
say('月球走到太阳和地球中间', .3, SHADOW, { at: LOW });
say('它的影子落在地球上', SHADOW + .15, SIZES, { at: LOW });
say('太阳的直径和距离，都约是月球的 400 倍', SIZES + .15, GROUND, { at: [50, 82] });
say('所以看上去一样大', SIZES + 1.8, GROUND, { at: [50, 91], color: '#ffd27a' });
say('站在本影里的人，会看到', GROUND + .15, TOTAL - .1, { at: [27, 30] });
say('日全食', TOTAL + .3, LEN + 1, { at: [27, 34], size: 13, css: 'letter-spacing:.12em' });
say('示意图：大小和距离未按真实比例', .3, GROUND, SMALL);
say('时间已加快 · 偏食阶段看太阳，必须戴日食眼镜', GROUND + .15, TOTAL + .1, SMALL);
const label = (s, a, b, at, color) => say(s, a, b, { at, size: 4.2, color });                   // these hang on things in space
label('太阳', .5, SHADOW, () => [SUN.x, SUN.y - 2.6, SUN.z]);
label('月球', .5, SHADOW, () => [MOON.x, MOON.y + .5, MOON.z]);
label('地球', .5, SHADOW, () => [0, 1.35, 0]);
label('本影：全被挡住', SHADOW + .5, SIZES, () => [-2.2, .33, 0]);
label('半影：挡住一部分', SHADOW + .9, SIZES, () => [-2.3, 1.02, 0], '#a9c4ff');

/* ---------- camera ---------- */
const swing = K([[SIZES, -5.5, 2.6, 13.5], [SIZES + 1.2, -1.5, 1.6, 6.5], [GROUND - .5, -.4, .35, .72], [GROUND, -.4, .35, .62]]);
const SHOTS = [
  { a: 0, b: SHADOW, show: [space], f: t => ({ pos: [mix(.6, 0, t / SHADOW), 3.4, mix(9.6, 9, t / SHADOW)], look: [-6, .1, -1], fov: 53, aperture: 0 }) },
  { a: SHADOW, b: SIZES, show: [space], f: t => { const u = smooth(SHADOW, SIZES - .5, t); return { pos: [mix(-5.2, -4.7, u), mix(2, 1.7, u), mix(4.4, 3.4, u)], look: [-1.35, .1, 0], fov: 32, aperture: 0 }; } },
  { a: SIZES, b: GROUND, show: [space], f: t => ({ ...both(swing(t), SUN, MOON), aperture: 0, shutter: .2, bloom: .3 }) },
  { a: GROUND, b: LEN, show: [land], f: t => ({ pos: [0, .6, mix(11, 10, smooth(GROUND, LEN, t))], look: [0, 1.4, 0], fov: 32, aperture: 0, bloom: .3 }) }];
run({ LEN, SHOTS, animate, heroSize: 1.8, hero: t => t < SIZES ? MOON.toArray() : t < GROUND ? SUN.toArray() : [1.5, 4, -58], fade: t => smooth(0, .3, t) });
