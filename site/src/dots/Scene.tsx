import { useEffect, useRef } from "react"
import { quality } from "./dots"

export type Stage = { w: number; h: number; dpr: number; t: number; dt: number; still: boolean }
export type Draw = (c: CanvasRenderingContext2D, s: Stage) => void

export const calm = () => typeof matchMedia !== "undefined" && matchMedia("(prefers-reduced-motion: reduce)").matches

export const grid = (w: number, h: number, dot: number, dpr: number) => ({
  cols: Math.max(4, Math.ceil(w / (dot * 2))),
  rows: Math.max(2, Math.ceil(h / (dot * 4))),
  cell: [dot * 2 * dpr, dot * 4 * dpr] as [number, number],
})

const live = new Set<(dt: number) => void>()
let frame = 0
let last = 0
let slow = 0

const beat = (now: number) => {
  frame = requestAnimationFrame(beat)
  const gap = now - last
  if (gap < 11) return
  last = now
  if (gap < 250) {
    slow = Math.max(0, slow + (gap > 21 ? 1 : -0.5))
    if (slow > 40 && quality.fine > 1) {
      quality.fine--
      slow = 0
    }
  }
  const dt = Math.min(0.05, gap / 1000)
  for (const step of live) step(dt)
}

const join = (step: (dt: number) => void) => {
  live.add(step)
  if (live.size > 1) return
  last = performance.now()
  slow = 0
  frame = requestAnimationFrame(beat)
}

const leave = (step: (dt: number) => void) => {
  live.delete(step)
  if (!live.size) cancelAnimationFrame(frame)
}

export function Scene({ draw, className, refresh }: { draw: Draw; className?: string; refresh?: unknown }) {
  const ref = useRef<HTMLCanvasElement>(null)
  const latest = useRef(draw)
  const paint = useRef<() => void>(undefined)
  latest.current = draw

  useEffect(() => {
    const canvas = ref.current!
    const c = canvas.getContext("2d")!
    const still = calm()
    const s: Stage = { w: 0, h: 0, dpr: 1, t: 0, dt: 0, still }
    let seen = false
    const step = (dt: number) => {
      if (!s.w || !s.h) return
      s.dt = dt
      s.t += dt
      c.setTransform(1, 0, 0, 1, 0, 0)
      c.clearRect(0, 0, canvas.width, canvas.height)
      latest.current(c, s)
    }
    const resize = new ResizeObserver(([entry]) => {
      s.w = entry.contentRect.width
      s.h = entry.contentRect.height
      s.dpr = Math.min(2, devicePixelRatio || 1)
      canvas.width = Math.round(s.w * s.dpr)
      canvas.height = Math.round(s.h * s.dpr)
      if (seen) step(0)
    })
    const watch = new IntersectionObserver(
      ([entry]) => {
        seen = entry.isIntersecting
        if (seen) {
          step(0)
          if (!still) join(step)
        } else leave(step)
      },
      { rootMargin: "60px" },
    )
    paint.current = () => {
      if (still && seen) step(0)
    }
    resize.observe(canvas)
    watch.observe(canvas)
    return () => {
      leave(step)
      watch.disconnect()
      resize.disconnect()
    }
  }, [])

  useEffect(() => {
    paint.current?.()
  }, [refresh])

  return <canvas ref={ref} className={className} aria-hidden="true" />
}
