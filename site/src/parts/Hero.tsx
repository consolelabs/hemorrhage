import { useEffect, useRef, useState } from "react"
import { repo } from "../site.config"
import { Stamp } from "../ui/ink"
import { Wordmark } from "../ui/wordmark"
import { HeroDisk } from "./HeroDisk"
import { Install } from "./Install"

function Lost({ hook }: { hook: { current: (gb: number) => void } }) {
  const [on, setOn] = useState(false)
  const number = useRef<HTMLSpanElement>(null)
  useEffect(() => {
    hook.current = (gb) => {
      setOn(gb > 0)
      if (gb > 0 && number.current) number.current.textContent = `${Math.max(1, Math.floor(gb))}GB`
    }
  }, [hook])
  return (
    <>
      <span className={on ? "sr-only" : "print"}>it</span>
      <span hidden={!on} aria-hidden="true">
        <Stamp press className="[animation-delay:0s]">
          <span ref={number}>1GB</span>
        </Stamp>
      </span>
    </>
  )
}

export function Hero({ method, onMethod }: { method: string; onMethod: (id: string) => void }) {
  const lost = useRef((_: number) => {})
  return (
    <header className="relative flex flex-col lg:block lg:min-h-[min(100svh,980px)]">
      <HeroDisk
        onLost={(gb) => lost.current(gb)}
        wide={{ x: 0.095, y: -0.03, zoom: 1.46 }}
        thin={{ x: 0, y: 0, zoom: 1.22 }}
        className="absolute top-0 right-0 -bottom-[170px] left-[46%] cursor-grab border-0 bg-transparent p-0 -outline-offset-8 active:cursor-grabbing max-lg:relative max-lg:bottom-0 max-lg:left-0 max-lg:order-last max-lg:h-[400px] max-lg:w-full max-lg:sm:h-[600px]"
      />
      <div className="page pointer-events-none relative flex flex-col pt-[clamp(88px,13vh,128px)] pb-20 max-lg:pb-6">
        <Wordmark className="spill h-10 w-fit max-w-full text-red sm:h-12" />
        <h1 className="mt-12 text-hero font-bold tracking-[-0.02em] max-sm:mt-10">
          <span className="line">see what your mac</span>
          <span className="line [--i:1]">
            can{" "}
            <Stamp tilt press>
              LOSE
            </Stamp>
            .
          </span>
          <span className="line [--i:2]">
            then lose <Lost hook={lost} />.
          </span>
        </h1>
        <p className="line mt-6 text-pretty [--i:3]">
          a fast disk cleaner for your mac's terminal.
          <br />
          written in{" "}
          <a className="link pointer-events-auto" href="https://blood-lang.org/">
            blood
          </a>
          .
        </p>
        <Install value={method} onValue={onMethod} className="line pointer-events-auto mt-10 w-full max-w-[624px] [--i:4] lg:max-xl:max-w-[46vw]" />
        <p className="line pointer-events-auto mt-6 flex w-fit flex-wrap gap-x-8 gap-y-2 [--i:5]">
          <a className="go" href={repo}>
            star it on github ↗
          </a>
          <span className="text-soft">for apple silicon.</span>
        </p>
      </div>
    </header>
  )
}
