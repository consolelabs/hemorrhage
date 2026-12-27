import { Tabs as TabsPrimitive } from "@base-ui/react/tabs"
import { cn } from "./cn"

export function Tabs({ className, ...props }: TabsPrimitive.Root.Props) {
  return <TabsPrimitive.Root className={cn("flex flex-col", className)} data-slot="tabs" {...props} />
}

export function TabsList({ className, children, ...props }: TabsPrimitive.List.Props) {
  return (
    <TabsPrimitive.List className={cn("relative z-0 flex w-fit flex-wrap items-center gap-x-6 gap-y-1", className)} data-slot="tabs-list" {...props}>
      {children}
      <TabsPrimitive.Indicator className="slide data-[orientation=vertical]:hidden" data-slot="tab-indicator" />
    </TabsPrimitive.List>
  )
}

export function TabsTab({ className, ...props }: TabsPrimitive.Tab.Props) {
  return (
    <TabsPrimitive.Tab
      className={cn(
        "tab relative flex h-9 shrink-0 cursor-pointer items-center justify-center border-0 bg-transparent p-0 whitespace-nowrap text-faint transition-colors duration-100 data-active:text-ink pointer-coarse:h-11",
        className,
      )}
      data-slot="tabs-tab"
      {...props}
    />
  )
}

export function TabsPanel({ className, ...props }: TabsPrimitive.Panel.Props) {
  return <TabsPrimitive.Panel className={cn("flex-1 data-ending-style:hidden", className)} data-slot="tabs-content" {...props} />
}
