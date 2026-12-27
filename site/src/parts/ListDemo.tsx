import { useCallback, useEffect, useId, useRef, useState } from "react"
import { BLOCKS, Disk } from "../dots/disk"
import { out3 } from "../dots/motion"
import { type Draw, Scene, calm } from "../dots/Scene"
import { cn } from "../ui/cn"
import { Stamp } from "../ui/ink"
import { Key } from "../ui/key"
import { type Listing, type Path, comma, gb } from "./demo-data"
import { Hint, Screen, Total } from "./term"

type Phase = "list" | "confirm" | "scan" | "wipe" | "done"
const WIPE = 1.7
const SCAN = 0.95
const FULL = Math.round(BLOCKS * 0.56)

const Paths = ({ all }: { all: Path[] }) =>
  all.map(([path, size], i) => (
    <li key={path} className="print flex gap-4" style={{ "--i": i } as React.CSSProperties}>
      <span className="w-[9ch] shrink-0 text-right text-soft">{gb(size)}</span>
      <span className="min-w-0 truncate">{path}</span>
    </li>
  ))

export function ListDemo({ name, data, free, onGone }: { name: string; data: Listing; free: number; onGone: (n: number) => void }) {
  const [on, setOn] = useState(() => data.rows.map((r) => r.on))
  const [at, setAt] = useState(0)
  const [phase, setPhase] = useState<Phase>("list")
  const disk = useRef<Disk>(undefined)
  const run = useRef({ phase, u: 0 })
  const box = useRef<HTMLUListElement>(null)
  const main = useRef<HTMLDivElement>(null)
  const part = useRef<HTMLSpanElement>(null)
  const more = useRef<HTMLSpanElement>(null)
  const bar = useRef<HTMLDivElement>(null)
  const brush = useRef<boolean | null>(null)
  const pressed = useRef(false)
  const used = useRef(false)
  const id = useId()
  if (!disk.current) disk.current = new Disk()
  if (run.current.phase !== phase) run.current = { phase, u: 0 }

  const picked = data.rows.filter((_, i) => on[i])
  const total = picked.reduce((n, r) => n + r.gb, 0)
  const listed = picked.reduce((n, r) => n + (r.listed ?? r.gb), 0)
  const found = data.rows.filter((r) => r.on).reduce((n, r) => n + r.gb, 0)
  const share = total / data.rows.filter((r) => r.on || data.rows.every((x) => !x.on)).reduce((n, r) => n + r.gb, 0)
  const items = data.files === data.rows.length ? picked.length : data.files * share
  const noun = data.noun[picked.length === 1 ? 0 : 1]

  const go = (next: Phase) => {
    used.current = true
    setPhase(next)
  }
  const set = (i: number, value: boolean) => {
    setAt(i)
    setOn((v) => (v[i] === value ? v : v.map((x, k) => (k === i ? value : x))))
  }
  const toggle = (i: number) => set(i, !on[i])
  const again = () => {
    onGone(0)
    setOn(data.rows.map((r) => r.on))
    setAt(0)
    go(calm() ? "list" : "scan")
  }

  useEffect(() => {
    const lift = () => (brush.current = null)
    addEventListener("pointerup", lift)
    addEventListener("pointercancel", lift)
    return () => {
      removeEventListener("pointerup", lift)
      removeEventListener("pointercancel", lift)
    }
  }, [])

  useEffect(() => {
    if (phase !== "wipe" && phase !== "scan") return
    const long = calm() ? 0.01 : phase === "wipe" ? WIPE : SCAN
    const start = performance.now()
    let frame = 0
    const step = (now: number) => {
      const u = Math.min(1, Math.max(0, (now - start) / 1000 / long))
      run.current.u = u
      if (part.current) part.current.textContent = phase === "scan" ? gb(found * out3(u)) : `${Math.floor(u * 100)}%`
      if (more.current) more.current.textContent = comma(items * u)
      if (bar.current) bar.current.style.transform = `translateX(${-u * 100}%)`
      if (u < 1) frame = requestAnimationFrame(step)
      else setPhase(phase === "wipe" ? "done" : "list")
    }
    frame = requestAnimationFrame(step)
    return () => cancelAnimationFrame(frame)
  }, [phase])

  useEffect(() => {
    if (phase === "done") onGone(data.trash ? 0 : total)
    if (!used.current) return
    if (phase === "list") box.current?.focus({ preventScroll: true })
    else main.current?.querySelector<HTMLElement>(".key")?.focus({ preventScroll: true })
  }, [phase])

  const draw = useCallback<Draw>((c, s) => {
    const d = disk.current!
    const { phase: now, u } = run.current
    const busy = now === "wipe" || now === "scan"
    d.rest = busy ? 0.5 : 0.1
    if (now === "scan") d.grow(Math.floor(out3(u) * FULL))
    if (now === "wipe") {
      if (u < 0.08) d.grow(FULL)
      else d.drain(Math.ceil((1 - (u - 0.08) / 0.86) * FULL))
    }
    if (now === "done") d.drain(0, s.still)
    d.draw(c, s, { dot: s.w < 480 ? 2.5 : 3.5, thread: true, flow: now === "wipe" ? 1 : now === "done" ? 0.12 : 0 })
  }, [])

  const onKeyDown = (e: React.KeyboardEvent) => {
    if (e.metaKey || e.ctrlKey || e.altKey) return
    const button = (e.target as HTMLElement).tagName === "BUTTON"
    if (e.key === "Escape" && phase === "confirm") return go("list")
    if (phase !== "list") return
    const n = data.rows.length
    const act: Record<string, () => void> = {
      ArrowDown: () => setAt((at + 1) % n),
      j: () => setAt((at + 1) % n),
      ArrowUp: () => setAt((at + n - 1) % n),
      k: () => setAt((at + n - 1) % n),
      a: () => setOn(on.map(() => !on.every(Boolean))),
      i: () => setOn(on.map((x) => !x)),
      ...(button ? {} : { " ": () => toggle(at), Enter: () => picked.length && go("confirm") }),
    }
    if (!act[e.key]) return
    e.preventDefault()
    act[e.key]()
  }

  const stage = phase === "scan" || phase === "wipe" || phase === "done"

  return (
    <Screen
      command={name}
      hint={phase === "list" ? data.hint : phase === "confirm" ? "last look. enter again, or esc." : undefined}
      onKeyDown={onKeyDown}
      keys={
        phase === "list" ? (
          <>
            <Key off={!picked.length} onClick={() => picked.length && go("confirm")}>
              enter ↵
            </Key>
            <Hint k="space" onClick={() => toggle(at)}>
              tick
            </Hint>
            <Hint k="a" onClick={() => setOn(on.map(() => !on.every(Boolean)))}>
              all
            </Hint>
            <Hint k="i" onClick={() => setOn(on.map((x) => !x))}>
              invert
            </Hint>
          </>
        ) : null
      }
    >
      {phase === "list" && (
        <div>
          <p className="font-bold">{data.title}</p>
          <Total value={listed}>{picked.length} selected</Total>
          <ul
            ref={box}
            role="listbox"
            aria-label={`${name}: what can go`}
            aria-multiselectable="true"
            aria-activedescendant={`${id}-${at}`}
            tabIndex={0}
            className="group mt-3 list-none p-0 outline-none"
          >
            {data.rows.map((r, i) => (
              <li
                key={i}
                id={`${id}-${i}`}
                role="option"
                aria-selected={on[i]}
                onPointerDown={(e) => {
                  if (e.pointerType !== "mouse" || e.button) return
                  pressed.current = true
                  brush.current = !on[i]
                  set(i, !on[i])
                }}
                onPointerEnter={(e) => e.pointerType === "mouse" && brush.current !== null && set(i, brush.current)}
                onClick={() => {
                  if (!pressed.current) toggle(i)
                  pressed.current = false
                }}
                style={{ "--i": i } as React.CSSProperties}
                className={cn(
                  "print -mx-2 grid cursor-pointer grid-cols-[2ch_2ch_2ch_minmax(0,1fr)_9ch] items-center gap-x-1 px-2 select-none can-hover:bg-white/5 md:grid-cols-[2ch_2ch_2ch_minmax(0,1fr)_10ch_24ch_10ch] pointer-coarse:py-1",
                  i === at && "group-focus-visible:bg-white/8",
                )}
              >
                <span className="text-hot">{i === at ? "➤" : ""}</span>
                <span className="relative">
                  <span className="text-faint">○</span>
                  <span className={cn("tick absolute inset-0 text-hot", !on[i] && "tick-off")}>●</span>
                </span>
                <span className="text-[#565656]">{r.branch ?? "─"}</span>
                <span className={cn("truncate", i === at && "font-bold", !on[i] && "text-soft")}>{r.name}</span>
                <span className={cn("text-right", i === at && "font-bold", !on[i] && "text-soft")}>{gb(r.listed ?? r.gb)}</span>
                <span className="truncate pl-6 text-soft max-md:hidden">{r.detail}</span>
                <span className="text-right text-soft max-md:hidden">{r.age}</span>
              </li>
            ))}
          </ul>
          <p className="mt-3 truncate text-soft">path {data.rows[at].paths[0][0]}</p>
        </div>
      )}

      {phase === "confirm" && (
        <div ref={main} className="flex flex-1 flex-col">
          <p className="mb-4 font-bold">{data.trash ? "MOVE TO TRASH" : "DELETE FOR GOOD"}</p>
          <ul className="max-h-[420px] list-none overflow-y-auto p-0">
            <Paths all={picked.flatMap((r) => r.paths)} />
          </ul>
          {picked.some((r) => r.keep) && (
            <>
              <p className="mt-4 mb-1 font-bold">YOUR DATA THAT GOES</p>
              <ul className="list-none p-0">
                <Paths all={picked.flatMap((r) => r.keep ?? [])} />
              </ul>
              <p className="mt-4 mb-1 font-bold">YOUR DATA THAT STAYS</p>
              <ul className="list-none p-0 text-soft">
                <Paths all={picked.flatMap((r) => r.stays ?? [])} />
              </ul>
            </>
          )}
          <div className="mt-auto flex flex-wrap items-center gap-x-6 gap-y-4 pt-4 pb-1">
            <Key onClick={() => go("wipe")}>enter ↵</Key>
            <span>
              remove {picked.length} {noun}, <b>{gb(total)}</b>
              {picked.some((r) => r.keep) && " with your data"}
            </span>
            <Hint k="esc" onClick={() => go("list")}>
              cancel
            </Hint>
          </div>
        </div>
      )}

      {stage && (
        <div ref={main} className="my-auto grid items-start max-md:gap-6 md:grid-cols-[minmax(0,58fr)_minmax(0,42fr)]">
          <Scene draw={draw} refresh={phase} className="h-[280px] w-full md:h-[470px]" />
          <div className="md:pt-[104px] md:pl-4" role="status">
            {phase === "scan" && (
              <>
                <p className="text-[1.25rem] font-bold">SCANNING</p>
                <Stamp className="mt-2 text-[2.75rem] leading-tight">
                  <span ref={part} className="inline-block min-w-[7ch] tabular-nums">
                    0B
                  </span>
                </Stamp>
                <p className="mt-2">found</p>
              </>
            )}
            {phase === "wipe" && (
              <>
                <p className="flex justify-between text-[1.25rem] font-bold">
                  REMOVING <span ref={part}>0%</span>
                </p>
                <div className="hatch mt-2 h-10 overflow-hidden" aria-hidden="true">
                  <div ref={bar} className="hatch hatch-red h-full" />
                </div>
                <p className="mt-3 font-bold" aria-hidden="true">
                  <span ref={more}>0</span> items gone
                </p>
              </>
            )}
            {phase === "done" && (
              <>
                <p className="text-[1.25rem] font-bold">{data.title} COMPLETE</p>
                <p className="mt-2 flex flex-wrap items-center gap-x-4 text-[1.25rem]">
                  <Stamp press className="text-[2.75rem] leading-tight [animation-delay:0s]">
                    {gb(total)}
                  </Stamp>
                  {data.trash ? "in the Trash." : "gone."}
                </p>
                <p className="mt-3 text-soft">
                  {data.trash ? "empty it to get the space." : `${picked.length} ${data.place[picked.length === 1 ? 0 : 1]}, ${gb(free)} free`}
                </p>
                <Key onClick={again} className="mt-7">
                  again ↵
                </Key>
              </>
            )}
          </div>
        </div>
      )}
    </Screen>
  )
}
