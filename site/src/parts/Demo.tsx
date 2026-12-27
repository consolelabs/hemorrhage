import { useState } from "react"
import { Tabs, TabsList, TabsPanel, TabsTab } from "../ui/tabs"
import { AnalyzeDemo } from "./AnalyzeDemo"
import { FREE, listings } from "./demo-data"
import { ListDemo } from "./ListDemo"
import { StatusDemo } from "./StatusDemo"

const menu = [
  ["clean", "caches and logs"],
  ["uninstall", "apps and their files"],
  ["analyze", "what fills your disk"],
  ["status", "how your mac is doing"],
  ["purge", "project leftovers"],
  ["installer", "old installer files"],
] as const

export function Demo() {
  const [tab, setTab] = useState<string>("clean")
  const [gone, setGone] = useState<Record<string, number>>({})
  const free = FREE + Object.values(gone).reduce((a, b) => a + b, 0)
  return (
    <section id="try" className="page band relative">
      <h2 className="text-head font-bold tracking-[-0.015em]">go on, lose something.</h2>
      <Tabs value={tab} onValueChange={(v) => setTab(String(v))} orientation="vertical" className="mt-8 grid grid-cols-[minmax(0,1fr)] items-start gap-x-14 gap-y-6 lg:grid-cols-[264px_minmax(0,1fr)]">
        <div>
          <TabsList aria-label="Commands" className="w-full max-lg:gap-x-6 lg:flex-col lg:items-stretch">
            <span aria-hidden="true" className="absolute top-0 left-0 z-10 h-6 w-[2ch] text-hot transition-transform duration-300 ease-kick max-lg:hidden" style={{ transform: `translateY(${menu.findIndex(([id]) => id === tab) * 64}px)` }}>
              ➤
            </span>
            {menu.map(([id, line], i) => (
              <TabsTab key={id} value={id} className="group justify-start max-lg:after:absolute max-lg:after:inset-x-0 max-lg:after:bottom-0 max-lg:after:h-[3px] max-lg:after:[filter:url(#ink-xs)] max-lg:data-active:after:bg-red lg:h-[60px] lg:items-start">
                <span className="w-[2ch] max-lg:hidden" />
                <span className="text-left leading-6">
                  <span className="lg:font-bold">
                    <span className="max-lg:hidden">{i + 1}. </span>
                    {id}
                  </span>
                  <span className="block pl-[3ch] font-normal text-soft max-lg:hidden">{line}</span>
                </span>
              </TabsTab>
            ))}
          </TabsList>
          <p className="hush mt-6 max-lg:mt-4 lg:pl-[2ch]">real screens, made-up files.</p>
        </div>
        <div className="min-w-0">
          {menu.map(([id]) => (
            <TabsPanel key={id} value={id}>
              {id === "analyze" ? (
                <AnalyzeDemo />
              ) : id === "status" ? (
                <StatusDemo />
              ) : (
                <ListDemo name={id} data={listings[id]} free={free} onGone={(n) => setGone((g) => ({ ...g, [id]: n }))} />
              )}
            </TabsPanel>
          ))}
        </div>
      </Tabs>
    </section>
  )
}
