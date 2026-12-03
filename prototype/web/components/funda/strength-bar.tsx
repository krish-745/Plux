import { cn } from "@/lib/utils"
import type { StrengthBar as Bar } from "@/lib/api"
import { COPY } from "@/lib/copy"

// S3: a bar that fades with the clock. The words come from the API; the bar is never colour alone.
export function StrengthBar({ bar, className }: { bar: Bar; className?: string }) {
  const pct = Math.round(bar.value * 100)
  const was = Math.round(bar.at_last_check * 100)
  return (
    <div className={cn("flex flex-col gap-1", className)}>
      <div className="flex items-center justify-between gap-2 text-xs">
        <span className="text-muted-foreground">{COPY.strength.label}</span>
        <span className="num font-medium">{bar.words}</span>
      </div>
      <div
        role="meter"
        aria-label={`${COPY.strength.label}: ${bar.words}`}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={pct}
        className="relative h-1 overflow-hidden rounded-[2px] bg-muted"
      >
        {bar.faded && (
          <div
            className="absolute inset-y-0 left-0 rounded-[2px] bg-proof-practising/30"
            style={{ width: `${was}%` }}
            aria-hidden
          />
        )}
        <div
          className="absolute inset-y-0 left-0 rounded-[2px] bg-proof-proven transition-[width] duration-300 ease-out motion-reduce:transition-none"
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  )
}
