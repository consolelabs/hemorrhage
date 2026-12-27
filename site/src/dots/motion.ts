export const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v))
export const lerp = (a: number, b: number, u: number) => a + (b - a) * u
export const ramp = (t: number, a: number, b: number) => clamp((t - a) / (b - a))
export const out3 = (u: number) => 1 - Math.pow(1 - u, 3)
export const out5 = (u: number) => 1 - Math.pow(1 - u, 5)
export const inOut3 = (u: number) => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2)
export const spring = (t: number, k = 170, c = 16) => {
  if (t <= 0) return 0
  const w0 = Math.sqrt(k)
  const z = c / (2 * w0)
  if (z >= 1) return 1 - Math.exp(-w0 * t) * (1 + w0 * t)
  const wd = w0 * Math.sqrt(1 - z * z)
  return 1 - Math.exp(-z * w0 * t) * (Math.cos(wd * t) + ((z * w0) / wd) * Math.sin(wd * t))
}
export const rnd = (n: number) => {
  let x = (Math.imul(n | 0, 0x9e3779b1) ^ 0x5bd1e995) >>> 0
  x = Math.imul(x ^ (x >>> 15), 0x85ebca6b) >>> 0
  x = Math.imul(x ^ (x >>> 13), 0xc2b2ae35) >>> 0
  return ((x ^ (x >>> 16)) >>> 0) / 4294967296
}

export class Spring {
  v = 0
  to: number
  constructor(
    public x: number,
    private k = 260,
    private c = 26,
  ) {
    this.to = x
  }
  step(dt: number) {
    for (let left = dt; left > 0; left -= 1 / 120) {
      const h = Math.min(left, 1 / 120)
      this.v += ((this.to - this.x) * this.k - this.v * this.c) * h
      this.x += this.v * h
    }
    return this.x
  }
  jump(x: number) {
    this.x = this.to = x
    this.v = 0
  }
}
