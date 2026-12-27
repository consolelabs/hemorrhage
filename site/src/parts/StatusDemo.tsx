import { Slider } from "@base-ui/react/slider"
import { useCallback, useRef, useState } from "react"
import { drawDots } from "../dots/dots"
import { type Draw, Scene, grid } from "../dots/Scene"
import { cn } from "../ui/cn"
import { Stamp } from "../ui/ink"
import { Meter, Screen } from "./term"

const score = (cpu: number) => Math.floor(100 - (cpu > 85 ? (30 * (cpu - 50)) / 50 : cpu > 50 ? (15 * (cpu - 50)) / 35 : 0))

const still: [string, number, string][] = [
  ["memory", 0.389, "18.7G of 48.0G"],
  ["disk", 0.62, "352G free"],
  ["battery", 1, "100%, 31°C"],
]

export function StatusDemo() {
  const [cpu, setCpu] = useState(28)
  const live = useRef({ cpu, beats: 1 })
  live.current.cpu = cpu

  const draw = useCallback<Draw>((c, { w, h, dpr, dt }) => {
    const s = live.current
    s.beats += dt * (0.9 + (s.cpu / 100) * 1.6)
    const span = w < 560 ? 3 : 6
    drawDots(c, {
      ...grid(w, h, w < 560 ? 3 : 4, dpr),
      scene: "pulse",
      soft: true,
      time: 0,
      a: [s.beats + 0.315, span, 0.7, -0.3],
      b: [0.24, 0.026, 9, 0],
    })
  }, [])

  const hot = cpu > 85
  return (
    <Screen command="status" hint="drag the cpu. its heart keeps up." keys={null}>
      <div className="grid gap-x-14 gap-y-8 md:grid-cols-[auto_minmax(0,1fr)]">
        <div className="flex items-end gap-5 md:w-[230px] md:flex-col md:items-start md:gap-1">
          <Stamp className="text-[5rem] leading-[1.05]">{score(cpu)}</Stamp>
          <p role="status" className={hot ? "text-hot" : "text-soft"}>
            {hot ? "CPU load is high" : "all clear"}
          </p>
        </div>
        <div className="grid gap-x-10 gap-y-7 sm:grid-cols-2">
          <div>
            <p className="mb-1 flex justify-between">
              <b>cpu</b> <span className={cn("tabular-nums", hot ? "text-hot" : "text-soft")}>{cpu.toFixed(0)}%</span>
            </p>
            <Slider.Root value={cpu} onValueChange={(v) => setCpu(Number(v))} min={2} max={100}>
              <Slider.Control className="flex h-7 w-full cursor-ew-resize touch-none items-center select-none">
                <Slider.Track className="hatch h-7 w-full">
                  <Slider.Indicator className="hatch hatch-red" />
                  <Slider.Thumb aria-label="cpu load" className="h-10 w-1.5 bg-ink outline-none has-focus-visible:outline-2 has-focus-visible:outline-offset-3 has-focus-visible:outline-ink" />
                </Slider.Track>
              </Slider.Control>
            </Slider.Root>
          </div>
          {still.map(([name, part, label]) => (
            <div key={name}>
              <p className="mb-1 flex justify-between">
                <b>{name}</b> <span className="text-soft">{label}</span>
              </p>
              <Meter part={part} className="h-7" />
            </div>
          ))}
        </div>
      </div>
      <Scene draw={draw} className="mt-auto h-[340px] w-full max-sm:h-[220px]" />
    </Screen>
  )
}
