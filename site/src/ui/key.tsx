import { mergeProps } from "@base-ui/react/merge-props"
import { useRender } from "@base-ui/react/use-render"
import { cn } from "./cn"

type KeyProps = useRender.ComponentProps<"button"> & { off?: boolean }

export function Key({ className, render, children, off, ...props }: KeyProps) {
  return useRender({
    defaultTagName: "button",
    render,
    props: mergeProps<"button">(
      {
        children: <span>{children}</span>,
        className: cn("key", className),
        "aria-disabled": off || undefined,
        type: render ? undefined : "button",
      },
      props,
    ),
  })
}
