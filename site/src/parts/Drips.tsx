import { useCallback, useEffect, useRef } from "react"
import { Drops } from "../dots/drops"
import { Spring, rnd } from "../dots/motion"
import { type Draw, Scene } from "../dots/Scene"
import { BLEED } from "./Install"

type Vein = { at: number; rest: number; len: Spring; pull: number; wait: number }

export function Drips({ from, unit, odds, long, above = 0, dot = 4, pours, className }: { from: number[]; unit: number; odds: number; long: number; above?: number; dot?: number; pours?: boolean; className?: string }) {
  const box = useRef<HTMLSpanElement>(null)
  const mouse = useRef({ x: -999, y: -999, fast: 0 })
  const veins = useRef<Vein[]>(undefined)
  const drops = useRef<Drops>(undefined)
  if (!drops.current) drops.current = new Drops(1700)
  if (!veins.current)
    veins.current = from.map((at) => ({
      at,
      rest: rnd(at * 11 + 3) < odds ? 0.25 + 0.75 * rnd(at * 5 + 1) : 0,
      len: new Spring(0, 90, 12),
      pull: 0,
      wait: 0.8 + rnd(at * 23) * 7,
    }))

  useEffect(() => {
    const move = (e: PointerEvent) => {
      const r = box.current!.getBoundingClientRect()
      const x = e.clientX - r.left
      const m = mouse.current
      m.fast = Math.min(60, Math.abs(x - m.x))
      m.x = x
      m.y = e.clientY - r.top
    }
    const pour = () => {
      if (!pours) return
      for (const v of veins.current!) {
        v.pull = 0.5 + Math.random() * 0.9
        v.wait = Math.random() * 0.5
      }
    }
    addEventListener("pointermove", move, { passive: true })
    addEventListener(BLEED, pour)
    return () => {
      removeEventListener("pointermove", move)
      removeEventListener(BLEED, pour)
    }
  }, [pours])

  const draw = useCallback<Draw>(
    (c, { w, h, dpr, dt, still }) => {
      const cell = w / unit
      const d = Math.min(dot, cell)
      const m = mouse.current
      const near = m.y > -above && m.y < long * 1.4
      const snap = (at: number) => Math.round(((at + 0.5) * cell) / d - 0.5) * d
      c.setTransform(dpr, 0, 0, dpr, 0, 0)
      c.fillStyle = "#dc1f3a"
      c.beginPath()
      for (const v of veins.current!) {
        const x = snap(v.at)
        if (still) v.len.jump(v.rest * long)
        else {
          const off = Math.abs(x - m.x)
          if (near && m.fast > 0 && off < 26) v.pull = Math.min(1.5, v.pull + (m.fast / 60) * (1 - off / 26) * 0.9)
          v.pull *= Math.exp(-dt * 2.2)
          v.len.to = (v.rest + v.pull) * long
          v.len.step(dt)
          v.wait -= dt * (1 + v.pull * 9)
          if (v.wait < 0) {
            v.wait = 4 + Math.random() * 7
            if (v.len.x > d * 4) {
              drops.current!.add(x, v.len.x, 0, 40, v.pull > 0.5 ? 2 : 1)
              v.len.v = -v.len.x * 9
            }
          }
        }
        for (let y = 0; y < v.len.x; y += d) {
          c.moveTo(x + d * 0.96, y + d / 2)
          c.arc(x + d / 2, y + d / 2, d * 0.46, 0, 7)
        }
      }
      c.fill()
      m.fast = 0
      c.setTransform(1, 0, 0, 1, 0, 0)
      drops.current!.draw(c, dt, d, dpr, h)
    },
    [unit, long, above, dot],
  )
  return (
    <span ref={box} className={className}>
      <Scene draw={draw} className="block size-full" />
    </span>
  )
}
