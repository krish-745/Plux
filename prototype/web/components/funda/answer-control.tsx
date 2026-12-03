"use client"

import { Checkbox } from "@/components/ui/checkbox"
import { Field, FieldContent, FieldDescription, FieldGroup, FieldLabel, FieldLegend, FieldSet, FieldTitle } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group"
import { Textarea } from "@/components/ui/textarea"
import { MathText } from "@/components/funda/math-text"

// One answer control for practice and for the onboarding check. The server grades; this only collects.

export type AnswerValue = number | number[] | string | undefined
export type AskedQuestion = { item_id: string; format: string | null; options: string[] | null }

const LETTERS = "ABCDEFGH"
const FORMAT_WORDS: Record<string, string> = {
  mcq: "Pick one",
  msq: "Pick every one that's right",
  numeric: "Type a number",
}

export function answered(format: string | null, v: AnswerValue) {
  if (format === "msq") return Array.isArray(v) && v.length > 0
  if (format === "mcq") return typeof v === "number"
  return typeof v === "string" && v.trim() !== ""
}

export function AnswerControl({
  q,
  value,
  onChange,
  disabled,
}: {
  q: AskedQuestion
  value: AnswerValue
  onChange: (v: AnswerValue) => void
  disabled: boolean
}) {
  const opts = q.options ?? []
  if (q.format === "mcq" && opts.length) {
    return (
      <FieldSet>
        <FieldLegend variant="label">{FORMAT_WORDS.mcq}</FieldLegend>
        <RadioGroup
          value={typeof value === "number" ? String(value) : ""}
          onValueChange={(v) => onChange(Number(v))}
          disabled={disabled}
        >
          {opts.map((o, i) => (
            <FieldLabel key={i} htmlFor={`${q.item_id}-o${i}`}>
              <Field orientation="horizontal">
                <RadioGroupItem value={String(i)} id={`${q.item_id}-o${i}`} />
                <FieldContent>
                  <FieldTitle className="font-normal">
                    <span className="font-medium text-muted-foreground">{LETTERS[i]}.</span> <MathText text={o} />
                  </FieldTitle>
                </FieldContent>
              </Field>
            </FieldLabel>
          ))}
        </RadioGroup>
      </FieldSet>
    )
  }
  if (q.format === "msq" && opts.length) {
    const sel = Array.isArray(value) ? value : []
    return (
      <FieldSet>
        <FieldLegend variant="label">{FORMAT_WORDS.msq}</FieldLegend>
        <FieldGroup data-slot="checkbox-group" className="gap-3">
          {opts.map((o, i) => (
            <FieldLabel key={i} htmlFor={`${q.item_id}-c${i}`}>
              <Field orientation="horizontal">
                <Checkbox
                  id={`${q.item_id}-c${i}`}
                  checked={sel.includes(i)}
                  disabled={disabled}
                  onCheckedChange={(c) => onChange(c ? [...sel, i].sort() : sel.filter((x) => x !== i))}
                />
                <FieldContent>
                  <FieldTitle className="font-normal">
                    <span className="font-medium text-muted-foreground">{LETTERS[i]}.</span> <MathText text={o} />
                  </FieldTitle>
                </FieldContent>
              </Field>
            </FieldLabel>
          ))}
        </FieldGroup>
      </FieldSet>
    )
  }
  if (q.format === "numeric") {
    return (
      <Field>
        <FieldLabel htmlFor={`${q.item_id}-n`}>{FORMAT_WORDS.numeric}</FieldLabel>
        <Input
          id={`${q.item_id}-n`}
          inputMode="decimal"
          className="num max-w-xs"
          value={typeof value === "string" ? value : ""}
          onChange={(e) => onChange(e.target.value)}
          disabled={disabled}
          autoComplete="off"
        />
        <FieldDescription>Units are fine to include. Close answers count, within the key&apos;s precision.</FieldDescription>
      </Field>
    )
  }
  return (
    <Field>
      <FieldLabel htmlFor={`${q.item_id}-t`}>Your answer</FieldLabel>
      <Textarea
        id={`${q.item_id}-t`}
        value={typeof value === "string" ? value : ""}
        onChange={(e) => onChange(e.target.value)}
        disabled={disabled}
        rows={4}
      />
      <FieldDescription>
        The app can&apos;t grade written answers yet, so this one won&apos;t count as evidence. Write it out, then
        compare with the worked answer.
      </FieldDescription>
    </Field>
  )
}
