import type { ReactNode } from "react"
import { cn } from "../ui/cn"
import { Stamp } from "../ui/ink"
import { Tally } from "../ui/tally"
import { gb } from "./demo-data"

export function Screen({ command, hint, children, keys, onKeyDown }: { command: string; hint?: string; children: ReactNode; keys: ReactNode; onKeyDown?: (e: React.KeyboardEvent<HTMLDivElement>) => void }) {
  return (
    <div
      onKeyDown={onKeyDown}
      className="relative flex min-h-[680px] flex-col rounded-[2px] bg-[#111] px-4 py-5 font-term text-term sm:px-8 sm:py-6"
    >
      <p className="mb-4 flex flex-wrap justify-between gap-x-8">
        <span className="text-soft">
          <span className="font-bold text-hot">❯</span> hemorrhage {command}
        </span>
        {hint && (
          <span className="font-sans">
            <span className="text-hot">▸</span> {hint}
          </span>
        )}
      </p>
      {children}
      {keys && <div className="mt-auto flex flex-wrap items-center gap-x-6 gap-y-3 pt-4 pb-1">{keys}</div>}
    </div>
  )
}

export function Hint({ k, children, onClick }: { k: string; children: ReactNode; onClick: () => void }) {
  return (
    <button type="button" onClick={onClick} className="cursor-pointer border-0 bg-transparent p-0 text-soft transition-colors duration-150 hover:text-ink pointer-coarse:min-h-11">
      <span className="text-ink">{k}</span> {children}
    </button>
  )
}

export function Total({ value, children }: { value: number; children?: ReactNode }) {
  return (
    <p className="flex items-center gap-3 text-soft">
      <Stamp small className="text-[1.25rem]">
        <Tally value={value} show={gb} />
      </Stamp>
      {children}
    </p>
  )
}

export function Meter({ part, red, className, i = 0 }: { part: number; red?: boolean; className?: string; i?: number }) {
  return (
    <span className={cn("hatch relative block h-3.5 overflow-hidden", className)} aria-hidden="true">
      <span
        className={cn("grow absolute inset-0 transition-[clip-path] duration-250 ease-press", red ? "hatch hatch-red" : "hatch hatch-bone")}
        style={{ clipPath: `inset(0 ${(1 - part) * 100}% 0 0)`, "--i": i } as React.CSSProperties}
      />
    </span>
  )
}
