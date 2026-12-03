import { Shell } from "@/components/funda/shell"

export default async function StudentLayout({
  children,
  params,
}: {
  children: React.ReactNode
  params: Promise<{ sid: string }>
}) {
  const { sid } = await params
  return <Shell sid={sid}>{children}</Shell>
}
