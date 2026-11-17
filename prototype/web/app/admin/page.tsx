"use client"

import * as React from "react"

import { Loading } from "@/components/funda/states"
import { OverviewView } from "@/components/admin/a-overview"

export default function AdminPage() {
  return (
    <React.Suspense fallback={<Loading step="Opening the console…" />}>
      <OverviewView />
    </React.Suspense>
  )
}
