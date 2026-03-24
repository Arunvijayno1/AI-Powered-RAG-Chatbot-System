/**
 * Global state management using Zustand.
 * Manages: authentication, sessions, messages, UI state.
 */

import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import * as api from '../api/client'

// ─── Auth Store ──────────────────────────────────────────────────────────────

export const useAuthStore = create(
  persist(
    (set, get) => ({
      token: null,
      user: null,
      isAuthenticated: false,

      login: async (email, password) => {
        const data = await api.login(email, password)
        set({ token: data.access_token, user: data.user, isAuthenticated: true })
        return data
      },

      register: async (username, email, password) => {
        const data = await api.register(username, email, password)
        set({ token: data.access_token, user: data.user, isAuthenticated: true })
        return data
      },

      logout: () => {
        set({ token: null, user: null, isAuthenticated: false })
        useChatStore.getState().reset()
      },
    }),
    {
      name: 'rag-auth',
      partialize: (state) => ({ token: state.token, user: state.user, isAuthenticated: state.isAuthenticated }),
    }
  )
)

// ─── Chat Store ──────────────────────────────────────────────────────────────

export const useChatStore = create((set, get) => ({
  // Sessions
  sessions: [],
  activeSessionId: null,

  // Messages for current session
  messages: [],

  // UI state
  isLoading: false,
  isStreaming: false,
  streamingContent: '',
  error: null,

  // ── Actions ────────────────────────────────────────────────────────────────

  loadSessions: async () => {
    const token = useAuthStore.getState().token
    const sessions = await api.getSessions(token)
    set({ sessions })
  },

  selectSession: async (sessionId) => {
    const token = useAuthStore.getState().token
    set({ activeSessionId: sessionId, isLoading: true, messages: [] })
    try {
      const data = await api.getHistory(sessionId, token)
      set({ messages: data.messages, isLoading: false })
    } catch {
      set({ isLoading: false })
    }
  },

  newSession: async () => {
    set({ activeSessionId: null, messages: [] })
  },

  sendMessage: async (content) => {
    const token = useAuthStore.getState().token
    const { activeSessionId } = get()

    // Optimistically add user message
    const userMsg = {
      id: `temp-${Date.now()}`,
      role: 'user',
      content,
      created_at: new Date().toISOString(),
      sources: [],
    }
    set((state) => ({
      messages: [...state.messages, userMsg],
      isStreaming: true,
      streamingContent: '',
      error: null,
    }))

    let streamingText = ''
    let newSessionId = activeSessionId
    let sources = []
    let assistantMsgId = null

    try {
      await api.streamChat(
        { message: content, session_id: activeSessionId },
        token,
        (event) => {
          if (event.type === 'session_id') {
            newSessionId = event.session_id
            if (!activeSessionId) {
              set({ activeSessionId: newSessionId })
            }
          } else if (event.type === 'token') {
            streamingText += event.content
            set({ streamingContent: streamingText })
          } else if (event.type === 'sources') {
            sources = event.sources
          } else if (event.type === 'done') {
            assistantMsgId = event.message_id
          }
        }
      )
    } catch (err) {
      set({ error: err.message, isStreaming: false, streamingContent: '' })
      return
    }

    // Commit assistant message
    const assistantMsg = {
      id: assistantMsgId || `ai-${Date.now()}`,
      role: 'assistant',
      content: streamingText,
      created_at: new Date().toISOString(),
      sources,
    }

    set((state) => ({
      messages: [...state.messages, assistantMsg],
      isStreaming: false,
      streamingContent: '',
    }))

    // Reload sessions to reflect new/updated session
    get().loadSessions()
  },

  submitFeedback: async (messageId, feedback) => {
    const token = useAuthStore.getState().token
    await api.submitFeedback(messageId, feedback, token)
    set((state) => ({
      messages: state.messages.map((m) =>
        m.id === messageId ? { ...m, feedback } : m
      ),
    }))
  },

  reset: () => set({
    sessions: [],
    activeSessionId: null,
    messages: [],
    isLoading: false,
    isStreaming: false,
    streamingContent: '',
    error: null,
  }),
}))
