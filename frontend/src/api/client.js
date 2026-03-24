/**
 * API Client
 * All backend calls go through here.
 * Handles streaming SSE responses for real-time chat.
 */

const BASE_URL = import.meta.env.VITE_API_URL || '/api'

// ─── Helpers ─────────────────────────────────────────────────────────────────

async function request(path, options = {}, token = null) {
  const headers = { 'Content-Type': 'application/json', ...options.headers }
  if (token) headers['Authorization'] = `Bearer ${token}`

  const res = await fetch(`${BASE_URL}${path}`, { ...options, headers })

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Request failed' }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }

  return res.json()
}

// ─── Auth ─────────────────────────────────────────────────────────────────────

export const register = (username, email, password) =>
  request('/auth/register', {
    method: 'POST',
    body: JSON.stringify({ username, email, password }),
  })

export const login = (email, password) =>
  request('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  })

export const getMe = (token) => request('/auth/me', {}, token)

// ─── Sessions ────────────────────────────────────────────────────────────────

export const getSessions = (token) => request('/chat/sessions', {}, token)

export const createSession = (title, token) =>
  request('/chat/sessions', {
    method: 'POST',
    body: JSON.stringify({ title }),
  }, token)

export const deleteSession = (sessionId, token) =>
  request(`/chat/sessions/${sessionId}`, { method: 'DELETE' }, token)

// ─── Chat (Streaming) ─────────────────────────────────────────────────────────

/**
 * Stream chat messages via Server-Sent Events.
 * Calls onEvent for each parsed SSE chunk.
 *
 * @param {object} payload - { message, session_id }
 * @param {string} token   - JWT access token
 * @param {function} onEvent - callback(parsedEvent)
 */
export async function streamChat(payload, token, onEvent) {
  const res = await fetch(`${BASE_URL}/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(payload),
  })

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Chat request failed' }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }

  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break

    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split('\n')
    buffer = lines.pop() // keep incomplete last line

    for (const line of lines) {
      if (line.startsWith('data: ')) {
        try {
          const event = JSON.parse(line.slice(6))
          onEvent(event)
        } catch {
          // skip malformed
        }
      }
    }
  }
}

// ─── History ─────────────────────────────────────────────────────────────────

export const getHistory = (sessionId, token) =>
  request(`/history/${sessionId}`, {}, token)

// ─── Feedback ────────────────────────────────────────────────────────────────

export const submitFeedback = (messageId, feedback, token) =>
  request('/chat/feedback', {
    method: 'POST',
    body: JSON.stringify({ message_id: messageId, feedback }),
  }, token)

// ─── Documents ───────────────────────────────────────────────────────────────

export const getDocuments = (token) => request('/documents/list', {}, token)

export async function uploadDocument(file, token) {
  const form = new FormData()
  form.append('file', file)
  const res = await fetch(`${BASE_URL}/documents/upload`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}` },
    body: form,
  })
  if (!res.ok) throw new Error('Upload failed')
  return res.json()
}

export const deleteDocument = (docId, token) =>
  request(`/documents/${docId}`, { method: 'DELETE' }, token)

// ─── Memory ──────────────────────────────────────────────────────────────────

export const getMemories = (token) => request('/memory/list', {}, token)

export const deleteMemory = (memoryId, token) =>
  request(`/memory/${memoryId}`, { method: 'DELETE' }, token)
