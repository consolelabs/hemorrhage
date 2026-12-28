import { useEffect, useRef } from "react"
import { calm } from "../dots/Scene"

export function useStrike<T extends HTMLElement>(kind: "slam" | "press" | "pour") {
  const ref = useRef<T>(null)
  useEffect(() => {
    const el = ref.current!
    if (calm() || el.getBoundingClientRect().top < innerHeight) return
    el.classList.add("wait")
    const watch = new IntersectionObserver(
      ([e]) => {
        if (!e.isIntersecting) return
        el.classList.remove("wait")
        el.classList.add(kind)
        watch.disconnect()
      },
      { threshold: 0.4 },
    )
    watch.observe(el)
    return () => {
      watch.disconnect()
      el.classList.remove("wait")
    }
  }, [kind])
  return ref
}
