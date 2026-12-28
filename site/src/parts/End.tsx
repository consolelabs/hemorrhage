import { repo } from "../site.config"
import { Wordmark, mark } from "../ui/wordmark"
import { Drips } from "./Drips"
import { HeroDisk } from "./HeroDisk"
import { Install } from "./Install"
import { Tell } from "./Tell"

export function End({ method, onMethod }: { method: string; onMethod: (id: string) => void }) {
  return (
    <footer id="install" className="relative overflow-clip">
      <div className="page relative pt-[clamp(72px,9vw,136px)] pb-12">
        <Wordmark className="grain w-full text-red" />
        <div className="relative">
          <Drips from={mark.feet} unit={mark.width} odds={0.3} long={74} above={200} pours className="pointer-events-none absolute inset-x-0 top-0 block h-[720px]" />
          <HeroDisk
            wide={{ x: 0, y: 0, zoom: 1.12 }}
            thin={{ x: 0, y: 0, zoom: 1.2 }}
            className="absolute top-[72px] -right-[120px] h-[720px] w-[640px] cursor-grab border-0 bg-transparent p-0 active:cursor-grabbing max-lg:hidden"
          />
          <div className="relative pt-[clamp(88px,11vw,152px)] lg:max-w-[624px]">
            <h2 className="text-head font-bold tracking-[-0.015em]">lose it.</h2>
            <Install value={method} onValue={onMethod} className="mt-8 w-full" />
            <p className="mt-6 flex flex-wrap gap-x-8 gap-y-2">
              <a className="go" href={repo}>
                star it on github ↗
              </a>
              <span className="text-soft">for macOS on apple silicon.</span>
            </p>
            <Tell />
            <p className="mt-[clamp(72px,9vw,128px)] max-w-[56ch] text-soft">
              <a className="link" href="https://blood-lang.org/">
                blood
              </a>{" "}
              is still pre-alpha, so look with -n first.
            </p>
          </div>
        </div>
      </div>
    </footer>
  )
}
