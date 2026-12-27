import { Fragment, useRef, useState } from "react"
import { methods } from "../site.config"
import { Key } from "../ui/key"
import { Tabs, TabsList, TabsPanel, TabsTab } from "../ui/tabs"
import { cn } from "../ui/cn"

export const BLEED = "bleed"

const breakable = (line: string) =>
  line.split(/(?<=\/)/).map((part, i) => (
    <Fragment key={i}>
      {part}
      <wbr />
    </Fragment>
  ))

function Command({ lines }: { lines: string[] }) {
  const [state, setState] = useState<"copy" | "copied" | "press ⌘C">("copy")
  const code = useRef<HTMLElement>(null)
  const timer = useRef(0)
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(lines.join("\n"))
      setState("copied")
      window.dispatchEvent(new Event(BLEED))
    } catch {
      getSelection()?.selectAllChildren(code.current!)
      setState("press ⌘C")
    }
    clearTimeout(timer.current)
    timer.current = window.setTimeout(() => setState("copy"), 2000)
  }
  return (
    <div className="flex min-h-[76px] items-center justify-between gap-5 rounded-[2px] bg-raise py-4 pr-5 pl-6 max-sm:flex-col max-sm:items-stretch max-sm:px-5">
      <code ref={code} className="min-w-0 font-term text-[15px] leading-7 [overflow-wrap:anywhere]">
        {lines.map((line, i) => (
          <span key={line} className="type block" style={{ "--i": i } as React.CSSProperties}>
            {breakable(line)}
          </span>
        ))}
      </code>
      <Key onClick={copy} className="min-w-[108px] max-sm:mb-1">
        <span key={state} className="print inline-block">
          {state}
        </span>
      </Key>
      <span className="sr-only" role="status">
        {state === "copied" ? "install command copied" : ""}
      </span>
    </div>
  )
}

export function Install({ value, onValue, className }: { value: string; onValue: (id: string) => void; className?: string }) {
  return (
    <Tabs value={value} onValueChange={(v) => onValue(String(v))} className={cn("gap-3", className)}>
      <TabsList aria-label="Ways to install" className="gap-x-5">
        {methods.map((m) => (
          <TabsTab key={m.id} value={m.id}>
            {m.id}
          </TabsTab>
        ))}
      </TabsList>
      {methods.map((m) => (
        <TabsPanel key={m.id} value={m.id} className="flex flex-col gap-3">
          <Command lines={m.lines} />
          <p className="text-soft">{m.note}</p>
        </TabsPanel>
      ))}
    </Tabs>
  )
}
