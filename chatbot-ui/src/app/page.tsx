'use client'

import dynamic from 'next/dynamic'

const ChatBot = dynamic(() => import('@/components/ChatBot'), {
  ssr: false,
  loading: () => (
    <div className="flex items-center justify-center h-screen bg-gray-50">
      <div className="text-lg">Loading...</div>
    </div>
  )
})

export default function Home() {
  return <ChatBot />
}