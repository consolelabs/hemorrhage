import type { ReactNode } from "react"
import { repo } from "../site.config"
import { useStrike } from "../ui/strike"
import { Drips } from "./Drips"

const K = ({ children }: { children: ReactNode }) => <span className="text-hot">{children}</span>
const D = ({ children }: { children: ReactNode }) => <span className="text-faint">{children}</span>
const word = Array.from({ length: 26 }, (_, i) => i)

export function Source() {
  const stamp = useStrike<HTMLSpanElement>("press")
  return (
    <section id="source" className="page band">
      <div className="grid grid-cols-[minmax(0,1fr)] gap-x-16 gap-y-12 lg:grid-cols-[320px_minmax(0,1fr)]">
        <div>
          <h2 className="text-head font-bold tracking-[-0.015em]">
            written in{" "}
            <span className="relative inline-block text-red">
              blood.
              <Drips from={word} unit={26} odds={0.62} long={76} above={52} dot={3} className="pointer-events-none absolute top-[80%] left-0 block h-[240px] w-[84%]" />
            </span>
          </h2>
          <p className="hush mt-24 lg:mt-28">one 3 MB file. it links only to what ships with macOS.</p>
          <p className="mt-4">
            <a className="go" href={repo}>
              read every line ↗
            </a>
          </p>
        </div>
        <figure>
          <figcaption className="hush max-w-[62ch]">the last look before a folder goes. if it isn't the same folder you saw in the list, it stays.</figcaption>
          <pre className="mt-6 overflow-x-auto font-term text-term">
            <code>
              <K>pub fn</K> <b>open_checked</b>
              <D>(</D>home<D>:</D> str<D>,</D> it<D>:</D> hemorrhage.scan.Item<D>)</D> <D>-&gt;</D> i32 <K>needs</K> <D>{"{"}</D> hemorrhage.mac.Sys <D>{"} {"}</D>
              {"\n    "}
              <K>if</K> !hemorrhage.rules.allows<D>(</D>home<D>,</D> it.kind<D>,</D> it.path<D>)</D> <D>{"{"}</D> <K>return</K> -1 <D>{"}"}</D>
              {"\n    "}
              <K>let</K> fd <D>=</D> hemorrhage.mac.open_dir<D>(</D>it.path<D>)</D>
              {"\n    "}
              <K>if</K> fd <D>&lt;</D> 0 <D>{"{"}</D> <K>return</K> -1 <D>{"}"}</D>
              {"\n    "}
              <K>if</K> hemorrhage.mac.ident_of<D>(</D>fd<D>)</D> <K>is</K> .Some<D>(</D>id<D>)</D> <D>{"{"}</D>
              {"\n        "}
              <K>if</K> <span ref={stamp} className="stamp stamp-s">id.dev == it.id.dev && id.ino == it.id.ino</span> <D>{"{"}</D> <K>return</K> fd <D>{"}"}</D>
              {"\n    "}
              <D>{"}"}</D>
              {"\n    "}
              <K>let</K> _ <D>=</D> hemorrhage.mac.Sys.close<D>(</D>fd<D>)</D>
              {"\n    "}-1{"\n"}
              <D>{"}"}</D>
            </code>
          </pre>
        </figure>
      </div>
    </section>
  )
}
