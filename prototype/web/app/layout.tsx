import type { Metadata } from "next"
// Fonts ship with the app, never fetched (PS section 5).
import "@fontsource-variable/inter"
import "@fontsource-variable/jetbrains-mono"

import "./globals.css"
import { ThemeProvider } from "@/components/theme-provider"
import { Toaster } from "@/components/ui/sonner"
import { DevAgentation } from "@/components/dev-agentation"

export const metadata: Metadata = {
  title: "Funda",
  description: "A study buddy that plans from what you've shown, and says why.",
}

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" suppressHydrationWarning className="antialiased">
      <body className="min-h-svh bg-background font-sans text-foreground">
        <ThemeProvider>
          {children}
          <Toaster position="bottom-left" />
          <DevAgentation />
        </ThemeProvider>
      </body>
    </html>
  )
}
