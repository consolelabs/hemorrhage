const CELLS = `
float cellDisc(vec3 p, float r) {
  float l = length(p.xy);
  float dent = 0.30 * r * (1.0 - smoothstep(0.0, r * 0.75, l));
  float thick = 0.30 * r - dent * 0.62;
  vec2 d = vec2(l - r * 0.72, abs(p.z) - thick * 0.35);
  return length(max(d, vec2(0.0))) + min(max(d.x, d.y), 0.0) - r * 0.22;
}
mat3 spin(vec3 a) {
  vec3 c = cos(a);
  vec3 s = sin(a);
  return mat3(c.y * c.z, c.y * s.z, -s.y, s.x * s.y * c.z - c.x * s.z, s.x * s.y * s.z + c.x * c.z, s.x * c.y, c.x * s.y * c.z + s.x * s.z, c.x * s.y * s.z - s.x * c.z, c.x * c.y);
}
const vec3 GAP = vec3(1.25, 1.25, 1.7);
float field(vec3 p, out float lit) {
  lit = 0.0;
  float d = 9.0;
  vec3 id = floor(p / GAP);
  vec3 f = p - (id + 0.5) * GAP;
  vec3 h = hash33(id + 40.0);
  vec2 at = (id.xy + 0.5) * GAP.xy;
  if (h.x < uA.y && length(at) > uA.z) {
    vec3 o = (hash33(id + 90.0) - 0.5) * vec3(0.55, 0.55, 0.8);
    float r = 0.30 + 0.16 * h.y;
    mat3 m = spin(h * 6.28 + uTime * (h.zxy - 0.3) * 1.6);
    d = cellDisc(m * (f - o), r);
  }
  vec3 edge = GAP * 0.5 - abs(f);
  float out1 = min(edge.x, min(edge.y, edge.z)) + 0.06;
  return min(d * 0.8, max(out1, 0.05));
}
void main() {
  vec2 px = vec2(gl_FragCoord.x, uRes.y - gl_FragCoord.y);
  vec2 q = aspect_uv(px);
  q = turn(q, uCam.w);
  vec3 ro = vec3(uCam.xy, uA.x);
  vec3 rd = normalize(vec3(q, uCam.z));
  float s = 0.25;
  float l;
  bool hit = false;
  for (int i = 0; i < 90; i++) {
    float d = field(ro + rd * s, l);
    if (d < 0.004) { hit = true; break; }
    s += d;
    if (s > 13.0) { break; }
  }
  float red = 0.0;
  float tone = 0.0;
  if (hit) {
    vec3 p = ro + rd * s;
    vec2 e = vec2(0.004, -0.004);
    vec3 n = normalize(e.xyy * field(p + e.xyy, l) + e.yyx * field(p + e.yyx, l) + e.yxy * field(p + e.yxy, l) + e.xxx * field(p + e.xxx, l));
    vec3 key = normalize(vec3(-0.5, 0.75, -0.6));
    float dif = clamp(dot(n, key), 0.0, 1.0);
    float rim = pow(1.0 - abs(dot(n, rd)), 3.0);
    float fog = exp(-s * 0.16);
    red = (0.10 + 0.95 * dif + 0.35 * rim) * fog;
    float spec = pow(clamp(dot(reflect(rd, n), key), 0.0, 1.0), 26.0);
    red += spec * fog * 0.4;
  }
  outColor = vec4(tone * uSeed, clamp(red, 0.0, 1.0) * uSeed, 0.0, 1.0);
}
`;

const RAY = `
vec2 near(vec2 a, vec2 b) { return a.x < b.x ? a : b; }
vec2 map(vec3 p);
void main() {
  vec2 px = vec2(gl_FragCoord.x, uRes.y - gl_FragCoord.y);
  vec2 q = turn((aspect_uv(px) - uCam.xy) / uCam.z, uCam.w);
  vec3 ro = vec3(0.0, 0.0, -9.0);
  vec3 rd = normalize(vec3(q, 2.4));
  ro.yz = turn(ro.yz, uCam2.y);
  rd.yz = turn(rd.yz, uCam2.y);
  ro.xz = turn(ro.xz, uCam2.x);
  rd.xz = turn(rd.xz, uCam2.x);
  ro.y += uCam2.z;
  float s = 1.0;
  float m = -1.0;
  for (int i = 0; i < 120; i++) {
    vec2 d = map(ro + rd * s);
    if (d.x < 0.003) { m = d.y; break; }
    s += d.x * 0.85;
    if (s > 26.0) { break; }
  }
  float red = 0.0;
  float tone = 0.0;
  if (m >= 0.0) {
    vec3 p = ro + rd * s;
    vec2 e = vec2(0.004, -0.004);
    vec3 n = normalize(e.xyy * map(p + e.xyy).x + e.yyx * map(p + e.yyx).x + e.yxy * map(p + e.yxy).x + e.xxx * map(p + e.xxx).x);
    vec3 key = normalize(vec3(-0.55, 0.75, -0.65));
    float dif = clamp(dot(n, key), 0.0, 1.0);
    float rim = pow(1.0 - abs(dot(n, rd)), 3.0);
    float spec = pow(clamp(dot(reflect(rd, n), key), 0.0, 1.0), 24.0);
    float v = 0.07 + 0.72 * pow(dif, 1.3) + 0.35 * rim + 0.5 * spec;
    float ao = clamp(map(p + n * 0.25).x / 0.25, 0.35, 1.0);
    v *= ao;
    if (m > 2.5) { tone = 0.58 + 0.5 * v; }
    else if (m > 1.5) { v = m - 2.0; tone = v; }
    else if (m > 0.5) { red = v + 0.08; }
    else { tone = v; }
  }
  outColor = vec4(clamp(tone, 0.0, 1.0) * uSeed, clamp(red, 0.0, 1.0) * uSeed, 0.0, 1.0);
}
`;

const BIN = `
vec2 map(vec3 p) {
  vec2 d = vec2(max(p.y + 2.2, length(p.xz) - 3.6), 2.05);
  float r = length(p.xz);
  float a = atan(p.z, p.x);
  float squash = uB.y;
  vec3 b = p - vec3(0.0, -2.2, 0.0);
  float wide = 1.15 + b.y * 0.12 + squash * 0.25 * sin(clamp(b.y / 2.4, 0.0, 1.0) * PI);
  float ribs = 0.045 * cos(a * 18.0);
  float high = 2.45 * (1.0 - squash * 0.35);
  float wall = max(abs(length(b.xz) - wide - ribs) - 0.045, max(b.y - high, -b.y));
  float base = max(length(b.xz) - wide, abs(b.y - 0.05) - 0.06);
  float lip = length(vec2(length(b.xz) - 1.15 - high * 0.12, b.y - high)) - 0.085;
  d = near(d, vec2(min(wall * 0.8, base), 0.0));
  d = near(d, vec2(lip, 0.0));
  vec3 q = p - vec3(uA.x, uA.y, 0.0);
  q.xy = turn(q.xy, uA.z);
  q.xz = turn(q.xz, uA.w);
  float tile = box3(q, vec3(0.80, 0.80, 0.20), 0.18);
  float face = 0.0;
  if (tile < 0.05 && q.z < -0.10) {
    vec2 f = q.xy;
    f.x -= uD.w;
    vec2 g = vec2(abs(f.x) - 0.29, f.y - 0.17);
    float eye = length(g / vec2(1.0, 1.35)) - 0.125;
    float mouth = uB.x > 0.5 ? max(abs(length(f - vec2(0.0, -0.10)) - 0.30) - 0.065, f.y + 0.22) : max(abs(length(f - vec2(0.0, -0.56)) - 0.28) - 0.065, -(f.y + 0.42));
    float ink = min(eye, mouth);
    if (ink < 0.0) { face = 1.0; }
  }
  d = near(d, vec2(tile, face > 0.5 ? 2.0 : 3.0));
  for (int i = 0; i < 4; i++) {
    float k = float(i);
    vec2 o = i == 0 ? uB.zw : (i == 1 ? uC.xy : (i == 2 ? uC.zw : uD.xy));
    vec3 c = p - vec3(o, 0.10 * (k - 1.5));
    c.xy = turn(c.xy, uD.z * (k - 1.6) + uA.z * 0.6);
    float card = box3(c, vec3(0.40, 0.27, 0.05), 0.05);
    d = near(d, vec2(card, 1.0));
    vec3 m0 = vec3(uA.x, uA.y, 0.0);
    vec3 m1 = vec3(o, 0.10 * (k - 1.5));
    if (abs(o.x) < 4.6) { d = near(d, vec2(cone(p, m0, m1, 0.022, 0.022), 1.0)); }
  }
  return d;
}
`;

const TOWERS = `
uniform float uBlock[70];
vec2 map(vec3 p) {
  vec2 d = vec2(max(p.y + 1.6, max(abs(p.x) - 4.0, abs(p.z) - 2.9)), 2.05);
  vec2 id = clamp(floor(p.xz / 1.1 + 0.5), vec2(-3.0, -2.0), vec2(3.0, 2.0));
  for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++) {
    vec2 n = clamp(id + vec2(float(i), float(j)) * sign(p.xz - id * 1.1), vec2(-3.0, -2.0), vec2(3.0, 2.0));
    vec2 c = n * 1.1;
    float h = hash12(n + 20.0);
    float keep = 0.25 + 0.30 * h;
    int at = int(n.x + 3.0 + (n.y + 2.0) * 7.0 + 0.5);
    bool recent = at == 11;
    float low = box3(vec3(p.x - c.x, p.y + 1.6 - keep, p.z - c.y), vec3(0.40, keep, 0.40), 0.05);
    d = near(d, vec2(low, 0.0));
    float t = uBlock[at];
    float w = uBlock[at + 35];
    if (t > 0.02 && w > 0.0) {
      float top = box3(vec3(p.x - c.x, p.y + 1.6 - keep * 2.0 - t * 0.5 - 0.05, p.z - c.y), vec3(w, t * 0.5, w), 0.07);
      d = near(d, vec2(top * 0.9, recent ? 3.0 : 1.0));
    }
  }
  d.x = min(d.x, 0.6);
  return d;
}
`;

const PULSE = `
float beatShape(float x) {
  float p = exp(-pow((x - 0.18) / 0.035, 2.0)) * 0.12;
  float q = -exp(-pow((x - 0.285) / 0.012, 2.0)) * 0.14;
  float r = exp(-pow((x - 0.315) / 0.014, 2.0)) * 1.0;
  float s = -exp(-pow((x - 0.345) / 0.014, 2.0)) * 0.30;
  float t = exp(-pow((x - 0.55) / 0.06, 2.0)) * 0.20;
  return p + q + r + s + t;
}
void main() {
  vec2 px = vec2(gl_FragCoord.x, uRes.y - gl_FragCoord.y);
  vec2 q = aspect_uv(px);
  float wide = uRes.x / uRes.y;
  float x = (q.x / wide + 0.5) * uA.y;
  float headx = uA.x;
  float red = 0.0;
  float tone = 0.0;
  float y = beatShape(fract(x)) * uA.z + uA.w;
  float off = 9.0;
  vec2 last = vec2(0.0);
  for (int i = -16; i <= 16; i++) {
    float xx = x + float(i) * 0.0035;
    vec2 pt = vec2((xx / uA.y - 0.5) * wide, beatShape(fract(xx)) * uA.z + uA.w);
    if (i > -16) {
      vec2 pa = q - last;
      vec2 ba = pt - last;
      off = min(off, length(pa - ba * clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0)));
    }
    last = pt;
  }
  float age = headx - x;
  float glow = age >= 0.0 ? exp(-age * uB.x) : 0.0;
  red = smoothstep(uB.y * (0.6 + glow), 0.0, off) * glow;
  if (abs(age) < 0.02 && distance(q, vec2((headx / uA.y - 0.5) * wide, y)) < 0.022) { tone = 1.0; red = 0.0; }
  vec2 g = abs(fract(q * uB.z) - 0.5);
  if (red < 0.05 && tone < 0.5) { tone = max(tone, step(0.485, max(g.x, g.y)) * uB.w); }
  outColor = vec4(clamp(tone, 0.0, 1.0) * uSeed, clamp(red, 0.0, 1.0) * uSeed, 0.0, 1.0);
}
`;

export const SCENES: Record<string, string> = {
  cells: CELLS,
  bin: `uniform vec4 uD;\n${RAY}${BIN}`,
  towers: `${RAY}${TOWERS}`,
  pulse: PULSE,
};
