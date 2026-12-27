import type { ReactNode } from "react"
import { cn } from "./cn"

const Rough = ({ id, scale, size, seed, wear }: { id: string; scale: number; size: string; seed: number; wear: number }) => (
  <filter id={id} x="-6%" y="-25%" width="112%" height="150%" colorInterpolationFilters="sRGB">
    <feTurbulence type="fractalNoise" baseFrequency={size} numOctaves={2} seed={seed} result="n" />
    <feDisplacementMap in="SourceGraphic" in2="n" scale={scale} xChannelSelector="R" yChannelSelector="G" result="d" />
    <feTurbulence type="fractalNoise" baseFrequency="0.5" numOctaves={1} seed={seed + 4} result="s" />
    <feColorMatrix in="s" type="matrix" values={`0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  -26 0 0 0 ${wear}`} result="m" />
    <feComposite in="d" in2="m" operator="in" />
  </filter>
)

export function InkDefs() {
  return (
    <svg width="0" height="0" className="absolute" aria-hidden="true">
      <Rough id="ink" scale={8} size="0.045 0.06" seed={5} wear={19.6} />
      <Rough id="ink-s" scale={3.4} size="0.08 0.11" seed={9} wear={21} />
      <Rough id="ink-xs" scale={2.6} size="0.09 0.12" seed={3} wear={23} />
    </svg>
  )
}

export function Stamp({ children, small, tilt, press, className }: { children: ReactNode; small?: boolean; tilt?: boolean; press?: boolean; className?: string }) {
  return (
    <span className={cn("stamp", small && "stamp-s", className)} data-tilt={tilt || undefined} data-press={press || undefined}>
      {children}
    </span>
  )
}
