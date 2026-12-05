import { redirect } from 'next/navigation'
import { placeHref } from '@/base/places'

/* The old prototype and its landing page are archived (6 Dec 2026, product lead): / opens the current Today. */
export default function Page() {
  redirect(placeHref('today'))
}
