import { useEffect, useId, useRef, useState } from "react"
import { cn } from "../ui/cn"
import { Key } from "../ui/key"
import { type Folder, disk, gb } from "./demo-data"
import { Hint, Meter, Screen, Total } from "./term"

const join = (trail: number[]) => {
  const all: Folder[] = [disk]
  for (const i of trail) all.push(all[all.length - 1].inside![i])
  return all
}

export function AnalyzeDemo() {
  const [trail, setTrail] = useState<number[]>([])
  const [at, setAt] = useState(0)
  const [trash, setTrash] = useState<string[]>([])
  const box = useRef<HTMLUListElement>(null)
  const used = useRef(false)
  const id = useId()

  const all = join(trail)
  const here = all.map((f) => f.name).join("")
  const lost = (path: string) => trash.filter((t) => t.split("|")[0].startsWith(path)).reduce((n, t) => n + Number(t.split("|")[1]), 0)
  const rows = all[all.length - 1]
    .inside!.map((f, i) => ({ ...f, i, path: here + f.name, now: f.gb - lost(here + f.name) }))
    .filter((f) => f.now > 0.0005)
  const total = all[all.length - 1].gb - lost(here)
  const spot = Math.min(at, Math.max(0, rows.length - 1))
  const row = rows[spot]
  const loose = row && !row.name.endsWith("/")

  useEffect(() => {
    if (used.current) box.current?.focus({ preventScroll: true })
  }, [here])

  const open = (i: number) => {
    used.current = true
    if (!rows[i]?.inside) return setAt(i)
    setTrail([...trail, rows[i].i])
    setAt(0)
  }
  const back = () => {
    if (!trail.length) return
    used.current = true
    const from = trail[trail.length - 1]
    setTrail(trail.slice(0, -1))
    setAt(from)
  }
  const toss = () => row && loose && setTrash([...trash, `${row.path}|${row.gb}`])

  const onKeyDown = (e: React.KeyboardEvent) => {
    if (e.metaKey || e.ctrlKey || e.altKey) return
    const n = rows.length || 1
    const button = (e.target as HTMLElement).tagName === "BUTTON"
    const act: Record<string, () => void> = {
      ArrowDown: () => setAt((spot + 1) % n),
      j: () => setAt((spot + 1) % n),
      ArrowUp: () => setAt((spot + n - 1) % n),
      k: () => setAt((spot + n - 1) % n),
      ArrowLeft: back,
      ArrowRight: () => open(spot),
      Backspace: () => toss(),
      Delete: () => toss(),
      ...(button ? {} : { Enter: () => open(spot) }),
    }
    if (!act[e.key]) return
    e.preventDefault()
    act[e.key]()
  }

  const last = trash[trash.length - 1]?.split("|")

  return (
    <Screen
      command="analyze"
      hint="open movies and find the big one."
      onKeyDown={onKeyDown}
      keys={
        <>
          <Key off={!row?.inside} onClick={() => open(spot)}>
            open ↵
          </Key>
          {trail.length > 0 && (
            <Hint k="←" onClick={back}>
              back
            </Hint>
          )}
          {loose && (
            <Hint k="delete" onClick={toss}>
              move to trash
            </Hint>
          )}
        </>
      }
    >
      <p className="font-bold">
        ANALYZE <span className="ml-2 font-normal">{here}</span>
      </p>
      <Total value={total} />
      <ul key={here} ref={box} role="listbox" aria-label={`what fills ${here}`} aria-activedescendant={`${id}-${spot}`} tabIndex={0} className="group mt-4 list-none p-0 outline-none">
        {rows.map((r, i) => {
          const part = r.now / total
          return (
            <li
              key={r.path}
              id={`${id}-${i}`}
              role="option"
              aria-selected={i === spot}
              onClick={() => open(i)}
              style={{ "--i": i } as React.CSSProperties}
              className={cn(
                "print -mx-2 grid cursor-pointer grid-cols-[2ch_6ch_minmax(0,1fr)_9ch] items-center gap-x-3 px-2 transition-colors duration-100 select-none can-hover:bg-white/5 sm:grid-cols-[2ch_minmax(120px,26%)_7ch_minmax(0,1fr)_10ch_8ch] pointer-coarse:py-1",
                i === spot && "group-focus-visible:bg-white/8",
              )}
            >
              <span className="text-hot">{i === spot ? "➤" : ""}</span>
              <Meter i={i} part={part} red={part > 0.5} className="max-sm:hidden" />
              <span className={cn("text-right", part > 0.5 ? "text-hot" : "text-soft")}>{(part * 100).toFixed(1)}%</span>
              <span className={cn("truncate", i === spot && "font-bold")}>{r.name}</span>
              <span className={cn("text-right", i === spot && "font-bold")}>{gb(r.now)}</span>
              <span className="text-right text-soft max-sm:hidden">{r.age}</span>
            </li>
          )
        })}
        {!rows.length && <li className="text-soft">nothing left in here.</li>}
      </ul>
      <p className="mt-4 text-soft" role="status">
        {last ? (
          <>
            {last[0].split("/").pop()} is in the Trash, {gb(Number(last[1]))}.{" "}
            <button type="button" onClick={() => setTrash(trash.slice(0, -1))} className="go cursor-pointer border-0 bg-transparent p-0">
              put it back
            </button>
          </>
        ) : row ? (
          `path ${row.path}`
        ) : (
          ""
        )}
      </p>
    </Screen>
  )
}
