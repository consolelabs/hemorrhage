import { type CSSProperties, useState } from "react"
import { repo } from "../site.config"
import { useStrike } from "../ui/strike"
import { Tabs, TabsList, TabsTab } from "../ui/tabs"

type Part = "without" | "with"
type Pair = [ours: number, theirs: number]

const rows: { name: string; without: Pair; with: Pair; close?: boolean }[] = [
  { name: "clean", without: [3.11, 235.2], with: [3.11, 240.1] },
  { name: "uninstall", without: [0.751, 4.377], with: [0.771, 2.862] },
  { name: "analyze", without: [3.746, 4.812], with: [0.035, 1.777] },
  { name: "status", without: [0.354, 0.353], with: [0.354, 0.353], close: true },
  { name: "purge", without: [1.52, 14.02], with: [1.52, 13.71] },
  { name: "installer", without: [0.0088, 1.6147], with: [0.0088, 1.6147] },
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
  const [part, setPart] = useState<Part>("with")
  const list = useStrike<HTMLUListElement>("pour")
  return (
    <section id="numbers" className="page band">
      <h2 className="max-w-[20ch] text-head font-bold tracking-[-0.015em]">six commands, timed. one is a tie.</h2>
      <div className="mt-8 flex flex-wrap items-center justify-between gap-x-10 gap-y-3">
        <Tabs value={part} onValueChange={(v) => setPart(v as Part)}>
          <TabsList aria-label="Saved results">
            <TabsTab value="with">with cache</TabsTab>
            <TabsTab value="without">without cache</TabsTab>
          </TabsList>
        </Tabs>
        <p aria-hidden="true" className="flex gap-x-7">
          <span className="flex items-center gap-3">
            <span className="hatch hatch-red size-4" />
            hemorrhage
          </span>
          <span className="flex items-center gap-3 text-soft">
            <span className="hatch hatch-grey size-4" />
            mole
          </span>
        </p>
      </div>
      <ul ref={list} className="mt-9 flex list-none flex-col gap-y-8 p-0">
        {rows.map((row, i) => {
          const [ours, theirs] = row[part]
          const most = Math.max(ours, theirs)
          return (
            <li key={row.name} className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-8 gap-y-3 lg:grid-cols-[8.5rem_minmax(0,1fr)_14rem]">
              <h3 className="font-bold">{row.name}</h3>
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
        without cache, the saved results of both tools were emptied before every run. with cache, analyze in both tools reuses folder sizes it saved, for up to 7 days. previews and lists only, on one M4 Pro, middle of 2 to 40 runs. hemorrhage 0.1.1, mole 1.78.0, 28 december 2026.{" "}
        <a className="go whitespace-nowrap" href={`${repo}/blob/main/bench/mole-1.78.0.txt`}>
          every run ↗
        </a>
      </p>
    </section>
  )
}
