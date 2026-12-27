type Drop = { x: number; y: number; vx: number; vy: number; wide: number; age: number }

const RED = "#dc1f3a"
const MOST = 260
const sprites = new Map<string, HTMLCanvasElement>()

const sprite = (wide: number, long: number, dot: number, dpr: number) => {
  const key = `${wide}-${long}-${dot}-${dpr}`
  const got = sprites.get(key)
  if (got) return got
  const made = document.createElement("canvas")
  made.width = Math.ceil(wide * dot * dpr)
  made.height = Math.ceil(long * dot * dpr)
  const c = made.getContext("2d")!
  c.scale(dpr, dpr)
  c.fillStyle = RED
  c.beginPath()
  const half = wide / 2
  for (let k = 0; k < long; k++) {
    const up = (k + 0.5) / long
    const girth = up < 0.32 ? half * Math.sqrt(1 - Math.pow((0.32 - up) / 0.42, 2)) : half * (1 - (up - 0.32) / 0.72)
    for (let j = 0; j < wide; j++) {
      if (Math.abs(j + 0.5 - half) > Math.max(girth, wide % 2 ? 0.2 : 0.6)) continue
      const x = (j + 0.5) * dot
      const y = (long - k - 0.5) * dot
      c.moveTo(x + dot * 0.46, y)
      c.arc(x, y, dot * 0.46, 0, 7)
    }
  }
  c.fill()
  sprites.set(key, made)
  return made
}

export class Drops {
  all: Drop[] = []
  constructor(private pull = 2300) {}
  add(x: number, y: number, vx: number, vy: number, wide = 1 + Math.floor(Math.random() * Math.random() * 5.4)) {
    if (this.all.length >= MOST) this.all.shift()
    this.all.push({ x, y, vx, vy, wide, age: 0 })
  }
  draw(c: CanvasRenderingContext2D, dt: number, dot: number, dpr: number, floor: number) {
    if (!this.all.length) return
    let kept = 0
    for (const d of this.all) {
      d.age += dt
      d.vy += this.pull * dt
      d.vx *= Math.exp(-dt * 1.4)
      d.x += d.vx * dt
      d.y += d.vy * dt
      const long = Math.max(d.wide, Math.min(16, 1 + Math.round(Math.abs(d.vy) / 95)))
      if (d.y - long * dot > floor || d.age > 4) continue
      this.all[kept++] = d
      const pic = sprite(d.wide, long, dot, dpr)
      c.drawImage(pic, Math.round(d.x / dot - d.wide / 2) * dot * dpr, (Math.round(d.y / dot) - long) * dot * dpr)
    }
    this.all.length = kept
  }
}
