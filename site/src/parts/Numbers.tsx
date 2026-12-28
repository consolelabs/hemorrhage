import type { CSSProperties } from "react"
import { repo } from "../site.config"
import { useStrike } from "../ui/strike"

type Row = { name: string; what: string; ours: number; theirs: number; close?: boolean }

const rows: Row[] = [
  { name: "clean", what: "12,240 files", ours: 1.224, theirs: 10.351 },
  { name: "purge", what: "30 small projects", ours: 2.012, theirs: 24.777 },
  { name: "purge", what: "3 big projects", ours: 2.767, theirs: 10.532 },
  { name: "uninstall", what: "an app, 682 files", ours: 1.352, theirs: 5.432 },
  { name: "installer", what: "6 files", ours: 0.021, theirs: 1.245 },
  { name: "analyze", what: "120,000 files", ours: 0.112, theirs: 0.187 },
  { name: "status", what: "one reading", ours: 0.313, theirs: 0.371, close: true },
]

const round = (n: number, places: number) => (Math.round(n * 10 ** places) / 10 ** places).toFixed(places)
const time = (s: number) => (s >= 60 ? `${Math.floor(s / 60)} min ${Math.floor(s % 60)} s` : `${round(s, s < 0.1 ? 3 : s < 10 ? 2 : 1)} s`)
const ratio = (n: number) => `${n >= 100 ? Math.round(n / 10) * 10 : n >= 10 ? Math.round(n) : round(n, 1)}×`

function Bar({ who, at, of, i }: { who: "hemorrhage" | "mole"; at: number; of: number; i: number }) {
  const ours = who === "hemorrhage"
  return (
    <div className="flex h-5 items-center">
      <span className="sr-only">{who} </span>
      <div className={ours ? "bar hatch hatch-red" : "bar hatch hatch-grey"} style={{ "--i": i, width: `calc((100% - 7.5rem) * ${at / of})` } as CSSProperties} />
      <span className={ours ? "pl-3 font-bold whitespace-nowrap text-hot" : "pl-3 whitespace-nowrap text-soft"}>{time(at)}</span>
    </div>
  )
}

function Verdict({ ours, theirs, close }: { ours: number; theirs: number; close: boolean }) {
  if (close) return <span className="text-soft">too close to call</span>
  if (ours <= theirs) return <span className="font-bold text-hot">{ratio(theirs / ours)} faster</span>
  return <span className="font-bold">mole is {ratio(ours / theirs)} faster</span>
}

export function Numbers() {
  const list = useStrike<HTMLUListElement>("pour")
  return (
    <section id="numbers" className="page band">
      <h2 className="max-w-[20ch] text-head font-bold tracking-[-0.015em]">six commands, timed. one is a tie.</h2>
      <p aria-hidden="true" className="mt-8 flex gap-x-7">
        <span className="flex items-center gap-3">
          <span className="hatch hatch-red size-4" />
          hemorrhage
        </span>
        <span className="flex items-center gap-3 text-soft">
          <span className="hatch hatch-grey size-4" />
          mole
        </span>
      </p>
      <ul ref={list} className="mt-9 flex list-none flex-col gap-y-8 p-0">
        {rows.map((row, i) => {
          const { ours, theirs } = row
          const most = Math.max(ours, theirs)
          return (
            <li key={row.name + row.what} className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-8 gap-y-3 lg:grid-cols-[13rem_minmax(0,1fr)_14rem]">
              <h3 className="font-bold">
                {row.name}
                <span className="block font-normal text-soft">{row.what}</span>
              </h3>
              <div className="flex flex-col gap-y-1 max-lg:order-3 max-lg:col-span-2">
                <Bar who="hemorrhage" at={ours} of={most} i={i * 2} />
                <Bar who="mole" at={theirs} of={most} i={i * 2 + 1} />
              </div>
              <p className="text-right">
                <Verdict ours={ours} theirs={theirs} close={row.close === true} />
              </p>
            </li>
          )
        })}
      </ul>
      <p className="hush mt-12 max-w-[74ch] text-pretty">
        the clock stops when the files are really gone, or the full answer is out. both tools got the same made-up files and the same rules, and nothing was saved from before. on a folder too big for macOS to keep in memory, analyze is a tie too. one M4 Pro, middle of 3 to 11 runs. hemorrhage 0.1.1, mole 1.78.0, 28 december 2026.{" "}
        <a className="go mr-3 whitespace-nowrap" href={`${repo}/blob/main/bench/mole-1.78.0.txt`}>
          every run ↗
        </a>{" "}
        <a className="go whitespace-nowrap" href={`${repo}/blob/main/bench/run.py`}>
          run it yourself ↗
        </a>
      </p>
    </section>
  )
}
