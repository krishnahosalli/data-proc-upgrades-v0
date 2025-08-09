import { cn } from "@/lib/utils"

interface AccordionProps {
  children: any
  className?: string
}

export function Accordion({ className, children, ...props }: AccordionProps) {
  return (
    <div className={cn("space-y-2", className)} {...props}>
      {children}
    </div>
  )
}

interface AccordionItemProps {
  value: string
  children: any
  className?: string
}

export function AccordionItem({ className, children, ...props }: AccordionItemProps) {
  return (
    <div className={cn("border rounded-md", className)} {...props}>
      {children}
    </div>
  )
}

interface AccordionTriggerProps {
  children: any
  className?: string
  onClick?: () => void
}

export function AccordionTrigger({ className, children, onClick, ...props }: AccordionTriggerProps) {
  return (
    <button
      className={cn(
        "flex flex-1 items-center justify-between py-4 px-4 font-medium transition-all hover:underline",
        className
      )}
      onClick={onClick}
      {...props}
    >
      {children}
      <span className="ml-2">▼</span>
    </button>
  )
}

interface AccordionContentProps {
  children: any
  className?: string
}

export function AccordionContent({ className, children, ...props }: AccordionContentProps) {
  return (
    <div
      className={cn("overflow-hidden px-4 pb-4 pt-0", className)}
      {...props}
    >
      {children}
    </div>
  )
}
