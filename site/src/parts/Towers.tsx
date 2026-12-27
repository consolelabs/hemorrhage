import { useCallback, useRef, useState } from "react"
import { drawDots } from "../dots/dots"
import { Drops } from "../dots/drops"
import { rnd } from "../dots/motion"
import { type Draw, Scene, grid } from "../dots/Scene"
import { type Eye, project } from "../dots/view"

const N = 35
const SAFE = 11
const tall = Array.from({ length: N }, (_, i) => (i === SAFE ? 2 : 0.45 + 1.25 * rnd(i * 13 + 5)))
const spots = Array.from({ length: N }, (_, i) => [((i % 7) - 3) * 1.1, (Math.floor(i / 7) - 2) * 1.1])

export function Towers() {
  const [left, setLeft] = useState(N - 1)
  const box = useRef<HTMLButtonElement>(null)
  const m = useRef<{ up: Uint8Array; size: Float32Array; speed: Float32Array; when: Float32Array; out: Float32Array; drops: Drops; eye: Eye; near: [number, number] | null; hurt: number }>(undefined)
  if (!m.current)
    m.current = {
      up: new Uint8Array(N).fill(1),
      size: new Float32Array(N).fill(1),
      speed: new Float32Array(N),
      when: new Float32Array(N).fill(-1),
      out: new Float32Array(70),
      drops: new Drops(1500),
      eye: { w: 1, h: 1, x: 0, y: 0, zoom: 1, yaw: 0, tip: 0, lift: 0 },
      near: null,
      hurt: 0,
    }

  const hit = (i: number) => {
    const s = m.current!
    if (i === SAFE) {
      s.speed[i] = -9
      return
    }
    if (!s.up[i]) return
    s.up[i] = 0
    s.speed[i] = -6
    const [px, py] = project(s.eye, spots[i][0], -0.4, spots[i][1])
    for (let n = 0; n < 7; n++) s.drops.add(px + (Math.random() - 0.5) * 20, py + (Math.random() - 0.5) * 24, (Math.random() - 0.5) * 420, -120 - Math.random() * 340)
    setLeft(s.up.reduce((a, b) => a + b, 0) - 1)
  }

  const click = () => {
    const s = m.current!
    if (left) {
      for (let i = 0; i < N; i++) if (s.up[i]) s.when[i] = 0.01 + (Math.hypot(spots[i][0] + 3.3, spots[i][1] + 2.2) / 7.5) * 0.55
    } else {
      for (let i = 0; i < N; i++) s.when[i] = -2 - (Math.hypot(spots[i][0] + 3.3, spots[i][1] + 2.2) / 7.5) * 0.45
      s.near = null
    }
    if (s.eye.w > 1 && matchMedia("(prefers-reduced-motion: reduce)").matches) {
      const on = left ? 0 : 1
      for (let i = 0; i < N; i++) if (i !== SAFE) s.size[i] = s.up[i] = on
      s.when.fill(-1)
      setLeft(on ? N - 1 : 0)
    }
  }

  const move = (e: React.PointerEvent) => {
    if (e.pointerType !== "mouse") return
    const r = box.current!.getBoundingClientRect()
    m.current!.near = [e.clientX - r.left, e.clientY - r.top]
  }

  const draw = useCallback<Draw>((c, { w, h, dpr, t, dt }) => {
    const s = m.current!
    Object.assign(s.eye, { w, h, x: 0, y: 0.07, zoom: 0.5, yaw: 0.55 + t * 0.1, tip: 0.6, lift: -0.1 })
    if (s.near) {
      let best = -1
      let off = 30
      for (let i = 0; i < N; i++) {
        const [px, py] = project(s.eye, spots[i][0], -1 + tall[i] * 0.3, spots[i][1])
        const d = Math.hypot(px - s.near[0], (py - s.near[1]) * 0.7)
        if (d < off && (s.up[i] || i === SAFE)) {
          off = d
          best = i
        }
      }
      if (best >= 0 && !(best === SAFE && s.hurt > 0)) hit(best)
      if (best === SAFE) s.hurt = 0.5
      s.near = null
    }
    s.hurt -= dt
    let built = false
    for (let i = 0; i < N; i++) {
      if (s.when[i] >= 0 && (s.when[i] -= dt) < 0) {
        s.when[i] = -1
        hit(i)
      } else if (s.when[i] <= -2 && (s.when[i] += dt) > -2) {
        s.when[i] = -1
        s.up[i] = 1
        built = true
      }
      const on = s.up[i]
      for (let rest = dt; rest > 0; rest -= 1 / 120) {
        const k = Math.min(rest, 1 / 120)
        s.speed[i] += ((on - s.size[i]) * (on ? 300 : 620) - s.speed[i] * (on ? 13 : 42)) * k
        s.size[i] = Math.max(on ? 0.12 : 0, s.size[i] + s.speed[i] * k)
      }
      const size = s.size[i]
      s.out[i] = size < 0.03 ? 0 : tall[i] * size
      s.out[i + N] = size < 0.03 ? 0 : 0.4 * Math.min(1.35, 1 + 0.42 * (1 - size))
    }
    if (built) setLeft(s.up.reduce((a, b) => a + b, 0) - 1)
    drawDots(c, {
      ...grid(w, h, w < 480 ? 2.5 : 3, dpr),
      scene: "towers",
      soft: true,
      time: 0,
      blocks: s.out,
      cam: [s.eye.x, s.eye.y, s.eye.zoom, 0],
      cam2: [s.eye.yaw, s.eye.tip, s.eye.lift, 0],
    })
    s.drops.draw(c, dt, w < 480 ? 2.5 : 3, dpr, h)
  }, [])

  return (
    <button ref={box} type="button" onClick={click} onPointerMove={move} className="block w-full cursor-pointer touch-pan-y border-0 bg-transparent p-0 text-left select-none">
      <Scene draw={draw} refresh={left} className="h-[360px] w-full sm:h-[500px]" />
      <span className="mt-2 block">
        <span className="text-hot">▸</span> {left ? "knock them down. the pale one is recent, so it stays." : "gone. click to build them back."}
      </span>
    </button>
  )
}
