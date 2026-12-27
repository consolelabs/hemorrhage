import { useEffect, useRef } from "react"
import { calm } from "../dots/Scene"
import { cn } from "./cn"

export const count = (el: HTMLElement | null, from: number, to: number, show: (n: number) => string, long = 260) => {
  if (!el) return () => {}
  if (calm() || from === to) {
    el.textContent = show(to)
    return () => {}
  }
  const start = performance.now()
  let frame = 0
  const step = (now: number) => {
    const u = Math.min(1, Math.max(0, (now - start) / long))
    el.textContent = show(from + (to - from) * (1 - Math.pow(1 - u, 3)))
    if (u < 1) frame = requestAnimationFrame(step)
  }
  frame = requestAnimationFrame(step)
  return () => cancelAnimationFrame(frame)
}

export function Tally({ value, show, className }: { value: number; show: (n: number) => string; className?: string }) {
  const el = useRef<HTMLSpanElement>(null)
  const now = useRef(value)
  const first = useRef(show(value))
  useEffect(() => {
    const seen = (n: number) => {
      now.current = n
      return show(n)
    }
    return count(el.current, now.current, value, seen)
  }, [value, show])
  return (
    <span className={cn("tabular-nums", className)}>
      <span className="sr-only">{show(value)}</span>
      <span ref={el} aria-hidden="true">
        {first.current}
      </span>
    </span>
  )
}
