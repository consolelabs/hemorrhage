import { useCallback, useEffect, useRef, useState } from "react"
import { drawDots } from "../dots/dots"
import { Spring, clamp } from "../dots/motion"
import { type Draw, Scene, calm, grid } from "../dots/Scene"
import { Stamp } from "../ui/ink"
import { useStrike } from "../ui/strike"
import { Tabs, TabsList, TabsTab } from "../ui/tabs"

const runs = {
  clean: { ours: 4.1, theirs: 224, times: 54 },
  purge: { ours: 1.4, theirs: 13.1, times: 9 },
}
type Run = keyof typeof runs

const clock = (s: number, whole: boolean) => (s < 60 ? `${s.toFixed(whole ? 0 : 1)} s` : `${Math.floor(s / 60)} min ${Math.floor(s % 60)} s`)

export function Race() {
  const [run, setRun] = useState<Run>("clean")
  const [lap, setLap] = useState(0)
  const [done, setDone] = useState(0)
  const box = useRef<HTMLDivElement>(null)
  const mine = useRef<HTMLDivElement>(null)
  const other = useRef<HTMLDivElement>(null)
  const myTime = useRef<HTMLSpanElement>(null)
  const otherTime = useRef<HTMLSpanElement>(null)
  const skip = useRef(false)
  const shout = useStrike<HTMLHeadingElement>("slam")
  const { ours, theirs, times } = runs[run]

  useEffect(() => {
    const watch = new IntersectionObserver(
      ([e]) => {
        if (!e.isIntersecting) return
        setLap((n) => n || 1)
        watch.disconnect()
      },
      { threshold: 0.5 },
    )
    watch.observe(box.current!)
    return () => watch.disconnect()
  }, [])

  useEffect(() => {
    const show = (t: number) => {
      const a = Math.min(t, ours)
      mine.current!.style.transform = `translateX(${(a / theirs) * 100}%)`
      other.current!.style.transform = `translateX(${(t / theirs - 1) * 100}%)`
      myTime.current!.textContent = clock(a, false)
      otherTime.current!.textContent = clock(t, theirs > 60)
      setDone(t >= theirs ? 2 : t >= ours ? 1 : 0)
    }
    if (!lap) return show(0)
    if (calm()) return show(theirs)
    let frame = 0
    let last = performance.now()
    let t = 0
    let from = -1
    let rush = 0
    skip.current = false
    const step = (now: number) => {
      const dt = Math.max(0, now - last) / 1000
      last = now
      if (skip.current) {
        if (from < 0) from = t
        rush = Math.min(1, rush + dt / 0.8)
        t = from + (theirs - from) * (1 - Math.pow(1 - rush, 4))
        if (rush === 1) t = theirs
      } else t = Math.min(theirs, t + dt)
      show(t)
      if (t < theirs) frame = requestAnimationFrame(step)
    }
    frame = requestAnimationFrame(step)
    return () => cancelAnimationFrame(frame)
  }, [lap, ours, theirs])

  const flow = useRef({ z: 0, y: 0, pace: new Spring(1.5, 60, 14), x: new Spring(0, 60, 13), up: new Spring(0, 60, 13) })
  const lean = (e: React.PointerEvent) => {
    const r = e.currentTarget.getBoundingClientRect()
    flow.current.x.to = ((e.clientX - r.left) / r.width - 0.5) * 0.9
    flow.current.up.to = (0.5 - (e.clientY - r.top) / r.height) * 0.5
  }
  const draw = useCallback<Draw>((c, { w, h, dpr, t, dt }) => {
    const f = flow.current
    if (dt) {
      const speed = Math.abs(scrollY - f.y) / dt
      f.pace.to = 1.5 + clamp(speed / 260, 0, 11)
    }
    f.y = scrollY
    f.z += Math.max(0.6, f.pace.step(dt)) * dt
    drawDots(c, {
      ...grid(w, h, w < 700 ? 3 : 4, dpr),
      scene: "cells",
      soft: true,
      time: t * 0.7,
      a: [4 + f.z, 0.8, 0.2, 0],
      cam: [0.2 * Math.sin(t * 0.5) + f.x.step(dt), 0.2 + f.up.step(dt), 0.72, t * 0.03],
      dim: 0.66,
    })
  }, [])

  return (
    <section id="speed">
      <div onPointerMove={lean} className="relative flex h-[clamp(200px,30vw,460px)] items-center overflow-clip">
        <Scene draw={draw} className="absolute inset-0 size-full" />
        <h2 ref={shout} className="grain relative w-full text-center font-shout text-[clamp(4rem,18.4vw,19rem)] leading-none font-normal whitespace-nowrap uppercase [-webkit-text-stroke:0.05em_var(--color-ground)] [paint-order:stroke_fill]">
          bloody fast.
        </h2>
      </div>
      <div ref={box} className="page pt-12 pb-[clamp(72px,9vw,136px)]">
        <div className="flex flex-wrap items-center justify-between gap-x-10 gap-y-3">
          <Tabs value={run} onValueChange={(v) => (setRun(v as Run), setLap((n) => n + 1))}>
            <TabsList aria-label="Race">
              <TabsTab value="clean">clean</TabsTab>
              <TabsTab value="purge">purge</TabsTab>
            </TabsList>
          </Tabs>
          <button type="button" className="go cursor-pointer border-0 bg-transparent p-0 pointer-coarse:min-h-11" onClick={() => (done === 2 ? setLap((n) => n + 1) : (skip.current = true))}>
            {done === 2 ? "run it again" : "skip to the end"}
          </button>
        </div>

        <p className="mt-9 font-bold">hemorrhage</p>
        <div className="relative mt-2 h-[72px] overflow-hidden">
          <div ref={mine} className="absolute inset-0 -left-full flex w-[200%]">
            <div className="hatch hatch-red h-full w-1/2" />
            <span ref={myTime} className="self-center pl-5 text-[2rem] font-bold whitespace-nowrap text-hot tabular-nums sm:text-[2.75rem]">
              0.0 s
            </span>
          </div>
          {done > 0 && (
            <span className="absolute inset-y-0 right-1 flex items-center">
              <Stamp tilt press className="text-[1.375rem] leading-[1.4] [animation-delay:0s] sm:text-[2.75rem] sm:leading-[1.25]">
                {times}× FASTER
              </Stamp>
            </span>
          )}
        </div>
        <p className="hush mt-7">another cleaning tool</p>
        <div className="hatch relative mt-2 h-[72px] overflow-hidden">
          <div ref={other} className="hatch hatch-grey h-full" style={{ transform: "translateX(-100%)" }} />
          <span ref={otherTime} className="absolute inset-y-0 right-0 flex items-center bg-[#262626] px-5 text-[1.5rem] font-bold tabular-nums sm:text-[2rem]">
            0 s
          </span>
        </div>
        <p className="hush mt-6 max-w-[74ch] text-pretty">this runs in real time. same mac, same disk, previews only. middle of three runs on an M4 Pro, 27 december 2026.</p>
        <p className="sr-only">
          clean took hemorrhage 4.1 seconds and the other tool 3 minutes 44 seconds. purge took 1.4 seconds and 13.1 seconds.
        </p>
      </div>
    </section>
  )
}
