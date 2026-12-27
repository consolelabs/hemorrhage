import { useEffect, useRef, useState } from "react"
import { BLOCKS, Disk, type Look } from "../dots/disk"
import { clamp } from "../dots/motion"
import { type Draw, Scene } from "../dots/Scene"
import { BLEED } from "./Install"

const TOTAL = 41.51
const FULL = Math.round(BLOCKS * 0.66)
const TAU = Math.PI * 2
const near = (a: number) => ((((a / TAU + 0.5) % 1) + 1) % 1) - 0.5

type Frame = Pick<Look, "x" | "y" | "zoom">

export function HeroDisk({ className, onLost, wide, thin }: { className?: string; onLost?: (gb: number) => void; wide: Frame; thin: Frame }) {
  const [plain, setPlain] = useState(false)
  const [calmly, setCalmly] = useState(0)
  const box = useRef<HTMLButtonElement>(null)
  const tell = useRef(onLost)
  tell.current = onLost
  const m = useRef<{
    disk: Disk
    fill: number
    pour: number
    idle: number
    lost: number
    refill: boolean
    over: boolean
    x: number
    y: number
    lx: number
    ly: number
    grip: number | null
    slid: number
    stamp: number
  }>(undefined)
  if (!m.current) m.current = { disk: new Disk(), fill: 0, pour: -1, idle: 0, lost: 0, refill: false, over: false, x: 0, y: 0, lx: 0, ly: 0, grip: null, slid: 0, stamp: 0 }

  useEffect(() => {
    const s = m.current!
    const lean = (e: PointerEvent) => {
      s.disk.yaw.to = (e.clientX / innerWidth - 0.5) * 0.3
      s.disk.tip.to = (e.clientY / innerHeight - 0.5) * 0.2
    }
    const bleed = () => {
      s.pour = 0
      setCalmly((n) => n + 1)
    }
    addEventListener("pointermove", lean, { passive: true })
    addEventListener(BLEED, bleed)
    return () => {
      removeEventListener("pointermove", lean)
      removeEventListener(BLEED, bleed)
    }
  }, [])

  const place = (e: React.PointerEvent) => {
    const s = m.current!
    const r = box.current!.getBoundingClientRect()
    s.x = e.clientX - r.left
    s.y = e.clientY - r.top
    return s.disk.pick(s.x, s.y)
  }

  const down = (e: React.PointerEvent) => {
    const s = m.current!
    const spot = place(e)
    s.slid = 0
    if (spot.r > 0.64) return
    s.grip = spot.a
    s.stamp = e.timeStamp
    s.disk.held = true
    s.disk.pace = 0
    e.currentTarget.setPointerCapture(e.pointerId)
  }

  const move = (e: React.PointerEvent) => {
    const s = m.current!
    const spot = place(e)
    const on = spot.r < 0.64
    if (on && !s.over) {
      s.lx = s.x
      s.ly = s.y
    }
    s.over = on || s.grip !== null
    if (s.grip === null) return
    const by = near(spot.a - s.grip)
    s.grip = spot.a
    s.slid += Math.abs(by)
    s.disk.spin += by
    const took = Math.max(8, e.timeStamp - s.stamp) / 1000
    s.disk.pace += (clamp(by / took, -5, 5) - s.disk.pace) * 0.5
    s.stamp = e.timeStamp
    s.idle = 0
  }

  const drop = (e: React.PointerEvent) => {
    const s = m.current!
    if (s.grip !== null && e.timeStamp - s.stamp > 70) s.disk.pace = 0
    s.grip = null
    s.disk.held = false
    s.idle = 0
  }

  const draw: Draw = (c, stage) => {
    const s = m.current!
    const { disk } = s
    const { dt, w, still } = stage
    const lose = (i: number, vx = 0, vy = 0) => {
      if (!disk.knock(i, vx, vy, still)) return
      s.lost++
      s.refill = false
      tell.current?.((TOTAL * Math.min(s.lost, FULL)) / FULL)
    }

    if (still) {
      if (s.pour >= 0 && s.lost === 0) for (let n = disk.full; n > 0; n--) lose(disk.any())
      else {
        disk.level(FULL / BLOCKS, true)
        s.lost = 0
        tell.current?.(0)
      }
      s.pour = -1
    } else if (s.fill < FULL) {
      s.fill += dt * 62
      disk.grow(Math.min(FULL, Math.floor(s.fill)))
    } else if (s.pour >= 0) {
      s.pour += dt
      s.idle = 0
      const left = Math.max(0, Math.round((1 - s.pour / 0.85) * FULL))
      for (let n = disk.full; n > left; n--) lose(disk.any())
      if (s.pour > 0.85) s.pour = -1
    } else {
      if (s.over && s.grip === null) {
        const steps = Math.min(8, Math.ceil(Math.hypot(s.x - s.lx, s.y - s.ly) / 14))
        for (let i = 1; i <= steps; i++) lose(disk.pick(s.lx + ((s.x - s.lx) * i) / steps, s.ly + ((s.y - s.ly) * i) / steps).block, (s.x - s.lx) * 14, (s.y - s.ly) * 9)
        disk.chase(disk.pick(s.x, s.y).r)
        lose(disk.under().block)
        s.idle = 0
      } else if (s.grip === null) s.idle += dt
      const fast = Math.abs(disk.pace) - 0.75
      if (fast > 0 && s.grip === null) {
        s.idle = 0
        if (Math.random() < fast * dt * 46) lose(disk.any())
      }
      if (s.lost && s.idle > 2.2) {
        if (!s.refill) tell.current?.(0)
        s.refill = true
        disk.grow(Math.min(FULL, disk.full + 2))
        if (disk.full >= FULL) s.lost = 0
        else s.lost = FULL - disk.full
      }
    }
    s.lx = s.x
    s.ly = s.y

    const busy = s.fill < FULL || s.pour >= 0 || s.refill
    disk.rest = busy && s.lost > 0 ? 0.5 : 0.12
    const small = w < 560
    const ok = disk.draw(c, stage, {
      dot: small ? 3 : 4,
      ...(small ? thin : wide),
      roll: 0.1,
      yaw: 0.04,
      tip: 0.06,
      flow: s.lost > 4 && !s.refill ? 1 : 0,
    })
    if (!ok) setPlain(true)
  }

  return (
    <button
      ref={box}
      type="button"
      aria-label="Empty the disk"
      onPointerDown={down}
      onPointerMove={move}
      onPointerUp={drop}
      onPointerCancel={drop}
      onPointerLeave={() => (m.current!.over = false)}
      onClick={(e) => (m.current!.slid < 0.02 || e.detail === 0) && dispatchEvent(new Event(BLEED))}
      className={className}
      style={{ WebkitTapHighlightColor: "transparent", touchAction: "pan-y" }}
    >
      {plain ? <img src="./disk.png" alt="" className="absolute inset-0 size-full object-cover" /> : <Scene draw={draw} refresh={calmly} className="absolute inset-0 size-full" />}
    </button>
  )
}
