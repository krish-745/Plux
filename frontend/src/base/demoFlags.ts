/** Demo build: hide controls for features that are not built yet. Next inlines NEXT_PUBLIC_* at build time. */
export const hideUnbuilt = process.env.NEXT_PUBLIC_DEMO_HIDE_UNBUILT === '1'
