// Cel renderer: draws the 3D robot as flat anime cel colour with hard shadows,
// then inks it with a wobbling hand-drawn line in a post pass.
import * as THREE from 'three';

const NOISE_GLSL = /* glsl */ `
float hash31(vec3 p){ p = fract(p*vec3(.1031,.1030,.0973)); p += dot(p,p.yxz+33.33); return fract((p.x+p.y)*p.z); }
float vnoise3(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  float a=hash31(i), b=hash31(i+vec3(1,0,0)), c=hash31(i+vec3(0,1,0)), d=hash31(i+vec3(1,1,0));
  float e=hash31(i+vec3(0,0,1)), g=hash31(i+vec3(1,0,1)), h=hash31(i+vec3(0,1,1)), k=hash31(i+vec3(1,1,1));
  return mix(mix(mix(a,b,f.x),mix(c,d,f.x),f.y), mix(mix(e,g,f.x),mix(h,k,f.x),f.y), f.z); }
float fbm3(vec3 p){ return vnoise3(p)*.55 + vnoise3(p*2.07+7.1)*.3 + vnoise3(p*4.3+3.7)*.15; }
`;

// Uniforms shared by every cel material (lighting state of the current shot).
export const celGlobals = {
  uSunDir: { value: new THREE.Vector3(0.5, 0.7, 0.4).normalize() },
  uSunColor: { value: new THREE.Color(1.1, 1.0, 0.84) },      // multiplies lit tone
  uShadeColor: { value: new THREE.Color(0.60, 0.62, 0.82) },  // multiplies shadow tone
  uAmbLit: { value: new THREE.Color(0.66, 0.74, 0.80) },      // pre-dawn: sky-facing tone
  uAmbShade: { value: new THREE.Color(0.47, 0.54, 0.66) },    // pre-dawn: down-facing tone
  // Sunlight only reaches points above this plane (n.xyz, d): dot(n,p)+d > 0 is sunlit.
  uSunPlane: { value: new THREE.Vector4(0, 1, 0, 1000) },
  uSunAmount: { value: 1 },                                   // 0 = no direct sun anywhere
  uLightVP: { value: new THREE.Matrix4() },
  tShadow: { value: null },
  uShadowOn: { value: 1 },
  uFogColor: { value: new THREE.Color(0.8, 0.86, 0.8) },
  uFog: { value: 0 },
  uTint: { value: new THREE.Color(1, 1, 1) },
  uGrowth: { value: 1 },   // 1 = fully overgrown
  uRim: { value: 0 },      // warm rim-light strength from behind
};

const VERT = /* glsl */ `
uniform mat4 uKneelM; uniform mat4 uLightVP;
out vec3 vWN; out vec3 vVN; out vec3 vWP; out vec3 vKP; out vec3 vKN; out vec4 vLP; out vec3 vOP;
void main(){
  vec4 wp = modelMatrix * vec4(position,1.0);
  vWP = wp.xyz;
  vWN = normalize(mat3(modelMatrix) * normal);
  vVN = normalize(normalMatrix * normal);
  vKP = (uKneelM * vec4(position,1.0)).xyz;
  vKN = normalize(mat3(uKneelM) * normal);
  vOP = position;
  vLP = uLightVP * wp;
  gl_Position = projectionMatrix * viewMatrix * wp;
}`;

const FRAG = /* glsl */ `
precision highp float;
layout(location=0) out vec4 oColor;
layout(location=1) out vec4 oAux;
in vec3 vWN; in vec3 vVN; in vec3 vWP; in vec3 vKP; in vec3 vKN; in vec4 vLP; in vec3 vOP;
uniform vec3 uColor; uniform vec3 uColor2; uniform float uId; uniform float uLineFlag;
uniform vec4 uWeather;   // x chips, y rust, z moss, w fade-patches
uniform vec4 uStripe;    // axis (0=x,1=y,2=z), center, halfwidth, on
uniform vec3 uStripeColor;
uniform vec3 uEmissive; uniform float uGlow;
uniform float uFoliage;  // 1 = plant material (three-tone, no weathering)
uniform vec3 uSunDir; uniform vec3 uSunColor; uniform vec3 uShadeColor; uniform vec3 uAmbLit; uniform vec3 uAmbShade;
uniform vec4 uSunPlane; uniform float uSunAmount;
uniform sampler2D tShadow; uniform float uShadowOn;
uniform vec3 uFogColor; uniform float uFog; uniform vec3 uTint; uniform float uGrowth; uniform float uRim;
${NOISE_GLSL}
void main(){
  vec3 N = normalize(vWN);
  if(!gl_FrontFacing) N = -N;
  vec3 kp = vKP;
  vec3 base = uColor;
  float isMoss = 0.0;
  if(uFoliage < 0.5){
    // --- painted markings -------------------------------------------------
    if(uStripe.w > 0.5){
      float c = uStripe.x < 0.5 ? vOP.x : (uStripe.x < 1.5 ? vOP.y : vOP.z);
      float edge = (vnoise3(kp*3.0)-0.5)*0.05;
      if(abs(c - uStripe.y) < uStripe.z + edge) base = uStripeColor;
    }
    // --- sun-faded patches: large soft-cornered areas of a second tone ----
    float fade = fbm3(kp*0.33 + 11.0);
    if(fade > 1.0 - uWeather.w*0.62) base = mix(base, uColor2, 0.85);
    // --- chipped paint: small islands, clustered ---------------------------
    float cl = vnoise3(kp*0.55+3.0);
    float ch = vnoise3(kp*2.4+1.7) * 0.72 + vnoise3(kp*6.1)*0.28;
    if(ch * (0.5 + cl) > 1.0 - uWeather.x*0.2) base = mix(base, vec3(0.50,0.44,0.40), 0.9);
    // --- rust: vertical streaks and blooms ---------------------------------
    float rs = vnoise3(vec3(kp.x*3.2, kp.y*0.42, kp.z*3.2)+5.0);
    float rb = fbm3(kp*0.9+20.0);
    if(rs*0.6 + rb*0.55 > 1.02 - uWeather.y*0.3) base = mix(vec3(0.66,0.42,0.28), base, 0.2);
    // --- moss: grows on what faced the sky while it knelt -------------------
    float up = normalize(vKN).y;
    float mn = fbm3(kp*0.85+40.0) + (vnoise3(kp*6.0)-0.5)*0.22;
    float mossMask = up*0.75 + mn*1.25 - 1.52 + uWeather.z*0.95 - (1.0-uGrowth)*1.2;
    if(mossMask > 0.0){ isMoss = 1.0; base = mossMask > 0.2 ? vec3(0.49,0.60,0.27) : vec3(0.40,0.52,0.25); }
  }
  // --- light -----------------------------------------------------------------
  float ndl = dot(N, uSunDir);
  float wob = (vnoise3(vWP*1.3)-0.5)*0.10;
  float lit = step(0.08 + wob, ndl);
  if(uShadowOn > 0.5 && lit > 0.5){
    vec3 lp = vLP.xyz / vLP.w * 0.5 + 0.5;
    if(lp.x>0.0 && lp.x<1.0 && lp.y>0.0 && lp.y<1.0){
      float d = texture(tShadow, lp.xy).r;
      float bias = 0.004 + 0.012*(1.0-ndl);
      if(lp.z - bias > d) lit = 0.0;
    }
  }
  float sunlit = step(0.0, dot(uSunPlane.xyz, vWP) + uSunPlane.w + (vnoise3(vWP*0.8)-0.5)*0.5) * uSunAmount;
  float skyUp = step(-0.15 + wob, N.y*0.8 + N.z*0.25);
  vec3 amb = mix(uAmbShade, uAmbLit, skyUp);
  vec3 sunTone = mix(uShadeColor, uSunColor, lit);
  if(uFoliage > 0.5 || isMoss > 0.5){
    // plants: a third, yellow-green tone on the brightest faces
    float hi = step(0.62 + wob, ndl) * lit;
    sunTone = mix(sunTone, uSunColor*vec3(1.16,1.18,0.82), hi*0.8);
    sunTone = mix(sunTone, sunTone*vec3(0.92,1.0,0.95), 1.0-lit);
  }
  vec3 col = base * mix(amb, sunTone, sunlit);
  // hard little highlight on glass / brass
  // warm rim light from behind
  if(uRim > 0.0){
    float rim = step(0.72, 1.0 - abs(normalize(vVN).z)) * step(0.0, N.y*0.5 + dot(N, uSunDir));
    col = mix(col, base*vec3(1.25,1.15,0.9), rim*uRim*sunlit);
  }
  col = mix(col, uEmissive, clamp(uGlow,0.0,1.0));
  col += uEmissive * max(uGlow-1.0, 0.0) * 0.35;
  col *= uTint;
  col = mix(col, uFogColor, uFog);
  oColor = vec4(col, 1.0);
  vec3 vn = normalize(vVN);
  oAux = vec4(vn.xy*0.5+0.5, uId, uLineFlag);
}`;

let idCounter = 1;
export function nextId() { idCounter = (idCounter % 250) + 1; return idCounter / 255; }

export function celMaterial(color, opts = {}) {
  const u = {
    uColor: { value: new THREE.Color(color) },
    uColor2: { value: new THREE.Color(opts.color2 ?? color) },
    uId: { value: opts.id ?? nextId() },
    uLineFlag: { value: opts.line ?? 1 },
    uWeather: { value: new THREE.Vector4(...(opts.weather ?? [0, 0, 0, 0])) },
    uStripe: { value: new THREE.Vector4(...(opts.stripe ?? [0, 0, 0, 0])) },
    uStripeColor: { value: new THREE.Color(opts.stripeColor ?? '#a8503a') },
    uEmissive: { value: new THREE.Color(opts.emissive ?? '#000000') },
    uGlow: { value: opts.glow ?? 0 },
    uFoliage: { value: opts.foliage ? 1 : 0 },
    uKneelM: { value: new THREE.Matrix4() },
    ...celGlobals,
  };
  const m = new THREE.ShaderMaterial({
    uniforms: u, vertexShader: VERT, fragmentShader: FRAG, glslVersion: THREE.GLSL3,
    side: opts.double ? THREE.DoubleSide : THREE.FrontSide,
  });
  m.userData.cel = true;
  return m;
}

const DEPTH_VERT = `void main(){ gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`;
const DEPTH_FRAG = `precision highp float; out vec4 o; void main(){ o = vec4(gl_FragCoord.z,0.,0.,1.); }`;

const INK_FRAG = /* glsl */ `
precision highp float;
out vec4 o; in vec2 vUv;
uniform sampler2D tColor; uniform sampler2D tAux; uniform sampler2D tDepth;
uniform vec2 uRes; uniform float uSeed; uniform float uNear; uniform float uFar; uniform float uLineScale;
uniform vec3 uInk;
float h21(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
float vn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(h21(i),h21(i+vec2(1,0)),f.x), mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x), f.y); }
float lin(float d){ float z = d*2.0-1.0; return 2.0*uNear*uFar/(uFar+uNear - z*(uFar-uNear)); }
void main(){
  vec2 px = 1.0/uRes;
  // the "hand": a slow wobble of where the pen lands, constant while a drawing is held
  vec2 wob = (vec2(vn(vUv*uRes/46.0 + uSeed*7.13), vn(vUv*uRes/46.0 + 31.7 + uSeed*3.71)) - 0.5) * 2.4 * uLineScale;
  vec2 uv = vUv + wob*px;
  float press = vn(vUv*uRes/90.0 + uSeed*1.37 + 9.0);           // pen pressure
  float press2 = vn(vUv*uRes/17.0 + uSeed*5.1);
  float wOuter = (0.95 + press*1.3 + press2*0.45) * uLineScale;   // silhouette / part boundaries
  float wInner = (0.55 + press*0.9) * uLineScale;                // creases
  vec4 c0 = texture(tColor, uv); vec4 a0 = texture(tAux, uv);
  float d0 = lin(texture(tDepth, uv).r);
  vec3 n0 = vec3(a0.xy*2.0-1.0, 0.0); n0.z = sqrt(max(0.0, 1.0-dot(n0.xy,n0.xy)));
  float eOuter = 0.0, eInner = 0.0; float aMax = c0.a; vec3 cNear = c0.rgb; float dMin = d0;
  for(int i=0;i<8;i++){
    float an = float(i)*0.7853982 + 0.39;
    vec2 dir = vec2(cos(an), sin(an));
    for(int k=0;k<2;k++){
      float f = k==0 ? 1.0 : 0.5;
      vec2 u1 = uv + dir*px*wOuter*f;
      vec4 c1 = texture(tColor, u1); vec4 a1 = texture(tAux, u1);
      float d1 = lin(texture(tDepth, u1).r);
      float idDiff = step(0.0019, abs(a1.z - a0.z));
      float alphaDiff = abs(c1.a - c0.a);
      float dd = abs(d1-d0)/min(d1,d0);
      float fol = step(a0.w, 0.25)*step(a1.w, 0.25);
      float depthE = smoothstep(0.012, 0.03, dd) * (1.0 - fol*step(dd, 0.06));
      eOuter = max(eOuter, max(alphaDiff, max(idDiff*min(c1.a,c0.a), depthE*min(c1.a,c0.a))));
      if(c1.a > aMax){ aMax = c1.a; }
      if(c1.a > 0.5 && d1 < dMin){ dMin = d1; cNear = c1.rgb; }
      if(c0.a < 0.5 && c1.a > 0.5) cNear = c1.rgb;
      // inner crease
      vec2 u2 = uv + dir*px*wInner*f;
      vec4 a2 = texture(tAux, u2); vec4 c2 = texture(tColor, u2);
      vec3 n2 = vec3(a2.xy*2.0-1.0, 0.0); n2.z = sqrt(max(0.0, 1.0-dot(n2.xy,n2.xy)));
      float crease = smoothstep(0.55, 0.25, dot(n0,n2)) * min(a0.w, a2.w) * min(c0.a,c2.a) * (1.0-step(0.0019, abs(a2.z-a0.z)));
      eInner = max(eInner, crease);
    }
  }
  // lines break a little where the pen lifts
  float lift = smoothstep(0.16, 0.3, vn(vUv*uRes/28.0 + uSeed*2.3 + 50.0));
  float line = max(eOuter, eInner*0.8*lift);
  line = clamp(line, 0.0, 1.0);
  vec3 under = c0.a > 0.5 ? c0.rgb : cNear;
  vec3 ink = mix(uInk, under*0.32, 0.45);
  vec3 col = mix(c0.rgb, ink, line*0.92);
  float alpha = max(c0.a, line * step(0.01, aMax));
  o = vec4(col*alpha, alpha);
}`;

export class CelRenderer {
  constructor(width, height, { scale = 1, samples = 4 } = {}) {
    this.canvas = document.createElement('canvas');
    this.canvas.width = width; this.canvas.height = height;
    this.renderer = new THREE.WebGLRenderer({ canvas: this.canvas, alpha: true, antialias: false, premultipliedAlpha: true, preserveDrawingBuffer: true });
    this.renderer.setPixelRatio(1);
    this.renderer.setSize(width, height, false);
    this.renderer.outputColorSpace = THREE.LinearSRGBColorSpace; // colours are authored as final values
    THREE.ColorManagement.enabled = false;
    this.w = Math.round(width * scale); this.h = Math.round(height * scale); this.scale = scale;
    this.target = new THREE.WebGLRenderTarget(this.w, this.h, {
      count: 2, samples, depthBuffer: true,
      depthTexture: new THREE.DepthTexture(this.w, this.h, THREE.UnsignedIntType),
      minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter,
    });
    this.shadowTarget = new THREE.WebGLRenderTarget(2048, 2048, { type: THREE.FloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
    this.depthMat = new THREE.ShaderMaterial({ vertexShader: DEPTH_VERT, fragmentShader: DEPTH_FRAG, glslVersion: THREE.GLSL3, side: THREE.DoubleSide });
    this.lightCam = new THREE.OrthographicCamera(-16, 16, 16, -16, 1, 90);
    this.inkMat = new THREE.ShaderMaterial({
      uniforms: {
        tColor: { value: this.target.textures[0] }, tAux: { value: this.target.textures[1] }, tDepth: { value: this.target.depthTexture },
        uRes: { value: new THREE.Vector2(this.w, this.h) }, uSeed: { value: 0 }, uNear: { value: 1 }, uFar: { value: 500 },
        uLineScale: { value: scale }, uInk: { value: new THREE.Color(0.17, 0.11, 0.10) },
      },
      vertexShader: `out vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy,0.,1.); }`,
      fragmentShader: INK_FRAG, glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, transparent: false,
    });
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.inkMat);
    this.quadScene = new THREE.Scene(); this.quadScene.add(this.quad);
    this.quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    this.clearColor = new THREE.Color(0, 0, 0);
  }
  // focus: world point the shadow frustum is centred on
  render(scene, camera, { seed = 0, focus = new THREE.Vector3(0, 7, 0), lineScale = 1, shadowRadius = 16 } = {}) {
    const r = this.renderer;
    scene.updateMatrixWorld(true);
    // shadow depth from the sun
    const L = celGlobals.uSunDir.value;
    const lc = this.lightCam;
    lc.left = -shadowRadius; lc.right = shadowRadius; lc.top = shadowRadius; lc.bottom = -shadowRadius; lc.updateProjectionMatrix();
    lc.position.copy(focus).addScaledVector(L, 45); lc.up.set(0, 1, 0); lc.lookAt(focus); lc.updateMatrixWorld(true);
    celGlobals.uLightVP.value.multiplyMatrices(lc.projectionMatrix, lc.matrixWorldInverse);
    scene.overrideMaterial = this.depthMat;
    r.setRenderTarget(this.shadowTarget); r.setClearColor(0xffffff, 1); r.clear(); r.render(scene, lc);
    scene.overrideMaterial = null;
    celGlobals.tShadow.value = this.shadowTarget.texture;
    // cel colour + aux
    r.setRenderTarget(this.target); r.setClearColor(this.clearColor, 0); r.clear(); r.render(scene, camera);
    // ink
    this.inkMat.uniforms.uSeed.value = seed;
    this.inkMat.uniforms.uNear.value = camera.near; this.inkMat.uniforms.uFar.value = camera.far;
    this.inkMat.uniforms.uLineScale.value = this.scale * lineScale;
    r.setRenderTarget(null); r.setClearColor(0x000000, 0); r.clear(); r.render(this.quadScene, this.quadCam);
    return this.canvas;
  }
}
