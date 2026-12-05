// The admin console's map: one view per question (Part 8 section E). Both frontend workers build against this list;
// the shell (app/admin/layout.tsx) renders it. Order = how a product review usually goes.

export type AdminRoute = { href: string; label: string; question: string; group: "Look" | "Try" | "Measure" | "Change" }

export const ADMIN_ROUTES: AdminRoute[] = [
  { href: "/admin", label: "Overview", question: "Who needs attention, and what's happening now?", group: "Look" },
  { href: "/admin/students", label: "Students", question: "What happened to each student, and why?", group: "Look" },
  { href: "/admin/onboarding", label: "Onboarding", question: "Where do new students get stuck in onboarding?", group: "Look" },
  { href: "/admin/time", label: "Time machine", question: "What changes when students live with it for weeks?", group: "Try" },
  { href: "/admin/twins", label: "Plan reacts", question: "Does the plan react the right way?", group: "Try" },
  { href: "/admin/speech", label: "Speech lab", question: "How well and how fast do speech in and out work on this device?", group: "Try" },
  { href: "/admin/situations", label: "Situations", question: "Do the lead's situations behave?", group: "Try" },
  { href: "/admin/checks", label: "Checks", question: "Did the last change make things better or worse?", group: "Measure" },
  { href: "/admin/cost", label: "Cost and speed", question: "Is the Professor answering well, and at what cost?", group: "Measure" },
  { href: "/admin/coverage", label: "Coverage", question: "Which goals and topics can we really serve?", group: "Measure" },
  { href: "/admin/data", label: "Edit data", question: "Change a profile, a score or the course data, and see it take effect", group: "Change" },
  { href: "/admin/courses", label: "Courses", question: "Add, edit or move a course and see who it changes", group: "Change" },
  { href: "/admin/system", label: "System", question: "Model, tracing, the clock and reset", group: "Change" },
]
