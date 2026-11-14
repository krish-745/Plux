'use client'
import dynamic from 'next/dynamic'

/* The team's testing lab (stream 6). Client only, like the other routes. */
const AdminTest = dynamic(() => import('@/admin-test/AdminTest'), { ssr: false })

export default function Page() {
  return <AdminTest />
}
