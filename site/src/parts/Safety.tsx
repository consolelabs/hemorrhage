import { Tabs, TabsList, TabsPanel, TabsTab } from "../ui/tabs"
import { Bin } from "./Bin"
import { Towers } from "./Towers"

const facts: [string, string][] = [
  ["-n", "goes through everything and deletes nothing."],
  ["checked twice", "if an item changed since you saw it, it stays."],
  ["recent work", "purge leaves the last 7 days unticked."],
  ["links", "removed, never followed."],
  ["whitelist", "list the paths it must never touch."],
]

export function Safety() {
  return (
    <section id="safety" className="page band">
      <h2 className="max-w-[18ch] text-head font-bold tracking-[-0.015em]">nothing goes until you press enter.</h2>
      <div className="mt-8 grid grid-cols-[minmax(0,1fr)] items-center gap-x-16 gap-y-14 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)]">
        <Tabs defaultValue="trash">
          <TabsList aria-label="Where things go">
            <TabsTab value="trash">to the trash</TabsTab>
            <TabsTab value="good">for good</TabsTab>
          </TabsList>
          <TabsPanel value="trash">
            <p className="hush mt-4">uninstall and analyze move things to the trash.</p>
            <Bin />
          </TabsPanel>
          <TabsPanel value="good">
            <p className="hush mt-4">clean, purge and installer delete for good.</p>
            <Towers />
          </TabsPanel>
        </Tabs>
        <dl className="flex flex-col gap-y-9">
          {facts.map(([term, line]) => (
            <div key={term}>
              <dt className="font-bold">{term}</dt>
              <dd className="hush">{line}</dd>
            </div>
          ))}
        </dl>
      </div>
    </section>
  )
}
