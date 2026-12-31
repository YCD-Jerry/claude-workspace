
/* ------------------------------------------------------------------ *
 *  Wool: where the curls sit on the body
 * ------------------------------------------------------------------ */
const bodyAt = d => { const n = BODY.n, k = Math.pow(Math.pow(Math.abs(d.x / BODY.a), n) + Math.pow(Math.abs(d.y / BODY.b), n) + Math.pow(Math.abs(d.z / BODY.c), n), -1 / n); return d.clone().multiplyScalar(k); };
const bodyNormal = p => { const n = BODY.n, f = (v, a) => Math.sign(v) * Math.pow(Math.abs(v / a), n - 1) / a; return V3(f(p.x, BODY.a), f(p.y, BODY.b), f(p.z, BODY.c)).normalize(); };
const HEAD = V3(11.4, 1.0, 0), NECK = V3(7.8, .1, 0), HEAD_S = 1.24;
const headAt = d => { d = d.clone().normalize(); const g = (x, y, z, w) => { const l = Math.hypot(x, y, z), c = clamp((d.x * x + d.y * y + d.z * z) / l, -1, 1), a = Math.acos(c); return Math.exp(-a * a / w); };
  const r = 3.0 + .62 * g(.93, -.36, 0, .17) + .2 * (g(.62, -.42, .66, .2) + g(.62, -.42, -.66, .2)) - .1 * g(1, .16, 0, .05); return V3(d.x * r * 1.0, d.y * r * .97, d.z * r * 1.05); };
const CURLS = [], HEAD_CURLS = [];
{ const n = 1500, gold = PI * (3 - Math.sqrt(5));
  for (let i = 0; i < n; i++) { const y = 1 - 2 * (i + .5) / n, r = Math.sqrt(1 - y * y), a = i * gold, d = V3(Math.cos(a) * r, y * .92, Math.sin(a) * r), p = bodyAt(d), N = bodyNormal(p); p.y += BODY.y;
    const q = Math.hypot(p.x, p.z); if (p.y > 0 && q < TOWN_R + .1) continue; if (p.y < -4.4 && q < 4) continue; const top = smooth(2.2, 3.4, p.y); if (p.x > 7.6 && Math.hypot(p.y - .4, p.z) < 2.1) continue;
    CURLS.push({ p: p.addScaledVector(N, rr(-.24, .1) - top * .25), n: N, s: rr(.62, 1.04) * (1 - .25 * top) }); }
  for (let i = 0; i < 74; i++) { const a = (i + rr(-.3, .3)) / 74 * TAU, r = TOWN_R + rr(-.05, .5) + (i % 2) * .35, x = Math.cos(a) * r, z = Math.sin(a) * r; if (Math.abs(((a / DEG - POND_A + 540) % 360) - 180) < 5) continue; CURLS.push({ p: V3(x, terrain(x, z) - .12 + rr(-.1, .12), z), n: V3(Math.cos(a) * .7, 1, Math.sin(a) * .7).normalize(), s: rr(.36, .58) }); }
  for (let i = 0; i < 26; i++) { const t = (i + .5) / 26, p = Math.acos(1 - 2 * t), a = i * 2.4, d = V3(Math.sin(p) * Math.cos(a), Math.cos(p), Math.sin(p) * Math.sin(a)); CURLS.push({ p: V3(-9.4, .9, 0).addScaledVector(d, .95), n: d, s: .72 }); }
  const m = 150; for (let i = 0; i < m; i++) { const y = 1 - 2 * (i + .5) / m, r = Math.sqrt(1 - y * y), a = i * gold, d = V3(Math.cos(a) * r, y, Math.sin(a) * r); const line = d.x - .62 * smooth(-.1, .95, d.y) + .22 * smooth(.2, -.9, d.y) - .1 * Math.cos(d.z * 7); if (line > .06) continue; const hp = headAt(d), hd = Math.hypot(hp.x + .55, hp.y - 1.15, Math.abs(hp.z) - 2.7); if (hd < 1.0) continue;
    HEAD_CURLS.push({ p: headAt(d).multiplyScalar(.985), n: d, s: rr(.66, .9) }); }
}

/* ------------------------------------------------------------------ *
 *  Height map: what falling paper can land on (in rig space)
 * ------------------------------------------------------------------ */
const HN = 440, HS = HN / (2 * MAP), heights = new Float32Array(HN * HN).fill(-99);
const stampTriangles = B => { const p = B.p, I = B.i; for (let t = 0; t < I.length; t += 3) {
  const a = I[t] * 3, b = I[t + 1] * 3, c = I[t + 2] * 3, ax = (p[a] + MAP) * HS, az = (p[a + 2] + MAP) * HS, bx = (p[b] + MAP) * HS, bz = (p[b + 2] + MAP) * HS, cx = (p[c] + MAP) * HS, cz = (p[c + 2] + MAP) * HS, D = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz); if (Math.abs(D) < 1e-6) continue;
  const x0 = Math.max(0, Math.ceil(Math.min(ax, bx, cx) - .5)), x1 = Math.min(HN - 1, Math.floor(Math.max(ax, bx, cx) + .5)), z0 = Math.max(0, Math.ceil(Math.min(az, bz, cz) - .5)), z1 = Math.min(HN - 1, Math.floor(Math.max(az, bz, cz) + .5));
  for (let z = z0; z <= z1; z++) for (let x = x0; x <= x1; x++) { const u = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / D, v = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / D, w = 1 - u - v; if (u < -.02 || v < -.02 || w < -.02) continue; const h = u * p[a + 1] + v * p[b + 1] + w * p[c + 1], k = z * HN + x; if (h > heights[k]) heights[k] = h; } } };
stampTriangles(ground); stampTriangles(solid);
const groundOnly = new Float32Array(HN * HN); for (let j = 0; j < HN; j++) for (let i = 0; i < HN; i++) { const x = (i + .5) / HS - MAP, z = (j + .5) / HS - MAP; groundOnly[j * HN + i] = Math.hypot(x, z) < 8 ? terrain(x, z) : 2.4; }
const blurred = Float32Array.from(heights, (h, k) => Math.max(0, Math.min(1.6, h - groundOnly[k]))); { const t = new Float32Array(HN * HN), R = 7; for (let pass = 0; pass < 2; pass++) { for (const [src, dst, s, o] of [[blurred, t, 1, HN], [t, blurred, HN, 1]]) for (let j = 0; j < HN; j++) { let q = 0; for (let i = -R; i < HN; i++) { if (i + R < HN) q += src[j * o + (i + R) * s]; if (i - R - 1 >= 0) q -= src[j * o + (i - R - 1) * s]; if (i >= 0) dst[j * o + i * s] = q / (2 * R + 1); } } } }
for (const c of CURLS) if (c.n.y > -.1) { const R = c.s * .92, x0 = Math.max(0, Math.floor((c.p.x - R + MAP) * HS)), x1 = Math.min(HN - 1, Math.ceil((c.p.x + R + MAP) * HS)), z0 = Math.max(0, Math.floor((c.p.z - R + MAP) * HS)), z1 = Math.min(HN - 1, Math.ceil((c.p.z + R + MAP) * HS));
  for (let j = z0; j <= z1; j++) for (let i = x0; i <= x1; i++) { const dx = (i + .5) / HS - MAP - c.p.x, dz = (j + .5) / HS - MAP - c.p.z, d = R * R - dx * dx - dz * dz; if (d > 0) { const h = c.p.y + Math.sqrt(d), k = j * HN + i; if (h > heights[k]) heights[k] = h; } } }
const heightAt = (x, z) => { const i = Math.floor((x + MAP) * HS), j = Math.floor((z + MAP) * HS); return i < 0 || j < 0 || i >= HN || j >= HN ? -99 : heights[j * HN + i]; };

/* ------------------------------------------------------------------ *
 *  Renderer and shared shader code
 * ------------------------------------------------------------------ */
const renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: CAPTURE });
document.body.appendChild(renderer.domElement); const canvas = renderer.domElement;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; renderer.toneMapping = THREE.NoToneMapping; renderer.info.autoReset = false;
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(27, 1, 6, 400), rig = new THREE.Group(); scene.add(rig);

const maskTex = (() => { const n = 256, d = new Float32Array(n * n * 4); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const x = (i + .5) / n * 2 * MAP - MAP, z = (j + .5) / n * 2 * MAP - MAP, k = (j * n + i) * 4, q = Math.min(HN - 1, Math.floor((z + MAP) * HS)) * HN + Math.min(HN - 1, Math.floor((x + MAP) * HS)); d[k] = pathMask(x, z); d[k + 1] = Math.exp(-blurred[q] * 1.15); d[k + 2] = groundOnly[q]; d[k + 3] = 1; }
  const t = new THREE.DataTexture(d, n, n, THREE.RGBAFormat, THREE.FloatType); t.magFilter = t.minFilter = THREE.LinearFilter; t.needsUpdate = true; return t; })();
const poolRT = new THREE.WebGLRenderTarget(256, 256, { type: THREE.HalfFloatType, depthBuffer: false });
const U = { uRigInv: { value: new THREE.Matrix4() }, uPow: { value: power }, uPool: { value: poolRT.texture }, uMask: { value: maskTex }, uAtlas: { value: makeAtlas() }, uT: { value: 0 }, uFlash: { value: 0 } };

const NOISE = `
float h31(vec3 p){p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);return fract((p.x+p.y)*p.z);}
vec3 h33(vec3 p){p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);return fract((p.xxy+p.yxx)*p.zyx);}
float n3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fb(vec3 p){return n3(p)*.5+n3(p*2.03+7.)*.27+n3(p*4.1+3.)*.15+n3(p*8.3)*.08;}
vec3 bumpN(vec3 P,vec3 N,float h){vec3 sx=dFdx(P),sy=dFdy(P),a=cross(sy,N),b=cross(N,sx);float d=dot(sx,a);vec3 g=sign(d)*(dFdx(h)*a+dFdy(h)*b);return normalize(abs(d)*N-g);}
`;
const POOL = `
uniform sampler2D uPool,uMask; uniform float uFlash;
vec3 pools(vec3 p,vec3 n,out float ao){ vec2 q=(p.xz+n.xz*.25)/${(2 * MAP).toFixed(1)}+.5; vec4 m=texture2D(uMask,q); float up=p.y-m.b; vec2 e=smoothstep(vec2(.5),vec2(.46),abs(q-.5));
  ao=mix(mix(m.g,1.,smoothstep(0.,1.2,up)),1.,step(up,-.6)); vec3 l=texture2D(uPool,q).rgb*e.x*e.y*exp(-max(0.,up)*.9-max(0.,-up)*.5)*(.72+.5*clamp(n.y,-.3,1.))*.62; return l/(1.+.55*max(l.r,l.g)); }
`;
/* Add our own shading to a standard three.js material. */
function patch(mat, o) {
  mat.onBeforeCompile = s => { Object.assign(s.uniforms, U, o.uniforms || {});
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nuniform mat4 uRigInv; varying vec3 vT,vTN; ${o.vp || ''}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${o.v || ''}\n{ mat4 mm=uRigInv*modelMatrix;\n#ifdef USE_INSTANCING\nmm=mm*instanceMatrix;\n#endif\nvT=(mm*vec4(transformed,1.)).xyz; vTN=normalize(mat3(mm)*objectNormal); }`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vT,vTN; uniform float uT; uniform float uPow[${G_COUNT}];\n${NOISE}${POOL}${o.fp || ''}`);
    for (const k in o.f) s.fragmentShader = s.fragmentShader.replace(`#include <${k}>`, `#include <${k}>\n${o.f[k]}`); };
  mat.customProgramCacheKey = () => o.key; return mat;
}
const townMat = patch(new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide, envMapIntensity: .35 }), { key: 'town',
  vp: `attribute vec4 aA; attribute vec3 aL; flat varying vec4 vA; varying vec3 vL;`, v: `vA=aA; vL=aL;`,
  fp: `flat varying vec4 vA; varying vec3 vL; uniform sampler2D uAtlas; float gR,gM,gB,gS; vec3 gE;`,
  f: { color_fragment: `{ int ty=int(vA.x+.5); float pw=uPow[int(vA.y+.5)],fw=length(fwidth(vL)),ao; vec3 c=diffuseColor.rgb,N=normalize(vTN); gR=vA.z; gM=0.; gB=0.; gE=vec3(0.); gS=0.; vec3 lt=pools(vT,N,ao);
    if(ty==0){ gM=vA.w; c*=.9+.2*n3(vL*14.); }
    else if(ty==1){ c*=.82+.3*n3(vL*vec3(24.,5.,24.)); gR+=.1*n3(vL*30.); }
    else if(ty==2){ float n=fb(vL*3.2); c*=.78+.4*n; c*=mix(.72,1.,smoothstep(0.,.35,vT.y-texture2D(uMask,vT.xz/${(2 * MAP).toFixed(1)}+.5).b)); gR=.85; gB=.004*n; }
    else if(ty==3){ vec2 q=vec2(vL.x+vL.z,vL.y)/vec2(.2,.1); if(abs(N.y)>.6)q=vL.xz/.17; q.x+=.5*mod(floor(q.y),2.); vec2 f=abs(fract(q)-.5); float m=smoothstep(.49,.42,max(f.x,f.y)),k=clamp(1.5-fw*12.,0.,1.); c*=mix(1.,(.78+.4*h31(vec3(floor(q),5.)))*mix(.55,1.,m),k); c*=.84+.3*n3(vL*17.); gB=.006*m*k; gR=.8; }
    else if(ty==4){ float a=vL.x/.088,row=vL.y/.11,f=fract(a),hump=sqrt(max(0.,1.-pow(abs(f-.5)*2.6,2.))),k=clamp(1.5-fw*9.,0.,1.),st=fract(row); c*=mix(1.,(.42+.8*hump)*(.8+.35*h31(vec3(floor(a),floor(row),vL.z)))*mix(.62,1.,smoothstep(0.,.22,st)),k); gB=(.03*hump+.007*st)*k; gR=.42; c+=vec3(.012,.016,.022)*hump; }
    else if(ty==5||ty==11){ gS=1.; gR=.86; float n=fb(vL*5.); gB=.03*n+.007*n3(vL*33.); c*=.9+.14*n;
      if(ty==11){ float pm=texture2D(uMask,vT.xz/${(2 * MAP).toFixed(1)}+.5).r; if(pm>.03){ vec2 q=vL.xz*7.6,g=floor(q); float a=9.,b=9.; vec2 id=g; for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){ vec2 o=g+vec2(i,j),r=h33(vec3(o,4.)).xy; float d=length(o+.15+.7*r-q); if(d<a){b=a;a=d;id=o;}else if(d<b)b=d; }
        float s=smoothstep(.03,.24,b-a),dust=smoothstep(.36,.66,fb(vL*2.1+3.)+(1.-pm)*.5); vec3 cob=mix(vec3(.17,.15,.15),vec3(.36,.31,.28),h31(vec3(id,7.)))*mix(.42,1.,s); float k=clamp(pm*1.3-dust,0.,1.)*mix(.7,1.,s); c=mix(c*mix(1.,.86,pm),cob,k*.82); gB=mix(gB,gB*.5+.016*s,pm); gR=mix(gR,.6,k); gS=1.-k; } } }
    else if(ty==6){ vec2 u=vL.xy,q=vec2(u.x*vL.z,u.y); float sty=floor(vA.z),cell=sty<.5?.24:.2; vec2 g=abs(fract(q/cell+(sty<.5?0.:.0))-.5); float bar=sty<.5?min(.5-g.x,.5-g.y):min(abs(fract((q.x+q.y)/cell)-.5),abs(fract((q.x-q.y)/cell)-.5)); float px=fwidth(q.x)/cell+.001; float w=smoothstep(.07-px,.07+px,bar); w=mix(w,.8,clamp(px*3.-.6,0.,1.)); float edge=smoothstep(0.,.05,min(min(u.x,1.-u.x)*vL.z,min(u.y,1.-u.y)));
      vec2 h=(u-vec2(.5,.38))*vec2(1.2,1.); float glow=.45+.95*exp(-dot(h,h)*5.)+.12*n3(vec3(q*30.,1.)); gE=c*glow*1.15*vA.w*pw*w*edge; c=mix(vec3(.05,.02,.012),vec3(.09,.07,.055),w); gR=.6; }
    else if(ty==7){ float g=n3(vL*vec3(40.,9.,40.)); c*=.6+.7*g; gR=.75; gB=.004*g; }
    else if(ty==8){ c*=.75+.5*n3(vL*40.); gE=c*.07; gR=.7; }
    else if(ty==9){ float w=0.; for(int k=0;k<12;k++){ vec3 r=h33(vec3(float(k),1.,6.)); float d=abs(length(vL.xz-vec2(${PX.toFixed(3)},${PZ.toFixed(3)})-(r.xy-.5)*2.2)-.3-1.2*r.z); w+=smoothstep(.012+fw,.002,d)*smoothstep(.42,.6,n3(vec3(vL.xz*1.7,float(k)*3.))); } float n=fb(vL*2.4); c=mix(c*vec3(.3,.46,.6)*(.6+.8*n),vec3(.75,.84,.92),clamp(w*.65+.25*smoothstep(.5,.8,n),0.,1.)); gR=.08+.3*min(w,1.)+.2*n; }
    else if(ty==10){ gE=c*vA.w*pw*(vA.z<0.?1.:.8+.25*sin(6.2832*(uT*.25+vA.z*5.))); c=c*.15; gR=.3; }
    else if(ty==12){ float a=texture2D(uAtlas,vL.xy).r; if(a<.35)discard; c*=.9; gM=.35; gR=.35; gE=c*.12; }
    else if(ty==13){ float a=atan(vL.z,vL.x),rib=abs(fract(a*2.546)-.5)*2.,fc=abs(dot(normalize(vNormal),normalize(vViewPosition))); float body=.35+1.1*pow(fc,1.6); vec3 hot=mix(c,vec3(1.,.55,.20),.42*pow(fc,3.)); gE=hot*body*mix(.62,1.,smoothstep(0.,.35,rib))*vA.w*pw*(.93+.07*sin(uT*7.54+vT.x*9.+vT.z*7.))*.62; c*=.45; gR=.6; }
    else if(ty==14){ float n=fb(vL*13.); c*=.72+.5*n; gB=.03*n; gR=.95; gS=.6; }
    c*=mix(.35,1.,ao); if(ty!=6&&ty!=10&&ty!=13) gE+=c*lt; diffuseColor.rgb=c; }`,
    roughnessmap_fragment: `roughnessFactor=gR;`, metalnessmap_fragment: `metalnessFactor=gM;`, normal_fragment_maps: `if(gB>0.) normal=bumpN(-vViewPosition,normal,gB);`,
    emissivemap_fragment: `totalEmissiveRadiance+=gE; if(gS>0.){ float rim=pow(1.-abs(dot(normal,normalize(vViewPosition))),3.); totalEmissiveRadiance+=gS*diffuseColor.rgb*vec3(.05,.065,.1)*(.3+rim); }` } });

/* Wool curls: every tuft is a little rosette wound from its middle. */
const WOOLF = o => ({ key: 'wool' + o, vp: `varying vec3 vO; varying float vSeed;`, v: `vO=position; vSeed=fract(sin(dot(instanceMatrix[3].xyz,vec3(12.9,78.2,37.7)))*437.5);
    { float th=acos(clamp(position.y,-1.,1.)),ph=atan(position.z,position.x)/6.28318; float s=abs(fract(th*1.35-ph+vSeed)-.5)*2.; transformed*=1.+.075*(1.-s*s*s)-.05+.05*sin(position.x*5.+vSeed*40.)*sin(position.z*6.); }`,
  fp: `varying vec3 vO; varying float vSeed; float gB,gC; vec3 gE;`,
  f: { color_fragment: `{ vec3 o=normalize(vO); float th=acos(clamp(o.y,-1.,1.)),ph=atan(o.z,o.x)/6.28318; float q=th*1.35-ph+vSeed,s=abs(fract(q)-.5)*2.; float along=ph*6.28318*sin(th)*3.+floor(q)*7.; float fib=n3(vec3(fract(q)*9.,along*1.6,vSeed*50.)),fine=n3(vec3(fract(q)*26.,along*3.,vSeed*90.));
      float groove=smoothstep(1.,.62,s); gC=groove*mix(.75,1.,smoothstep(1.9,.9,th)); gB=.085*groove*(1.-.35*s)+.022*fib+.01*fine; vec3 c=diffuseColor.rgb*(.8+.16*fib+.14*fine)*mix(vec3(.60,.46,.36),vec3(1.),gC); c*=.94+.1*vSeed; float ao; vec3 lt=pools(vT,normalize(vTN),ao); gE=c*lt*.9; diffuseColor.rgb=c; }`,
    normal_fragment_maps: `normal=bumpN(-vViewPosition,normal,gB*1.15);`,
    emissivemap_fragment: `{ float rim=pow(1.-clamp(dot(normal,normalize(vViewPosition)),0.,1.),2.5); totalEmissiveRadiance+=gE+diffuseColor.rgb*(rim*vec3(.13,.10,.085)+vec3(.035,.022,.016)); }` } });
const woolMat = patch(new THREE.MeshStandardMaterial({ color: 0xfbf0df, roughness: .95, envMapIntensity: .45 }), WOOLF(''));

/* ------------------------------------------------------------------ *
 *  The room: painted into a cube map, already out of focus
 * ------------------------------------------------------------------ */
const VIEW_AZ = 38 * DEG;                      // the camera starts at this angle from +z towards +x
const WIN = { az: -4, el: .5, r: 15.5 };          // the moon window, in degrees from the first view direction
const toDir = (az, el) => { const a = az * DEG, e = el * DEG, x = Math.sin(a) * Math.cos(e), z = -Math.cos(a) * Math.cos(e), c = Math.cos(VIEW_AZ), s = Math.sin(VIEW_AZ); return V3(x * c + z * s, Math.sin(e), -x * s + z * c); };
const roomMat = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, vertexShader: `varying vec3 vD; void main(){ vD=(modelMatrix*vec4(position,1.)).xyz-cameraPosition; gl_Position=projectionMatrix*viewMatrix*modelMatrix*vec4(position,1.); }`, fragmentShader: NOISE + `varying vec3 vD;
  float disc(vec2 p,float r,float s){ return smoothstep(r+s,r-s,length(p)); }
  void main(){ vec3 d=normalize(vD); float c0=${Math.cos(VIEW_AZ).toFixed(5)},s0=${Math.sin(VIEW_AZ).toFixed(5)}; vec3 q=vec3(d.x*c0-d.z*s0,d.y,d.x*s0+d.z*c0); float az=degrees(atan(q.x,-q.z)),el=degrees(asin(q.y)); vec2 p=vec2(az,el);
   vec3 c=mix(vec3(.020,.010,.012),vec3(.044,.015,.014),smoothstep(-20.,24.,el)); c*=.75+.5*fb(vec3(p*.07,1.)); c+=vec3(.075,.018,.006)*exp(-pow((el-2.)/13.,2.))*(.5+.5*cos(radians(az*2.+60.)));
   { float w=mod(az+17.,34.)-17.; if(abs(az)>36.){ vec2 u=abs(vec2(w,el-6.)); float in_=smoothstep(.6,-.6,max(u.x-10.,u.y-15.)); vec2 g=abs(fract(vec2(w,el)/3.4)-.5); float bar=smoothstep(.30,.44,max(g.x,g.y)); c=mix(c,mix(vec3(.17,.062,.020),vec3(.028,.009,.006),bar)*(.5+.6*exp(-dot(u,u)*.006)),in_*.85); } }
   vec2 w=p-vec2(${WIN.az.toFixed(1)},${WIN.el.toFixed(1)}); float R=${WIN.r.toFixed(1)},L=length(w);
   vec3 night=mix(vec3(.055,.095,.20),vec3(.012,.026,.085),smoothstep(-13.,15.,w.y)); vec2 mo=w-vec2(-8.4,-2.2); night+=vec3(.30,.33,.38)*disc(mo,1.75,.35)*(.8+.3*n3(vec3(mo*1.1,3.)))+vec3(.045,.065,.11)*exp(-length(mo)*.20);
   float hill=-8.4+2.4*sin(w.x*.21+1.)+1.4*sin(w.x*.47); night=mix(night,vec3(.040,.066,.125),smoothstep(.8,-.8,w.y-hill)); float ro=-9.5+1.6*abs(sin(w.x*.33+.6)); night=mix(night,vec3(.020,.024,.045),smoothstep(.5,-.5,w.y-ro));
   for(int k=0;k<14;k++){ vec3 r=h33(vec3(float(k),9.,2.)); night+=vec3(1.,.45,.13)*.22*disc(w-vec2((r.x-.5)*26.,-10.8+r.y*2.2),.35+.35*r.z,.12); }
   float bars=min(abs(abs(w.x)-5.2),abs(abs(w.y)-5.2)); float inner=max(abs(w.x),abs(w.y)); bars=inner<5.2?9.:bars; bars=min(bars,abs(inner-5.2)); night=mix(vec3(.034,.012,.008),night,smoothstep(.22,.62,bars)); c=mix(c,night,smoothstep(.4,-.4,L-R)); c=mix(c,vec3(.085,.027,.014)*(1.+.5*w.y/R),smoothstep(1.4,.8,abs(L-R-1.1)));
   for(int k=0;k<74;k++){ vec3 r=h33(vec3(float(k),3.,8.)); vec2 o; float Q,I; vec3 lc=mix(vec3(1.,.42,.10),vec3(1.,.70,.32),r.z);
    if(k<34){ float v=float(k)/33.; o=vec2(-58.+v*116.,15.-4.*abs(sin(v*12.566))+r.y*.7); Q=.55+.3*r.x; I=.42; } else { o=vec2((r.x-.5)*360.,-9.+r.y*20.); if(length(o-vec2(${WIN.az.toFixed(1)},${WIN.el.toFixed(1)}))<R+4.) o.x+=48.; Q=.7+1.1*r.z; I=.17; }
    float dd=abs(az-o.x); dd=min(dd,360.-dd)*cos(radians(el)); float l=length(vec2(dd,el-o.y)); c+=lc*I*smoothstep(Q,Q*.8,l)*(.6+.5*smoothstep(Q*.4,Q*.95,l)); }
   for(int k=0;k<9;k++){ float a=k==0?-27.:k==1?16.5:k==2?27.:k==3?-46.:float(k)*47.-120.; float e=k==0?6.:k==1?-1.5:k==2?3.:5.+3.*sin(float(k)*2.); float s=k==0?4.6:k==1?3.1:k==2?4.4:3.8; float dd=abs(az-a); dd=min(dd,360.-dd); vec2 u=vec2(dd,(el-e)*1.18)/s; float l=length(u); vec3 red=mix(vec3(.95,.10,.03),vec3(1.,.46,.13),exp(-dot(u,u)*2.2)); c=mix(c,red*(.62+.3*cos(dd*2.6/s*4.)*.3),smoothstep(1.06,.9,l)*.92); c+=vec3(.30,.05,.015)*exp(-l*1.5)*.55; c=mix(c,vec3(.32,.17,.05),smoothstep(.12,-.05,max(abs(dd)-s*.42,abs(abs(el-e)-s*.86)-.35))*.8); }
   gl_FragColor=vec4(c,1.); }` });
const roomRT = new THREE.WebGLCubeRenderTarget(1024, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
{ const s = new THREE.Scene(); s.add(new THREE.Mesh(new THREE.SphereGeometry(50, 48, 32), roomMat)); new THREE.CubeCamera(1, 100, roomRT).update(renderer, s);
  const card = (x, y, z, w, h, c, i) => { const m = new THREE.Mesh(plane(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(i), side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); };   // softboxes seen only in reflections
  card(-26, 14, 30, 15, 12, 0xffa65c, 6); card(24, 20, -26, 12, 16, 0x7fa2ff, 3); card(4, 38, 6, 26, 12, 0xffdcb4, 1.2); card(34, 8, 18, 5, 18, 0xffb87a, 2.4);
  const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromScene(s, .015, .1, 100).texture; pm.dispose(); }
scene.environmentIntensity = .7;
const backdrop = new THREE.Mesh(new THREE.SphereGeometry(200, 48, 32), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { t: { value: roomRT.texture }, k: { value: 1 } }, vertexShader: `varying vec3 vP; void main(){ vP=position; gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }`,
  fragmentShader: `varying vec3 vP; uniform samplerCube t; uniform float k; void main(){ vec3 d=normalize(vP); gl_FragColor=vec4(textureCube(t,d).rgb*k,1.); }` })); backdrop.renderOrder = 2; backdrop.frustumCulled = false; scene.add(backdrop);

/* ------------------------------------------------------------------ *
 *  Lights
 * ------------------------------------------------------------------ */
const shadowed = (l, x, y, z, s) => { l.position.set(x, y, z); l.castShadow = true; l.shadow.mapSize.set(2048, 2048); const c = l.shadow.camera; c.left = c.bottom = -s; c.right = c.top = s; c.near = 5; c.far = 100; l.shadow.normalBias = .05; l.shadow.bias = -.0004; l.shadow.radius = 4; l.shadow.autoUpdate = false; scene.add(l, l.target); return l; };
const keyLight = shadowed(new THREE.DirectionalLight(0xffc596, 1.75), -14, 27, 33, 18.5), moonLight = shadowed(new THREE.DirectionalLight(0x6f9dff, 3.4), 13, 25, -36, 18.5);
const hemi = new THREE.HemisphereLight(0x4f78d8, 0x35181a, 1.35); scene.add(hemi);
const heartLight = new THREE.PointLight(0xffa352, 60, 12, 1.7); heartLight.position.set(0, PAGODA_Y + 2.6, 0); rig.add(heartLight);
const sparkLight = new THREE.PointLight(0xffb45a, 0, 46, 1.6); sparkLight.position.set(1, 13, 3); rig.add(sparkLight);

/* ------------------------------------------------------------------ *
 *  Meshes of the town
 * ------------------------------------------------------------------ */
const mesh = (g, m, parent = rig, cast = true, receive = true) => { const o = new THREE.Mesh(g, m); o.castShadow = cast; o.receiveShadow = receive; o.frustumCulled = false; parent.add(o); return o; };
mesh(ground.geometry(), townMat, rig, false); mesh(solid.geometry(), townMat); mesh(deco.geometry(), townMat);
{ // light bulbs along every eave
  const g = new THREE.OctahedronGeometry(1, 1), n = g.attributes.position.count, A = new Float32Array(n * 4), m = new THREE.InstancedMesh(g, new THREE.ShaderMaterial({ uniforms: U, vertexShader: `attribute vec2 aI; varying vec3 vC; uniform float uPow[${G_COUNT}],uT; void main(){ vC=vec3(1.,.62,.24)*uPow[int(aI.x+.5)]*(1.5+.9*sin(uT*6.28318*.5+aI.y*40.)); gl_Position=projectionMatrix*viewMatrix*modelMatrix*instanceMatrix*vec4(position,1.); }`, fragmentShader: `varying vec3 vC; void main(){ gl_FragColor=vec4(vC+vec3(.05,.03,.02),1.); }` }), BULBS.length);
  const I = new Float32Array(BULBS.length * 2); BULBS.forEach((b, i) => { m.setMatrixAt(i, M4(b[0], b[1], b[2], 0, 0, 0, .019)); I[i * 2] = b[3]; I[i * 2 + 1] = rnd(); }); g.setAttribute('aI', new THREE.InstancedBufferAttribute(I, 2)); m.frustumCulled = false; rig.add(m); }

/* ------------------------------------------------------------------ *
 *  The sheep
 * ------------------------------------------------------------------ */
const woolGeo = (() => { const g = new THREE.SphereGeometry(1, 20, 12, 0, TAU, 0, PI * .82); return g; })();
function woolMesh(list, parent) {
  const m = new THREE.InstancedMesh(woolGeo, woolMat, list.length), q = new THREE.Quaternion(), up = V3(0, 1, 0), t = new THREE.Quaternion();
  list.forEach((c, i) => { q.setFromUnitVectors(up, c.n).multiply(t.setFromAxisAngle(up, rnd() * TAU)); m.setMatrixAt(i, new THREE.Matrix4().compose(c.p, q, V3(c.s, c.s * .86, c.s))); }); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; parent.add(m);
  // loose hairs that catch the light along the outline
  const P = [], N = [], I = [], a = V3(), b = V3(), s = V3(); for (const c of list) for (let k = 0; k < 26; k++) { a.set(rr(-1, 1), rr(-1, 1), rr(-1, 1)).normalize().addScaledVector(c.n, .75).normalize(); const p = c.p.clone().addScaledVector(a, c.s * .9), L = rr(.12, .34) * c.s; b.copy(a).add(V3(rr(-.7, .7), rr(-.7, .7), rr(-.7, .7))).normalize(); s.crossVectors(b, a).normalize().multiplyScalar(.011); const i = P.length / 3, mid = p.clone().addScaledVector(b, L * .6).addScaledVector(a, L * .12), tip = mid.clone().addScaledVector(b, L * .3).addScaledVector(s, 14 * L);
    for (const v of [p.clone().sub(s), p.clone().add(s), mid.clone().sub(s), mid.clone().add(s), tip]) { P.push(v.x, v.y, v.z); N.push(a.x, a.y, a.z); } I.push(i, i + 1, i + 2, i + 1, i + 3, i + 2, i + 2, i + 3, i + 4); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setIndex(I); mesh(g, fuzzMat, parent, false, true);
}
const fuzzMat = new THREE.MeshStandardMaterial({ color: 0xfff4e6, roughness: 1, side: THREE.DoubleSide, emissive: 0x1c130d, envMapIntensity: .5 }); fuzzMat.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal=normalize(vNormal);'); };   // a hair is lit like the curl it grows from
woolMesh(CURLS, rig);
{ const g = new THREE.SphereGeometry(1, 64, 48), P = g.attributes.position, d = V3(); for (let i = 0; i < P.count; i++) { d.fromBufferAttribute(P, i).normalize(); const p = bodyAt(d).multiplyScalar(.965); P.setXYZ(i, p.x, Math.min(p.y + BODY.y, 3), p.z); } g.computeVertexNormals(); mesh(g, new THREE.MeshStandardMaterial({ color: 0xa98a72, roughness: 1 })); }

const skin = patch(new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: .62, sheen: .6, sheenRoughness: .5, sheenColor: new THREE.Color(0xffd2b8), envMapIntensity: .55 }), { key: 'skin', vp: `varying vec3 vL;`, v: `vL=position;`, fp: `varying vec3 vL; float gB;`,
  f: { color_fragment: `{ float fw=length(fwidth(vL)),k=clamp(1.4-fw*18.,0.,1.),n=mix(.5,n3(vL*15.)*.6+n3(vL*31.)*.4,k); gB=.010*n; diffuseColor.rgb*=.94+.10*n; float ao; vec3 lt=pools(vT,normalize(vTN),ao); diffuseColor.rgb*=1.; }`, normal_fragment_maps: `normal=bumpN(-vViewPosition,normal,gB);`, emissivemap_fragment: `{ float rim=pow(1.-clamp(dot(normal,normalize(vViewPosition)),0.,1.),3.); totalEmissiveRadiance+=diffuseColor.rgb*(vec3(.045,.02,.013)+rim*vec3(.12,.06,.045)); }` } });
const painted = g => { if (!g.attributes.color) g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 3).fill(1), 3)); return g; };
const tint = (g, f) => { painted(g); const P = g.attributes.position, K = g.attributes.color, v = V3(), c = new THREE.Color(); for (let i = 0; i < P.count; i++) { f(c, v.fromBufferAttribute(P, i)); K.setXYZ(i, c.r, c.g, c.b); } return g; };
const CREAM = new THREE.Color(0xf6cfae), ROSE = new THREE.Color(0xec7f73), HOOF = new THREE.Color(0x3a231c);
const headRig = new THREE.Group(); headRig.position.copy(NECK); rig.add(headRig); const head = new THREE.Group(); head.position.copy(HEAD).sub(NECK); head.scale.setScalar(HEAD_S); headRig.add(head);
const std = (c, r, m = 0, o = {}) => new THREE.MeshPhysicalMaterial({ color: c, roughness: r, metalness: m, ...o });
const glyphGold = std(0xffc45a, .34, .55, { emissive: 0x6a3a08, envMapIntensity: 1.6 }), goldMat = std(0xe9ad42, .42, 1, { envMapIntensity: 1.1 }), redLacquer = std(0xa30f12, .3, 0, { clearcoat: 1, clearcoatRoughness: .1 }), silk = std(0xc3141a, .5, 0, { sheen: 1, sheenColor: new THREE.Color(0xff6a50), sheenRoughness: .35, side: THREE.DoubleSide });
const eyes = [], ears = [];
{
  const g = new THREE.SphereGeometry(1, 120, 90), P = g.attributes.position, d = V3(); for (let i = 0; i < P.count; i++) { const p = headAt(d.fromBufferAttribute(P, i)); P.setXYZ(i, p.x, p.y, p.z); } g.computeVertexNormals();
  tint(g, (c, v) => { v.normalize(); let k = 0; for (const s of [-1, 1]) { const a = Math.acos(clamp(v.dot(V3(.70, -.27, s * .66).normalize()), -1, 1)); k += Math.exp(-a * a / .035); } c.copy(CREAM).lerp(ROSE, clamp(k, 0, 1) * .62); const m = Math.acos(clamp(v.dot(V3(.93, -.42, 0).normalize()), -1, 1)); c.lerp(new THREE.Color(0xffe6d2), Math.exp(-m * m / .07) * .75); }); mesh(g, skin, head);
  const dark = std(0x120706, .06, 0, { clearcoat: 1, clearcoatRoughness: .03, envMapIntensity: 1.3 }), glint = new THREE.MeshBasicMaterial({ color: new THREE.Color(1.9, 1.75, 1.6) });
  for (const s of [-1, 1]) { const n = V3(.82, -.02, s * .57).normalize(), p = headAt(n), e = new THREE.Group(); e.position.copy(p).addScaledVector(n, -.1); e.quaternion.setFromRotationMatrix(new THREE.Matrix4().lookAt(n, V3(), V3(0, 1, 0))); head.add(e); eyes.push(e);
    const b = mesh(ball(.5, 36, 28), dark, e); b.scale.set(.9, 1.1, .5); const g1 = mesh(ball(.13, 14, 10), glint, e, false); g1.position.set(-.13, .22, .21); g1.scale.z = .35; const g2 = mesh(ball(.062, 12, 8), glint, e, false); g2.position.set(.16, -.16, .215); g2.scale.z = .35; }
  const on = (y, z, o = .02) => { const n = V3(Math.sqrt(Math.max(.05, 1 - y * y - z * z)), y, z); return headAt(n).addScaledVector(n.normalize(), o); };
  const nose = mesh(tint(new THREE.SphereGeometry(1, 28, 20), c => c.set(0xe0706c)), skin, head); nose.position.copy(on(-.29, 0, -.02)); nose.scale.set(.16, .19, .34);
  const lip = std(0x7a2f28, .6); mesh(tube([on(-.335, 0), on(-.385, 0), on(-.425, 0)], .035, 10, 8), lip, head, false); for (const s of [-1, 1]) mesh(tube([on(-.425, 0), on(-.47, s * .05), on(-.472, s * .115), on(-.43, s * .17)], .038, 16, 8), lip, head, false);
  for (const s of [-1, 1]) { // horns: a ram's spiral with growth rings
    const pts = [], N = 40; for (let i = 0; i <= N; i++) { const t = i / N, a = mix(70, 425, t) * DEG, r = mix(1.7, .62, Math.pow(t, .9)); pts.push(V3(-.55 + Math.cos(a) * r, 1.15 + Math.sin(a) * r * .98, s * (1.7 + 2.0 * Math.pow(t, .5)))); }
    const cu = new THREE.CatmullRomCurve3(pts), seg = 260, rad = 22, tg = new THREE.TubeGeometry(cu, seg, 1, rad), TP = tg.attributes.position, TN = tg.attributes.normal, cc = [], c1 = new THREE.Color(0xe7b36b), c2 = new THREE.Color(0x8a4c22), c = new THREE.Color(); for (let i = 0; i <= seg; i++) { const t = i / seg, R = .74 * Math.pow(1 - t, .6) + .05, rg = Math.pow(.5 + .5 * Math.cos(t * TAU * 21), 2), q = cu.getPointAt(t); for (let j = 0; j <= rad; j++) { const k = i * (rad + 1) + j, z = R * (1 - .1 * rg); TP.setXYZ(k, q.x + TN.getX(k) * z, q.y + TN.getY(k) * z, q.z + TN.getZ(k) * z); c.copy(c1).lerp(c2, rg * .75 + t * .25); cc.push(c.r, c.g, c.b); } }
    tg.setAttribute('color', new THREE.Float32BufferAttribute(cc, 3)); tg.computeVertexNormals(); mesh(tg, std(0xffffff, .36, 0, { vertexColors: true, clearcoat: .7, clearcoatRoughness: .2 }), head); const tip = mesh(ball(.1, 12, 10), std(0x9a5a2c, .4), head); tip.position.copy(pts[N]);
    const ear = new THREE.Group(); ear.position.set(.25, -.75, s * 2.75); head.add(ear); ears.push(ear); const eg = new THREE.SphereGeometry(1, 40, 28), E = eg.attributes.position; for (let i = 0; i < E.count; i++) { const x = E.getX(i), y = E.getY(i), z = E.getZ(i), w = Math.pow(Math.max(0, 1 - Math.pow(Math.abs(z), 2.4)), .5) * (1 - .25 * z); E.setXYZ(i, x * .17 + (1 - y * y) * -.0 - .24 * (1 - Math.min(1, y * y * 1.7)) * (x > 0 ? 1 : .55) * (1 - z * z), y * .62 * (.75 + .3 * w), (z + .85) * .98); } eg.computeVertexNormals();
    tint(eg, (c, v) => { const k = Math.exp(-(v.y * v.y / .07) - ((v.z - .85) ** 2) / .32) * (v.x > -.13 ? 1 : 0); c.copy(CREAM).lerp(ROSE, k * .7); }); const em = mesh(eg, skin, ear); em.scale.z = s; ear.userData.s = s; }
  woolMesh(HEAD_CURLS, head);
  // red silk pompom between the horns
  const pg = [], pm = V3(); for (let i = 0; i < 70; i++) { const y = 1 - 2 * (i + .5) / 70, r = Math.sqrt(1 - y * y), a = i * 2.39996; pg.push([Math.cos(a) * r, y, Math.sin(a) * r]); } const pom = new THREE.InstancedMesh(ball(.2, 9, 7), silk, 70); pg.forEach((p, i) => pom.setMatrixAt(i, M4(p[0] * .42, p[1] * .4, p[2] * .42, 0, 0, 0, rr(.85, 1.15)))); pom.position.set(1.35, 3.15, 0); pom.castShadow = true; head.add(pom);
  // collar, bow and bell
  const col3 = mesh(new THREE.TorusGeometry(2.9, .4, 16, 72), silk, headRig); col3.rotation.set(0, PI / 2, 0); col3.rotation.z = 0; col3.position.set(1.5, -.35, 0); col3.rotation.x = 0; col3.scale.set(1.05, 1, 1.25);
}
const bell = new THREE.Group(); bell.position.set(3.7, -3.35, 0); headRig.add(bell);
{ const b = mesh(lathe([[0, .72], [.2, .7], [.45, .56], [.6, .3], [.655, .06], [.7, .05], [.7, -.05], [.655, -.06], [.6, -.3], [.45, -.56], [.2, -.7], [0, -.72]].reverse(), 40), goldMat, bell); b.position.y = -.72; const slot = mesh(softBox(.09, .5, 1.1, .03), std(0x1a0d06, .8), bell, false); slot.position.set(0, -1.22, 0); slot.scale.set(1, .62, .9); const eye = mesh(new THREE.TorusGeometry(.13, .05, 8, 18), goldMat, bell); eye.position.y = .06;
  for (const s of [-1, 1]) { const l = mesh(new THREE.TorusGeometry(.42, .16, 12, 30), silk, bell); l.position.set(0, .2, s * .55); l.rotation.set(0, PI / 2 + s * .25, 0); l.scale.set(1.15, .72, .8); const t = mesh(softBox(.07, 1.15, .32, .03), silk, bell); t.position.set(.02, -.42, s * .72); t.rotation.x = -s * .42; } mesh(ball(.2, 16, 12), silk, bell).position.y = .2; }
for (const sx of [-1, 1]) for (const sz of [-1, 1]) { const g = lathe([[.0, 0], [1.2, 0], [1.3, .1], [1.32, .55], [1.22, .72], [1.17, .8], [1.14, 1.4], [1.3, 3.2], [0, 3.2]], 40); tint(g, (c, v) => c.copy(v.y < .74 ? HOOF : CREAM)); const l = mesh(g, skin); l.position.set(sx * 4.7, DECK_TOP, sz * 3.35); const cleft = mesh(softBox(.5, .6, .09, .03), std(0x140a07, .9), rig, false); cleft.position.set(sx * 4.7 + 1.12, DECK_TOP + .3, sz * 3.35); }

/* ------------------------------------------------------------------ *
 *  The cart: red lacquer, gold relief, four wooden wheels
 * ------------------------------------------------------------------ */
const wheels = [];
{
  const board = (hx, hz, r) => { const s = new THREE.Shape(); s.moveTo(-hx + r, -hz); s.lineTo(hx - r, -hz); s.quadraticCurveTo(hx, -hz, hx, -hz + r); s.lineTo(hx, hz - r); s.quadraticCurveTo(hx, hz, hx - r, hz); s.lineTo(-hx + r, hz); s.quadraticCurveTo(-hx, hz, -hx, hz - r); s.lineTo(-hx, -hz + r); s.quadraticCurveTo(-hx, -hz, -hx + r, -hz); return s; };
  const slab = (hx, hz, r, h, y, m, b = .12) => { const g = new THREE.ExtrudeGeometry(board(hx - b, hz - b, r), { depth: h - 2 * b, bevelEnabled: true, bevelSize: b, bevelThickness: b, bevelSegments: 4, curveSegments: 14 }); g.rotateX(-PI / 2); g.translate(0, y + b, 0); return mesh(g, m); };
  slab(7.6, 4.75, 2.2, DECK_H, DECK_TOP - DECK_H, redLacquer, .14); slab(7.78, 4.93, 2.3, .26, DECK_TOP - .3, goldMat, .1); slab(7.78, 4.93, 2.3, .22, DECK_TOP - DECK_H + .02, goldMat, .09); slab(7.42, 4.58, 2.1, .1, DECK_TOP - .03, std(0x6d0c0f, .4, 0, { clearcoat: .6 }), .04);
  for (const s of [1, -1]) { const face = new THREE.Group(); face.position.set(0, DECK_TOP - DECK_H / 2 - .02, s * 4.75); face.rotation.y = s > 0 ? 0 : PI; rig.add(face);
    [...'羊年大吉'].forEach((ch, i) => { const g = new THREE.ExtrudeGeometry(glyphPath(ch).toShapes(false), { depth: 60, bevelEnabled: true, bevelSize: 9, bevelThickness: 22, bevelSegments: 3, curveSegments: 5 }); g.translate(-500, -380, 0); const k = 1.32 / 1000; g.scale(k, k, k); mesh(g, glyphGold, face).position.x = (i - 1.5) * 1.42; });
    for (const q of [-1, 1]) for (const [ox, oy, R] of [[3.55, .1, .34], [4.15, -.14, .25]]) { const pts = []; for (let i = 0; i <= 26; i++) { const t = i / 26, a = t * 9.6, r = R * (1 - t * .82); pts.push(V3(q * (ox + Math.cos(a) * r), oy + Math.sin(a) * r, .02)); } pts.unshift(V3(q * (ox + R + .25), oy - .3, .02)); if (Math.abs(ox) < 3.9 || true) mesh(tube(pts, .045, 90, 8), goldMat, face, false); } }
  for (const sx of [-1, 1]) { const ax = mesh(cyl(.26, .26, 11.4, 18), std(0x4a2413, .6)); ax.rotation.x = PI / 2; ax.position.set(sx * 5.55, TABLE_Y + WHEEL_R, 0);
    for (const sz of [-1, 1]) { const w = new THREE.Group(); w.position.set(sx * 5.55, TABLE_Y + WHEEL_R, sz * 5.45); rig.add(w); wheels.push(w); const H = .42, R = WHEEL_R;
      const body = mesh(lathe([[0, -H], [R - .12, -H], [R - .02, -H + .06], [R, -H + .16], [R, H - .16], [R - .02, H - .06], [R - .12, H], [R - .3, H], [R - .36, H - .1], [.62, H - .1], [.56, H + .06], [.3, H + .1], [0, H + .1]], 72), redLacquer, w); body.rotation.x = sz * PI / 2;
      const ring = mesh(new THREE.TorusGeometry(R - .24, .055, 10, 72), goldMat, w); ring.position.z = sz * (H - .02); mesh(new THREE.TorusGeometry(.62, .05, 10, 40), goldMat, w).position.z = sz * (H + .02); mesh(ball(.27, 24, 16), goldMat, w).position.z = sz * (H + .1);
      for (let k = 0; k < 8; k++) { const a = k / 8 * TAU, p = mesh(ball(.24, 18, 12), goldMat, w, false); p.scale.set(1.45, .7, .28); p.position.set(Math.cos(a) * 1.1, Math.sin(a) * 1.1, sz * (H - .09)); p.rotation.z = a; } } }
}

/* ------------------------------------------------------------------ *
 *  The table and what lies on it
 * ------------------------------------------------------------------ */
const tableMat = patch(new THREE.MeshPhysicalMaterial({ roughness: .42, clearcoat: .55, clearcoatRoughness: .22, envMapIntensity: .8 }), { key: 'table', uniforms: { uRig: { value: rig.position } }, vp: `varying vec3 vL;`, v: `vL=(modelMatrix*vec4(position,1.)).xyz;`, fp: `varying vec3 vL; uniform vec3 uRig; float gW;`,
  f: { color_fragment: `{ float b=vL.z/8.6+.37,id=floor(b),f=fract(b); vec3 p=vec3(vL.x*.34+id*31.,id*3.,vL.z*.9); float w=fb(p*vec3(.35,1.,.8)); float rings=sin((vL.z*1.5+w*9.+id*7.)*2.2)*.5+.5; float fi=n3(p*vec3(3.,1.,46.)),po=smoothstep(.72,.9,n3(p*vec3(5.,1.,90.))); vec3 c=mix(vec3(.062,.018,.010),vec3(.215,.072,.034),clamp(.2+.5*rings*w+.38*fi,0.,1.)); c*=1.-.4*po; float gap=smoothstep(0.,.010,min(f,1.-f)); c*=mix(.25,1.,gap)*(.85+.3*h31(vec3(id,2.,5.)));
      vec2 q=abs(vL.xz-uRig.xz)-vec2(5.6,2.9); float d=length(max(q,0.))+min(max(q.x,q.y),0.),lift=max(0.,uRig.y); c*=1.-.82/(1.+lift*.6)*smoothstep(4.2+lift*1.5,.4-lift,d); gW=fi*.4+gap; diffuseColor.rgb=c; }`,
    roughnessmap_fragment: `roughnessFactor=.36+.2*fract(gW*1.7);`, normal_fragment_maps: `normal=bumpN(-vViewPosition,normal,gW*.012);`, opaque_fragment: `gl_FragColor.rgb*=mix(1.,.3,smoothstep(28.,62.,length(vL.xz)));` } });
{
  const t = mesh(lathe([[0, 0], [30, 0], [64, 0], [65.4, -.4], [65.8, -1.6], [64, -2.4]].reverse(), 128), tableMat, scene, false); t.position.y = TABLE_Y;
  const put = (g, m, x, y, z, r) => { const o = mesh(g, m, scene); o.position.set(x, TABLE_Y + y, z); if (r) o.rotation.set(...r); return o; };
  const peel = patch(new THREE.MeshPhysicalMaterial({ color: 0xf0760f, roughness: .42, clearcoat: .35, clearcoatRoughness: .35 }), { key: 'peel', vp: `varying vec3 vL;`, v: `vL=position;`, fp: `varying vec3 vL; float gB;`, f: { color_fragment: `gB=-.02*smoothstep(.42,.1,n3(normalize(vL)*26.)); diffuseColor.rgb*=.86+.24*n3(vL*2.);`, normal_fragment_maps: `normal=bumpN(-vViewPosition,normal,gB);` } });
  const leaf = std(0x2f6b2c, .5, 0, { side: THREE.DoubleSide, clearcoat: .3 }), stem = std(0x4a5a26, .8);
  const mandarin = (x, y, z, r, lf = 1) => { const g = new THREE.SphereGeometry(r, 48, 36), P = g.attributes.position; for (let i = 0; i < P.count; i++) { const px = P.getX(i), py = P.getY(i), pz = P.getZ(i), q = Math.hypot(px, pz) / r; P.setY(i, py * (.84 - (py > 0 ? .16 : .07) * Math.exp(-q * q * 9))); } g.computeVertexNormals(); const a = rnd() * TAU, o = put(g, peel, x, y + r * .84, z, [rr(-.25, .25), a, rr(-.25, .25)]); const st = mesh(cyl(.06, .08, .35, 7), stem, o); st.position.y = r * .75;
    if (lf) for (const s of [0, 2.2]) { const L = new THREE.PlaneGeometry(1.7, .8, 14, 6), Q = L.attributes.position; for (let i = 0; i < Q.count; i++) { const u = Q.getX(i) / 1.7 + .5, v = Q.getY(i); Q.setXYZ(i, u * 1.7, .12 * Math.sin(u * 3) - u * u * .5 + Math.abs(v) * .22, v * Math.pow(Math.max(0, Math.sin(Math.min(1, u * 1.02) * PI)), .7)); } L.computeVertexNormals(); const m = mesh(L, leaf, o); m.position.y = r * .84; m.rotation.y = s; } };
  // a blue and white bowl of mandarins behind the sheep
  const [bx, bz] = [-15.5, -11]; const porcelain = patch(std(0xf0eee8, .18, 0, { clearcoat: 1, clearcoatRoughness: .06, side: THREE.DoubleSide }), { key: 'porcelain', vp: `varying vec3 vL;`, v: `vL=position;`, fp: `varying vec3 vL;`, f: { color_fragment: `{ float a=atan(vL.z,vL.x)*12./6.28318,y=vL.y; vec2 q=vec2(fract(a)-.5,(y-2.4)*.42); float l=length(q),pt=smoothstep(.02,-.02,l-.3-.09*cos(atan(q.y,q.x)*5.)); pt*=smoothstep(.03,.07,abs(l-.17)); float band=smoothstep(.07,.04,abs(y-3.85))+smoothstep(.05,.02,abs(y-3.6))+smoothstep(.07,.04,abs(y-1.05)); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.022,.07,.33),clamp(pt+band,0.,1.)*.92); }` } });
  put(lathe([[0, .35], [1.8, .35], [1.9, 0], [2.1, 0], [2.15, .6], [3.6, 1.7], [4.5, 3.2], [4.75, 4.1], [4.68, 4.16], [4.3, 3.2], [3.4, 2], [0, .9]], 96), porcelain, bx, 0, bz);
  for (const [a, r, y, s] of [[.3, 2.4, 2.1, 1.65], [1.6, 2.4, 2.1, 1.6], [2.9, 2.4, 2.1, 1.7], [4.1, 2.4, 2.1, 1.6], [5.3, 2.4, 2.1, 1.65], [.9, 1.1, 4.1, 1.6], [3.4, 1.2, 4.15, 1.65]]) mandarin(bx + Math.cos(a) * r, y, bz + Math.sin(a) * r, s, y > 3); mandarin(bx + .1, 6.1, bz, 1.55, 1);
  mandarin(-14.5, 0, 7.5, 1.6); mandarin(-11.4, 0, 9.6, 1.5, 0); mandarin(19, 0, -10, 1.6); mandarin(21.4, 0, -7.2, 1.55, 0);
  // red envelopes with a gold character
  const env = (x, z, ry, ch, y, tilt = 0) => { const o = put(softBox(4.2, .09, 7.4, .04), std(0xb01016, .55, 0, { sheen: .3 }), x, y, z, [tilt, ry, 0]); const g = new THREE.ExtrudeGeometry(glyphPath(ch).toShapes(false), { depth: 8, bevelEnabled: false, curveSegments: 5 }); g.translate(-500, -380, 0); g.scale(.0026, .0026, .0026); const m = mesh(g, glyphGold, o, false); m.rotation.x = -PI / 2; m.position.set(0, .045, .4); const rg = mesh(new THREE.TorusGeometry(1.62, .035, 6, 60), goldMat, o, false); rg.rotation.x = PI / 2; rg.position.set(0, .05, .4); const fl = mesh(softBox(4.2, .03, 1.5, .015), std(0x970c12, .55), o, false); fl.position.set(0, .055, -2.95); };
  env(11.5, 12.6, .5, '福', .05); env(14.4, 10.6, .95, '春', .16, .02); env(-24, 3, -.5, '吉', .05);
  // gold ingots
  const ingot = (x, z, ry, s) => { const g = new THREE.SphereGeometry(1, 48, 32), P = g.attributes.position; for (let i = 0; i < P.count; i++) { const X = P.getX(i), y = P.getY(i), z2 = P.getZ(i), w = 1 - X * X; P.setXYZ(i, X * 1.75, y > 0 ? y * .45 + .62 * X * X * X * X + .3 * Math.max(0, w - z2 * z2 * 1.8) * y * 1.6 : y * .6 + .5 * X * X, z2 * (.95 - .25 * y)); } g.computeVertexNormals(); const o = put(g, goldMat, x, .6 * s, z, [0, ry, 0]); o.scale.setScalar(s); }; ingot(-9.4, 12.6, .5, .95); ingot(-6.6, 13.4, -.4, .85); ingot(24.5, 3, 1.2, 1);
}
