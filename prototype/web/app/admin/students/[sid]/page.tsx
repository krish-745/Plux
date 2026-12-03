"use client"

import * as React from "react"

import { Loading } from "@/components/funda/states"
import { StudentView } from "@/components/admin/a-student"

export default function Page() {
  return (
    <React.Suspense fallback={<Loading step="Opening the student…" />}>
      <StudentView />
    </React.Suspense>
  )
}
