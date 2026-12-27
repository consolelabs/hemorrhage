import { drawDots } from "./dots"
import { Drops } from "./drops"
import { Spring, clamp, rnd } from "./motion"
import { type Stage, grid } from "./Scene"

const HUB = [0, 0.24]
const PIVOT = [0.44, -0.62]
const REACH = 0.9
const FAR = Math.hypot(HUB[0] - PIVOT[0], HUB[1] - PIVOT[1])
const AIM = Math.atan2(HUB[1] - PIVOT[1], HUB[0] - PIVOT[0])
const RINGS = [8, 11, 14, 17, 20]
const FIRST = [0, 8, 19, 33, 50]
const TAU = Math.PI * 2
const LIP = 0.045
export const BLOCKS = 70

const where = Array.from({ length: BLOCKS }, (_, i) => {
  const ring = FIRST.findLastIndex((at) => at <= i)
  return { r: 0.205 + 0.084 * (ring + 0.62), a: (i - FIRST[ring] + 0.545) / RINGS[ring] }
})
const order = Array.from({ length: BLOCKS }, (_, i) => i).sort((a, b) => rnd(a * 7 + 3) - rnd(b * 7 + 3))

const turn = (x: number, y: number, a: number): [number, number] => {
  const c = Math.cos(a)
  const s = Math.sin(a)
  return [c * x - s * y, s * x + c * y]
}

export type Look = { x?: number; y?: number; zoom?: number; roll?: number; yaw?: number; tip?: number; dot: number; thread?: boolean; dim?: number; flow?: number }
export type Spot = { r: number; a: number; block: number }

export class Disk {
  size = new Float32Array(BLOCKS)
  private speed = new Float32Array(BLOCKS)
  private want = new Uint8Array(BLOCKS)
  drops = new Drops()
  spin = 0.35
  pace = 0.12
  rest = 0.12
  held = false
  arm = new Spring(1.6, 320, 25)
  yaw = new Spring(0, 70, 14)
  tip = new Spring(0, 70, 14)
  private wander = 0
  private look = { m: 1, w: 0, h: 0, x: 0, y: 0, zoom: 1, roll: 0, yaw: 0, tip: 0 }

  get full() {
    let n = 0
    for (const v of this.want) n += v
    return n
  }

  level(part: number, still = false) {
    const upto = Math.round(part * BLOCKS)
    order.forEach((i, n) => {
      if (n < upto) this.want[i] = 1
      else this.knock(i, 0, 0, still)
    })
    if (still) this.size.set(this.want)
  }

  back() {
    for (const i of order)
      if (!this.want[i]) {
        this.want[i] = 1
        return true
      }
    return false
  }

  grow(to: number) {
    for (let n = this.full; n < Math.min(to, BLOCKS); n++) this.back()
  }

  drain(to: number, quiet = false) {
    for (let n = this.full; n > Math.max(0, to); n--) this.knock(this.any(), 0, 0, quiet)
  }

  any() {
    for (let n = BLOCKS - 1; n >= 0; n--) if (this.want[order[n]]) return order[n]
    return -1
  }

  knock(i: number, vx = 0, vy = 0, quiet = false) {
    if (i < 0 || !this.want[i]) return false
    this.want[i] = 0
    this.speed[i] = 9
    if (quiet) this.size[i] = 0
    if (this.size[i] < 0.3) return true
    const { r, a } = where[i]
    const angle = (a + this.spin) * TAU
    const px = this.look.m * this.look.zoom * 0.392
    const fly = this.pace * TAU * r * px
    for (let n = 0; n < 5; n++) {
      const [x, y] = this.project(HUB[0] + Math.cos(angle) * (r + (Math.random() - 0.5) * 0.06), HUB[1] + Math.sin(angle) * (r + (Math.random() - 0.5) * 0.06), LIP)
      const kick = 0.4 + Math.random() * 0.5
      this.drops.add(x + (Math.random() - 0.5) * 18, y + (Math.random() - 0.5) * 12, vx * kick - Math.sin(angle) * fly * kick + (Math.random() - 0.5) * 70, vy * kick - Math.cos(angle) * fly * kick - Math.random() * 90)
    }
    return true
  }

  chase(r: number) {
    const d = clamp(r, 0.2, 0.62)
    this.arm.to = AIM - Math.acos(clamp((REACH * REACH + FAR * FAR - d * d) / (2 * REACH * FAR), -1, 1))
    this.wander = 0.9
  }

  under() {
    const x = PIVOT[0] + REACH * Math.cos(this.arm.x) - HUB[0]
    const y = PIVOT[1] + REACH * Math.sin(this.arm.x) - HUB[1]
    return this.spot(Math.hypot(x, y), Math.atan2(y, x))
  }

  private spot(r: number, a: number): Spot {
    const ring = Math.floor((r - 0.205) / 0.084)
    if (ring < 0 || ring > 4) return { r, a, block: -1 }
    const at = (((a / TAU - this.spin) % 1) + 1) % 1
    return { r, a, block: FIRST[ring] + Math.floor(at * RINGS[ring]) }
  }

  project(X: number, Y: number, Z: number): [number, number] {
    const v = this.look
    const [x, z] = turn(X, Z, -v.yaw)
    const [y, deep] = turn(Y, z, -v.tip)
    const f = 1.96 / (5 - deep)
    const [u, w] = turn(x * f, y * f, -v.roll)
    return [v.w / 2 + (u * v.zoom + v.x) * v.m, v.h / 2 - (w * v.zoom + v.y) * v.m]
  }

  pick(px: number, py: number): Spot {
    const v = this.look
    const [qx, qy] = turn(((px - v.w / 2) / v.m - v.x) / v.zoom, ((v.h / 2 - py) / v.m - v.y) / v.zoom, v.roll)
    const [oy, oz] = turn(0, 5, v.tip)
    const [dy, dz] = turn(qy, -1.96, v.tip)
    const [ox, oz2] = turn(0, oz, v.yaw)
    const [dx, dz2] = turn(qx, dz, v.yaw)
    const s = (LIP - oz2) / dz2
    const x = ox + dx * s - HUB[0]
    const y = oy + dy * s - HUB[1]
    return this.spot(Math.hypot(x, y), Math.atan2(y, x))
  }

  draw(c: CanvasRenderingContext2D, s: Stage, look: Look) {
    const { dt, still } = s
    const g = grid(s.w, s.h, look.dot, s.dpr)
    const time = still ? 1.1 : 1.1 + s.t * 0.6
    if (!still) {
      if (!this.held) {
        this.pace += (this.rest - this.pace) * (1 - Math.exp(-dt * 0.9))
        this.spin += this.pace * dt
      }
      this.wander -= dt
      if (this.wander < 0) {
        this.wander = 0.35 + Math.random() * (0.4 / this.rest) * 0.25
        this.arm.to = 1.36 + Math.random() * 0.44
      }
      this.arm.step(dt)
      this.yaw.step(dt)
      this.tip.step(dt)
      for (let left = dt; left > 0; left -= 1 / 120) {
        const h = Math.min(left, 1 / 120)
        for (let i = 0; i < BLOCKS; i++) {
          const on = this.want[i]
          this.speed[i] += ((on - this.size[i]) * (on ? 520 : 900) - this.speed[i] * (on ? 24 : 46)) * h
          this.size[i] = Math.max(0, this.size[i] + this.speed[i] * h)
        }
      }
    }
    const w = g.cols * look.dot * 2
    const h = g.rows * look.dot * 4
    const wide = w / h
    const shift = look.thread && wide > 1.15 ? -wide * 0.5 + 0.45 : 0
    this.look = {
      m: Math.min(w, h),
      w,
      h,
      x: (look.x ?? 0) + shift,
      y: (look.y ?? 0) + 0.05,
      zoom: look.zoom ?? 1,
      roll: look.roll ?? 0,
      yaw: 0.2 + 0.16 * Math.sin(time * 0.45) + (look.yaw ?? 0) + this.yaw.x,
      tip: 0.26 + 0.05 * Math.sin(time * 0.37 + 1) + (look.tip ?? 0) + this.tip.x,
    }
    const ok = drawDots(c, {
      ...g,
      time,
      thread: look.thread ? 1 : 0,
      spin: this.spin,
      arm: this.arm.x,
      blocks: this.size,
      flow: look.flow ?? 0,
      dim: look.dim,
      cam: [look.x ?? 0, look.y ?? 0, look.zoom ?? 1, look.roll ?? 0],
      cam2: [(look.yaw ?? 0) + this.yaw.x, (look.tip ?? 0) + this.tip.x, look.thread ? 0 : 1, -1],
    })
    if (ok) this.drops.draw(c, dt, look.dot, s.dpr, s.h)
    return ok
  }
}
