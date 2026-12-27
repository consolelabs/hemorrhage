import { useCallback, useRef, useState } from "react"
import { drawDots } from "../dots/dots"
import { Spring, clamp } from "../dots/motion"
import { type Draw, Scene, calm, grid } from "../dots/Scene"
import { type Eye, wall } from "../dots/view"

const HOME = 1.75
const MOUTH = 0.75
const FLOOR = -1.35
const FALL = 30
const rest = [
  [-1.85, 0.45],
  [1.85, 0.6],
  [-2.05, -0.8],
  [2.05, -0.7],
]

type Mode = "home" | "held" | "air" | "in"

export function Bin() {
  const [inside, setInside] = useState(false)
  const box = useRef<HTMLButtonElement>(null)
  const m = useRef<{
    mode: Mode
    x: Spring
    y: Spring
    lean: Spring
    look: Spring
    squash: Spring
    files: { x: Spring; y: Spring }[]
    eye: Eye
    hold: [number, number]
    last: [number, number, number]
    moved: number
    down: number
  }>(undefined)
  if (!m.current)
    m.current = {
      mode: "home",
      x: new Spring(0, 150, 14),
      y: new Spring(HOME, 150, 14),
      lean: new Spring(0, 160, 11),
      look: new Spring(0, 120, 16),
      squash: new Spring(0, 420, 15),
      files: rest.map(([x, y], i) => ({ x: new Spring(x, 95 + i * 9, 9), y: new Spring(HOME + y, 95 + i * 9, 9) })),
      eye: { w: 1, h: 1, x: 0, y: 0, zoom: 1, yaw: 0, tip: 0, lift: 0 },
      hold: [0, 0],
      last: [0, 0, 0],
      moved: 0,
      down: 0,
    }

  const set = (mode: Mode) => {
    const s = m.current!
    if ((mode === "in") !== (s.mode === "in")) setInside(mode === "in")
    s.mode = mode
  }

  const aim = (toward: number, away: number) => {
    const s = m.current!
    const up = s.y.v
    const drop = s.y.x - MOUTH
    const inner = up * up + 2 * FALL * drop
    if (inner <= 0) return
    const t = (up + Math.sqrt(inner)) / FALL
    if (Math.abs(s.x.x + s.x.v * t) < (s.x.x * s.x.v < 0 ? toward : away)) s.x.v = -s.x.x / t
  }

  const spot = (e: React.PointerEvent) => {
    const r = box.current!.getBoundingClientRect()
    return wall(m.current!.eye, e.clientX - r.left, e.clientY - r.top)
  }

  const down = (e: React.PointerEvent) => {
    const s = m.current!
    const [x, y] = spot(e)
    s.moved = 0
    if (e.pointerType === "touch" || Math.abs(x - s.x.x) > 1.05 || Math.abs(y - s.y.x) > 1.05) return
    e.currentTarget.setPointerCapture(e.pointerId)
    s.hold = [x - s.x.x, y - s.y.x]
    s.last = [x, y, e.timeStamp]
    s.down = 1
  }

  const move = (e: React.PointerEvent) => {
    const s = m.current!
    const [x, y] = spot(e)
    s.look.to = clamp((x - s.x.x) * 0.05, -0.14, 0.14)
    if (!s.down) return
    const [lx, ly, at] = s.last
    s.moved += Math.hypot(x - lx, y - ly)
    if (s.moved < 0.12) return
    if (s.mode !== "held") set("held")
    const took = Math.max(6, e.timeStamp - at) / 1000
    s.x.v += ((x - lx) / took - s.x.v) * 0.45
    s.y.v += ((y - ly) / took - s.y.v) * 0.45
    s.x.x = x - s.hold[0]
    s.y.x = y - s.hold[1]
    s.last = [x, y, e.timeStamp]
  }

  const up = (e: React.PointerEvent) => {
    const s = m.current!
    if (!s.down) return
    s.down = 0
    if (s.mode !== "held") return
    if (e.timeStamp - s.last[2] > 80) s.x.v = s.y.v = 0
    s.x.v = clamp(s.x.v, -12, 12)
    s.y.v = clamp(s.y.v, -22, 16)
    set("air")
    aim(6, 1.6)
  }

  const click = () => {
    const s = m.current!
    if (s.moved > 0.12) return
    if (calm()) return set(s.mode === "in" ? "home" : "in")
    if (s.mode === "in") {
      set("home")
      s.y.v = 13
      return
    }
    set("air")
    s.x.v = 0
    s.y.v = 6.5
    aim(9, 9)
  }

  const draw = useCallback<Draw>((c, { w, h, dpr, t, dt, still }) => {
    const s = m.current!
    const v = s.eye
    Object.assign(v, { w, h, x: 0, y: -0.035, zoom: 0.66, yaw: still ? 0.12 : 0.12 + Math.sin(t * 0.3) * 0.14, tip: 0.24, lift: 0.3 })
    if (still) {
      const y = s.mode === "in" ? 0.2 : HOME
      s.x.jump(0)
      s.y.jump(y)
      s.files.forEach((f, i) => (f.x.jump(s.mode === "in" ? rest[i][0] * 0.58 : rest[i][0]), f.y.jump(s.mode === "in" ? 0.42 - (i >> 1) * 0.5 : y + rest[i][1])))
    } else if (s.mode === "home") {
      s.x.to = 0
      s.y.to = HOME + Math.sin(t * 2.6) * 0.06
      s.x.step(dt)
      s.y.step(dt)
    } else if (s.mode === "in") {
      s.x.to = 0
      s.y.to = 0.2
      s.x.step(dt)
      s.y.step(dt)
    } else if (s.mode === "air") {
      for (let left = dt; left > 0; left -= 1 / 240) {
        const k = Math.min(left, 1 / 240)
        const was = s.y.x
        s.y.v -= FALL * k
        s.x.x += s.x.v * k
        s.y.x += s.y.v * k
        if (s.y.v < 0 && was >= MOUTH && s.y.x < MOUTH) {
          if (Math.abs(s.x.x) < 1.0) {
            s.squash.v = clamp(-s.y.v, 6, 16)
            set("in")
            break
          }
          if (Math.abs(s.x.x) < 2.1) {
            s.y.v *= -0.35
            s.x.v = Math.sign(s.x.x) * Math.max(4, Math.abs(s.x.v))
            s.squash.v = 5
          }
        }
        if (s.y.x < FLOOR) {
          s.y.x = FLOOR
          s.y.v *= -0.4
          s.x.v *= 0.55
          if (Math.abs(s.y.v) < 3) set("home")
        }
        if (Math.abs(s.x.x) > (3.75 * w) / Math.min(w, h) / v.zoom / 2 + 1) set("home")
      }
    }
    if (!s.down) s.look.to *= Math.exp(-dt * 0.8)
    s.lean.to = clamp(-s.x.v * 0.045, -0.7, 0.7) + (s.mode === "in" ? 0.22 : Math.sin(t * 2.1) * 0.05)
    s.lean.step(dt)
    s.look.step(dt)
    s.squash.step(dt)
    if (!still)
      s.files.forEach((f, i) => {
        const home = s.mode === "in"
        f.x.to = home ? rest[i][0] * 0.58 : s.x.x + rest[i][0]
        f.y.to = home ? 0.42 - (i >> 1) * 0.5 : s.y.x + rest[i][1] + Math.sin(t * 2.4 + i * 1.7) * 0.07
        f.x.step(dt)
        f.y.step(dt)
      })
    const at = (i: number) => [s.files[i].x.x, s.files[i].y.x]
    drawDots(c, {
      ...grid(w, h, w < 480 ? 2.5 : 3, dpr),
      scene: "bin",
      soft: true,
      time: 0,
      a: [s.x.x, s.y.x, s.lean.x, 0.16 + s.look.x],
      b: [s.mode === "in" || s.mode === "air" ? 0 : 1, clamp(s.squash.x, -0.3, 0.9), ...(at(0) as [number, number])],
      c: [...at(1), ...at(2)] as [number, number, number, number],
      d: [...at(3), 0.16, s.look.x] as [number, number, number, number],
      cam: [v.x, v.y, v.zoom, 0],
      cam2: [v.yaw, v.tip, v.lift, 0],
    })
  }, [])

  return (
    <button
      ref={box}
      type="button"
      onPointerDown={down}
      onPointerMove={move}
      onPointerUp={up}
      onPointerCancel={up}
      onClick={click}
      className="block w-full cursor-grab touch-pan-y border-0 bg-transparent p-0 text-left select-none active:cursor-grabbing"
    >
      <Scene draw={draw} refresh={inside} className="h-[360px] w-full sm:h-[500px]" />
      <span className="mt-2 block">
        <span className="text-hot">▸</span> {inside ? "changed your mind? take it back out." : "throw it in the bin."}
      </span>
    </button>
  )
}
