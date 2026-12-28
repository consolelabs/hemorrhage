import { useEffect, useRef, useState } from "react"
import { Demo } from "./parts/Demo"
import { End } from "./parts/End"
import { Hero } from "./parts/Hero"
import { Numbers } from "./parts/Numbers"
import { Race } from "./parts/Race"
import { Safety } from "./parts/Safety"
import { Source } from "./parts/Source"
import { methods, repo } from "./site.config"
import { InkDefs } from "./ui/ink"
import { cn } from "./ui/cn"

export function App() {
  const [method, setMethod] = useState(methods[0].id)
  const [show, setShow] = useState(false)
  const top = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const end = document.getElementById("install")!
    const state = { top: true, end: false }
    const watch = new IntersectionObserver((all) => {
      for (const e of all) state[e.target === end ? "end" : "top"] = e.isIntersecting
      setShow(!state.top && !state.end)
    })
    watch.observe(top.current!)
    watch.observe(end)
    return () => watch.disconnect()
  }, [])

  return (
    <>
      <InkDefs />
      <nav aria-label="Page" className="page absolute inset-x-0 top-0 z-20 flex gap-7 py-7">
        <a className="text-soft no-underline transition-colors duration-150 hover:text-ink" href="#try">
          try it
        </a>
        <a className="text-soft no-underline transition-colors duration-150 hover:text-ink" href={repo}>
          github ↗
        </a>
      </nav>
      <a
        href="#install"
        tabIndex={show ? 0 : -1}
        aria-hidden={!show}
        className={cn("key fixed top-4 right-4 z-30 transition-[opacity,translate] duration-200 ease-press sm:right-8", !show && "pointer-events-none -translate-y-3 opacity-0")}
      >
        <span>install</span>
      </a>
      <main>
        <div ref={top}>
          <Hero method={method} onMethod={setMethod} />
        </div>
        <Demo />
        <Race />
        <Numbers />
        <Safety />
        <Source />
      </main>
      <End method={method} onMethod={setMethod} />
    </>
  )
}
