// Final pass: what the film stock and the lens add. Soft diffusion and bloom in the
// highlights, a little halation, fine grain that changes each frame, a gentle vignette.
const VS = `#version 300 es
in vec2 p; out vec2 uv; void main(){ uv = p*0.5+0.5; uv.y = 1.0-uv.y; gl_Position = vec4(p,0.,1.); }`;
const FS = `#version 300 es
precision highp float; in vec2 uv; out vec4 o; uniform sampler2D t; uniform float uFrame; uniform vec2 uRes;
float h(vec2 p){ p=fract(p*vec2(443.897,441.423)); p+=dot(p,p.yx+19.19); return fract((p.x+p.y)*p.x); }
void main(){
  vec3 c = texture(t, uv).rgb;
  vec3 b1 = textureLod(t, uv, 2.5).rgb, b2 = textureLod(t, uv, 4.5).rgb, b3 = textureLod(t, uv, 6.0).rgb;
  // diffusion: a faint soft copy laid over the sharp one
  c = mix(c, b1, 0.10);
  // bloom from the brightest areas, slightly warm (halation)
  vec3 hi = max(b2 - 0.62, 0.0) * 0.55 + max(b3 - 0.55, 0.0) * 0.5;
  c += hi * vec3(1.0, 0.9, 0.72);
  // tone: gentle shoulder and toe, a touch more colour
  float l = dot(c, vec3(0.299,0.587,0.114));
  c = mix(vec3(l), c, 1.07);
  c = c*c*(3.0-2.0*c)*0.22 + c*0.78;
  c = c*0.97 + vec3(0.022,0.02,0.026);
  // vignette
  vec2 d = uv-0.5; d.x *= uRes.x/uRes.y*0.62; c *= 1.0 - dot(d,d)*0.42;
  // grain: coarser in the mid tones
  vec2 gp = floor(uv*uRes/1.5);
  float g = h(gp + uFrame*17.31) + h(gp*0.5 + uFrame*7.77) - 1.0;
  c += g * 0.034 * (0.55 + 0.9*(1.0 - abs(l*2.0-1.0)));
  o = vec4(c, 1.0);
}`;
export class Post {
  constructor(canvas) {
    const gl = (this.gl = canvas.getContext('webgl2', { alpha: false, antialias: false, preserveDrawingBuffer: true }));
    this.ok = !!gl; if (!gl) return;
    const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) console.error(gl.getShaderInfoLog(s)); return s; };
    const pr = (this.pr = gl.createProgram()); gl.attachShader(pr, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(pr);
    const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(pr, 'p'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    this.tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, this.tex);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    this.uFrame = gl.getUniformLocation(pr, 'uFrame'); this.uRes = gl.getUniformLocation(pr, 'uRes');
  }
  draw(src, frame) {
    const gl = this.gl; const c = gl.canvas;
    gl.viewport(0, 0, c.width, c.height); gl.useProgram(this.pr);
    gl.bindTexture(gl.TEXTURE_2D, this.tex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src); gl.generateMipmap(gl.TEXTURE_2D);
    gl.uniform1f(this.uFrame, frame % 1024); gl.uniform2f(this.uRes, c.width, c.height);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }
}
