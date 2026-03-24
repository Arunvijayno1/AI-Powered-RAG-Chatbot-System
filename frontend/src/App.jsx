/**
 * App.jsx — root component.
 * Handles auth gate and responsive layout (sidebar + chat window).
 */

import { useState } from 'react'
import { Menu } from 'lucide-react'
import { useAuthStore } from './store/chatStore'
import AuthPage from './components/Auth/AuthPage'
import Sidebar from './components/Sidebar/Sidebar'
import ChatWindow from './components/Chat/ChatWindow'

export default function App() {
  const { isAuthenticated } = useAuthStore()
  const [sidebarOpen, setSidebarOpen] = useState(false)

  if (!isAuthenticated) {
    return <AuthPage />
  }

  return (
    <div className="flex h-screen bg-surface-900 overflow-hidden">
      {/* ── Desktop Sidebar (always visible ≥ md) ── */}
      <div className="hidden md:flex w-64 shrink-0 flex-col">
        <Sidebar />
      </div>

      {/* ── Mobile Sidebar Overlay ── */}
      {sidebarOpen && (
        <>
          {/* Backdrop */}
          <div
            className="fixed inset-0 bg-black/60 z-40 md:hidden animate-fade-in"
            onClick={() => setSidebarOpen(false)}
          />
          {/* Drawer */}
          <div className="fixed inset-y-0 left-0 w-72 z-50 md:hidden animate-slide-up">
            <Sidebar onClose={() => setSidebarOpen(false)} />
          </div>
        </>
      )}

      {/* ── Main Content ── */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Mobile header */}
        <div className="flex items-center gap-3 px-4 py-3 border-b border-white/5 md:hidden">
          <button
            onClick={() => setSidebarOpen(true)}
            className="btn-ghost p-1.5"
          >
            <Menu className="w-5 h-5" />
          </button>
          <span className="text-sm font-medium text-gray-300">RAG Chatbot</span>
        </div>

        {/* Chat */}
        <div className="flex-1 overflow-hidden">
          <ChatWindow />
        </div>
      </div>
    </div>
  )
}
