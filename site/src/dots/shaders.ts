export const PRELUDE = `#version 300 es
precision highp float;
precision highp int;
precision highp usampler2D;
uniform vec2 uRes;
uniform float uTime;
uniform float uThread;
uniform vec2 uPtr;
uniform float uSeed;
uniform float uSpin;
uniform float uSeek;
uniform vec4 uCam;
uniform vec4 uCam2;
uniform vec4 uA;
uniform vec4 uB;
uniform vec4 uC;
out vec4 outColor;
const float PI = 3.14159265;
const float TAU = 6.28318531;
uvec3 pcg3d(uvec3 v0) {
  uvec3 v = v0 * 1664525u + 1013904223u;
  v.x += v.y * v.z;
  v.y += v.z * v.x;
  v.z += v.x * v.y;
  v = v ^ (v >> uvec3(16u));
  v.x += v.y * v.z;
  v.y += v.z * v.x;
  v.z += v.x * v.y;
  return v;
}
float u01(uint h) { return float(h >> 8u) * (1.0 / 16777216.0); }
uvec2 cell_u(vec2 p) { return uvec2(ivec2(floor(p)) + ivec2(32768)); }
float hash12(vec2 p) { return u01(pcg3d(uvec3(cell_u(p), 7919u)).x); }
float hash11(float x) { return u01(pcg3d(uvec3(uint(int(floor(x)) + 32768), 15485863u, 2u)).x); }
vec3 hash33(vec3 p) { uvec3 h = pcg3d(uvec3(ivec3(floor(p)) + ivec3(32768))); return vec3(u01(h.x), u01(h.y), u01(h.z)); }
vec2 aspect_uv(vec2 px) {
  float m = min(uRes.x, uRes.y);
  return vec2(px.x - 0.5 * uRes.x, 0.5 * uRes.y - px.y) / m;
}
float sd_round_box(vec2 p, vec2 b, float r) {
  vec2 q = abs(p) - b + r;
  return length(max(q, vec2(0.0))) + min(max(q.x, q.y), 0.0) - r;
}
float box3(vec3 p, vec3 b, float r) {
  vec3 q = abs(p) - b + r;
  return length(max(q, vec3(0.0))) + min(max(q.x, max(q.y, q.z)), 0.0) - r;
}
vec2 turn(vec2 p, float a) {
  float c = cos(a);
  float s = sin(a);
  return vec2(c * p.x - s * p.y, s * p.x + c * p.y);
}
float plate(vec3 p, float r, float low, float high) {
  vec2 d = vec2(length(p.xy) - r, abs(p.z - (low + high) * 0.5) - (high - low) * 0.5);
  return min(max(d.x, d.y), 0.0) + length(max(d, vec2(0.0)));
}
float cone(vec3 p, vec3 a, vec3 b, float ra, float rb) {
  vec3 d = b - a;
  float h = clamp(dot(p - a, d) / dot(d, d), 0.0, 1.0);
  return length(p - a - d * h) - mix(ra, rb, h);
}
float smin(float a, float b, float k) {
  float h = max(k - abs(a - b), 0.0) / k;
  return min(a, b) - h * h * k * 0.25;
}
`;

export const DISK = `
const vec2 HUB = vec2(0.0, 0.24);
const vec2 PIVOT = vec2(0.44, -0.62);
uniform float uBlock[70];
vec2 head() {
  return PIVOT + 0.90 * vec2(cos(uSeek), sin(uSeek));
}
float shell(vec3 p) {
  vec3 q = abs(p) - vec3(0.70, 0.96, 0.05);
  float box = length(max(q, vec3(0.0))) + min(max(q.x, max(q.y, q.z)), 0.0) - 0.05;
  float bay = min(length(p.xy - HUB) - 0.675, sd_round_box(p.xy - vec2(0.16, -0.60), vec2(0.47, 0.27), 0.12));
  return max(box, -max(bay, 0.0 - p.z));
}
vec2 HEAD;
float drive(vec3 p) {
  float d = shell(p);
  vec3 c = vec3(p.xy - HUB, p.z);
  d = min(d, plate(c, 0.635, 0.015, 0.045));
  d = min(d, plate(c, 0.17, 0.0, 0.085) - 0.008);
  vec2 h = HEAD;
  vec3 q = vec3(p.xy, p.z * 1.5);
  d = min(d, cone(q, vec3(PIVOT, 0.15), vec3(h, 0.13), 0.062, 0.020));
  d = min(d, plate(vec3(p.xy - PIVOT, p.z), 0.12, 0.0, 0.13) - 0.008);
  vec2 back = turn(p.xy - PIVOT, -atan(h.y - PIVOT.y, h.x - PIVOT.x));
  d = min(d, max(sd_round_box(back - vec2(-0.17, 0.0), vec2(0.13, 0.15), 0.05), abs(p.z - 0.05) - 0.04));
  vec3 s = vec3(abs(p.x) - 0.655, abs(p.y) - 0.915, p.z);
  return min(d, plate(s, 0.045, 0.0, 0.112));
}
float drip(vec3 p) {
  float flow = uPtr.y;
  if (flow <= 0.0) { return 9.0; }
  float period = mix(3.4, 0.85, clamp(flow, 0.0, 1.0));
  float u = uCam2.w >= 0.0 ? uCam2.w : fract(uTime / period) * period;
  float grow = period * 0.6;
  float e = smoothstep(0.0, grow, u);
  float gone = max(u - grow, 0.0);
  vec3 q = p - vec3(-0.30, -0.985, 0.02);
  float len = 0.20 * e * exp(-gone * 9.0);
  float d = cone(q, vec3(0.0, 0.03, 0.0), vec3(0.0, -len, 0.0), 0.05, 0.016 + 0.022 * e * step(u, grow));
  if (u > grow) {
    float y = -0.20 - 2.6 * gone * gone;
    d = min(d, cone(q, vec3(0.0, y, 0.0), vec3(0.0, y + 0.085, 0.0), 0.040, 0.006));
  }
  return d;
}
float waste(vec2 p) {
  float r = length(p);
  float ring = (r - 0.205) / 0.084;
  float k = floor(ring);
  if (k < 0.0 || k > 4.0) { return 0.0; }
  float count = 8.0 + 3.0 * k;
  float a = fract(atan(p.y, p.x) / TAU - uSpin) * count;
  float size = uBlock[int(k * 8.0 + 1.5 * k * (k - 1.0) + floor(a) + 0.5)];
  vec2 o = abs(vec2(fract(ring) - 0.62, fract(a) - 0.545));
  return step(o.x, 0.38 * size) * step(o.y, 0.455 * size);
}
void main() {
  vec2 px = vec2(gl_FragCoord.x, uRes.y - gl_FragCoord.y);
  HEAD = head();
  vec2 q = aspect_uv(px);
  float t = uTime;
  float wide = uRes.x / uRes.y;
  float shift = (uThread > 0.5 && wide > 1.15 && uCam2.z < 0.5) ? -wide * 0.5 + 0.45 : 0.0;
  q -= vec2(shift, 0.05);
  q = (q - uCam.xy) / uCam.z;
  float yaw = 0.20 + 0.16 * sin(t * 0.45) + uCam2.x;
  float tip = 0.26 + 0.05 * sin(t * 0.37 + 1.0) + uCam2.y;
  q = turn(q, uCam.w);
  vec3 ro3 = vec3(0.0, 0.0, 5.0);
  vec3 rd3 = normalize(vec3(q, -1.96));
  vec2 a = turn(ro3.yz, tip);
  vec2 b = turn(rd3.yz, tip);
  vec2 ax = turn(vec2(ro3.x, a.y), yaw);
  vec2 bx = turn(vec2(rd3.x, b.y), yaw);
  vec3 ro = vec3(ax.x, a.x, ax.y);
  vec3 rd = vec3(bx.x, b.x, bx.y);
  float s = 3.2;
  int hit = 0;
  for (int i = 0; i < 90; i++) {
    vec3 p = ro + rd * s;
    float d = drive(p);
    float w = drip(p);
    if (w < 0.002) { hit = 2; break; }
    if (d < 0.002) { hit = 1; break; }
    s += min(d, w) * 0.9;
    if (s > 7.5) { break; }
  }
  float tone = 0.0;
  float red = 0.0;
  if (hit == 2) { red = 1.0; }
  if (hit == 1) {
    vec3 p = ro + rd * s;
    vec2 e = vec2(0.002, -0.002);
    vec3 n = normalize(e.xyy * drive(p + e.xyy) + e.yyx * drive(p + e.yyx) + e.yxy * drive(p + e.yxy) + e.xxx * drive(p + e.xxx));
    vec3 key = normalize(vec3(-0.55, 0.65, 0.62));
    float lit = clamp(dot(n, key), 0.0, 1.0);
    float spec = pow(clamp(dot(reflect(rd, n), key), 0.0, 1.0), 18.0);
    vec2 c = p.xy - HUB;
    float r = length(c);
    tone = 0.10 + 0.62 * pow(lit, 1.6) + 0.6 * spec - 0.08 * smoothstep(0.6, -1.0, p.y - p.x * 0.5);
    if (n.z < 0.92 && abs(p.z) < 0.115 && p.z > 0.0) { tone += 0.35; }
    if (n.z > 0.8 && r < 0.63 && p.z > 0.03 && p.z < 0.06) {
      float g = atan(c.y, c.x);
      float sheen = pow(abs(cos(g - 0.95 + rd.x * 1.5)), 10.0) + 0.55 * pow(abs(cos(g - 2.45)), 26.0);
      tone = 0.17 + 0.85 * sheen * smoothstep(0.12, 0.30, r) - 0.10 * step(0.5, fract((r - 0.205) / 0.042));
      if (r > 0.605) { tone = 0.95; }
      vec2 dir = normalize(HEAD - PIVOT);
      float reach = distance(p.xy, PIVOT + clamp(dot(p.xy - PIVOT, dir), 0.0, 0.92) * dir + vec2(0.035, -0.04));
      tone *= smoothstep(0.03, 0.10, reach);
      red = waste(c) * step(0.045, reach);
      if (red > 0.5) { tone = 0.0; }
    } else if (p.z < 0.012 && n.z > 0.8) {
      tone = 0.0;
    }
    if (p.z > 0.092 && n.z > 0.8 && abs(abs(p.x) - 0.655) < 0.06 && abs(abs(p.y) - 0.915) < 0.06) {
      vec2 k = vec2(abs(p.x) - 0.655, abs(p.y) - 0.915);
      tone = (length(k) > 0.045 || abs(k.x + k.y) < 0.012) ? 0.02 : 0.85;
    }
    if (p.z > 0.07 && r < 0.18) {
      tone = 0.62 + 0.3 * lit;
      float g = fract(atan(c.y, c.x) / TAU * 6.0 - uSpin * 6.0) - 0.5;
      if (length(vec2(r - 0.115, g * r * TAU / 6.0)) < 0.020 || abs(r - 0.055) < 0.009) { tone = 0.0; }
    }
    if (distance(p.xy, PIVOT) < 0.12 && p.z > 0.1) { tone = abs(distance(p.xy, PIVOT) - 0.05) < 0.012 ? 0.0 : 0.62; }
  }
  vec3 h = vec3(HEAD, 0.11);
  vec2 hx = turn(vec2(h.x, h.z), -yaw);
  vec2 hy = turn(vec2(h.y, hx.y), -tip);
  vec2 at = vec2(hx.x, hy.x) * 1.96 / (5.0 - hy.y);
  float dot1 = distance(q, at);
  if (dot1 < 0.034) { tone = 0.0; red = 0.0; }
  if (dot1 < 0.017 || abs(dot1 - 0.030) < 0.005) { red = 1.0; }
  if (shift != 0.0 || uC.z > 0.0) {
    vec2 goal = shift != 0.0 ? vec2(wide * 0.5 - shift, 0.165 - 0.05) : uC.xy;
    float grown = shift != 0.0 ? 1.0 : uC.z;
    float u = clamp((q.x - at.x - 0.03) / (goal.x - at.x - 0.03), 0.0, 1.0);
    float y = mix(at.y, goal.y, smoothstep(0.0, 1.0, u));
    float slope = (goal.y - at.y) * 6.0 * u * (1.0 - u) / (goal.x - at.x);
    float off = abs(q.y - y) / sqrt(1.0 + slope * slope);
    if (q.x > at.x + 0.03 && u < grown && (shift != 0.0 || u < 1.0)) {
      if (off < 0.013) { tone = 0.0; }
      if (off < 0.0055) {
        red = 1.0;
        float z = fract(t * 0.8) * 1.3 - 0.15;
        if (abs(u - z) < 0.06) { red = 0.0; tone = 1.0; }
      }
    }
  }
  outColor = vec4(clamp(tone, 0.0, 1.0) * uSeed, red * uSeed, 0.0, 1.0);
}
`;

export const DOTS = `#version 300 es
precision highp float;
uniform sampler2D uTex;
uniform vec2 uGrid;
uniform float uSoft;
uniform float uFine;
out vec4 outColor;
uniform highp sampler2D uGrain;
void main() {
  vec2 d = vec2(floor(gl_FragCoord.x), uGrid.y * 4.0 - 1.0 - floor(gl_FragCoord.y));
  int fine = int(uFine);
  int h = int(uGrid.y) * 4 * fine;
  float tone = 0.0;
  float red = 0.0;
  for (int j = 0; j < fine; j++) {
    for (int i = 0; i < fine; i++) {
      ivec2 p = ivec2(int(d.x) * fine + i, h - 1 - (int(d.y) * fine + j));
      vec4 v = floor(texelFetch(uTex, p, 0) * 255.0 + 0.5);
      tone += v.r;
      red += v.g;
    }
  }
  float even = 9.0 / (uFine * uFine);
  tone *= even;
  red *= even;
  float g = texelFetch(uGrain, ivec2(d), 0).r;
  float on = 0.0;
  if (uSoft < 0.5) {
    if (red > 1100.0 && red > tone) { on = 1.0; } else if (tone > g) { on = 0.5; }
  } else {
    if (red > tone && red > g) { on = 1.0; } else if (tone >= red && tone > g) { on = 0.5; }
  }
  outColor = vec4(on, tone / 2295.0, red / 2295.0, 1.0);
}
`;

export const FINAL = `#version 300 es
precision highp float;
uniform sampler2D uDots;
uniform vec2 uGrid;
uniform vec2 uCell;
uniform vec2 uOut;
uniform float uRadius;
uniform vec3 uRed;
uniform float uDim;
out vec4 outColor;
vec4 dotAt(vec2 d) {
  if (d.x < 0.0 || d.y < 0.0 || d.x >= uGrid.x * 2.0 || d.y >= uGrid.y * 4.0) { return vec4(0.0); }
  return texelFetch(uDots, ivec2(int(d.x), int(uGrid.y * 4.0) - 1 - int(d.y)), 0);
}
void main() {
  vec2 px = vec2(gl_FragCoord.x, uOut.y - gl_FragCoord.y);
  vec2 pitch = uCell / vec2(2.0, 4.0);
  vec2 d = floor(px / pitch);
  vec4 me = dotAt(d);
  if (me.r < 0.25) { outColor = vec4(0.0); return; }
  vec2 cell = floor(d / vec2(2.0, 4.0)) * vec2(2.0, 4.0);
  float reds = 0.0;
  float bones = 0.0;
  float bone = 0.0;
  for (int k = 0; k < 8; k++) {
    vec4 v = dotAt(cell + vec2(float(k & 1), float(k >> 1)));
    if (v.r > 0.75) { reds += 1.0; } else if (v.r > 0.25) { bones += 1.0; bone += v.g * 2295.0; }
  }
  vec3 ink = uRed;
  if (reds * 2.0 < bones + 1.0) {
    float mean = bone / max(bones, 1.0);
    ink = vec3(mean > 1500.0 ? 228.0 : (mean > 800.0 ? 166.0 : 110.0)) / 255.0;
  }
  float r = distance(px, (d + 0.5) * pitch);
  float a = clamp(uRadius * min(pitch.x, pitch.y) - r + 0.5, 0.0, 1.0) * uDim;
  outColor = vec4(ink * a, a);
}
`;
