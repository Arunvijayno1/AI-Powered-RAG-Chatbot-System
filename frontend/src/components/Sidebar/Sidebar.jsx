/**
 * Sidebar — session list, new chat button, user info, settings panels
 */

import { useEffect, useState } from 'react'
import {
  Plus, MessageSquare, Trash2, Bot, LogOut, ChevronRight,
  FileText, Brain, X, Upload, Loader2, Database, FileType
} from 'lucide-react'
import clsx from 'clsx'
import { useAuthStore, useChatStore } from '../../store/chatStore'
import * as api from '../../api/client'

export default function Sidebar({ onClose }) {
  const { user, token, logout } = useAuthStore()
  const { sessions, activeSessionId, loadSessions, selectSession, newSession } = useChatStore()
  const [panel, setPanel] = useState(null)

  useEffect(() => { loadSessions() }, [])

  const handleNew = () => { newSession(); onClose?.() }
  const handleSelect = (id) => { selectSession(id); onClose?.() }

  return (
    <div className="flex flex-col h-full bg-surface-850 border-r border-white/5">
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-white/5">
        <div className="flex items-center gap-2">
          <Bot className="w-5 h-5 text-accent-400" />
          <span className="font-semibold text-gray-100 text-sm">RAG Chatbot</span>
        </div>
        {onClose && (
          <button onClick={onClose} className="btn-ghost p-1.5">
            <X className="w-4 h-4" />
          </button>
        )}
      </div>

      {/* New Chat */}
      <div className="p-3">
        <button
          onClick={handleNew}
          className="w-full flex items-center gap-2 px-3 py-2 bg-accent-500/10 hover:bg-accent-500/20
                     border border-accent-500/20 rounded-lg text-accent-400 text-sm font-medium transition-colors"
        >
          <Plus className="w-4 h-4" />
          New Chat
        </button>
      </div>

      {/* Sessions */}
      <div className="flex-1 overflow-y-auto px-2 pb-2">
        {sessions.length === 0 ? (
          <p className="text-center text-xs text-gray-600 py-8">No conversations yet</p>
        ) : (
          <div className="space-y-0.5">
            {sessions.map((s) => (
              <SessionItem
                key={s.id}
                session={s}
                isActive={s.id === activeSessionId}
                onSelect={() => handleSelect(s.id)}
                token={token}
                onDelete={() => loadSessions()}
              />
            ))}
          </div>
        )}
      </div>

      {/* Bottom panel toggles */}
      <div className="border-t border-white/5 p-2 space-y-0.5">
        <button
          onClick={() => setPanel(panel === 'docs' ? null : 'docs')}
          className={clsx('btn-ghost w-full flex items-center gap-2 text-left', panel === 'docs' && 'text-accent-400')}
        >
          <FileText className="w-4 h-4" />
          <span className="text-xs">Knowledge Base</span>
          <ChevronRight className={clsx('w-3 h-3 ml-auto transition-transform', panel === 'docs' && 'rotate-90')} />
        </button>
        <button
          onClick={() => setPanel(panel === 'memory' ? null : 'memory')}
          className={clsx('btn-ghost w-full flex items-center gap-2 text-left', panel === 'memory' && 'text-accent-400')}
        >
          <Brain className="w-4 h-4" />
          <span className="text-xs">Memory</span>
          <ChevronRight className={clsx('w-3 h-3 ml-auto transition-transform', panel === 'memory' && 'rotate-90')} />
        </button>
      </div>

      {panel === 'docs' && <DocsPanel token={token} />}
      {panel === 'memory' && <MemoryPanel token={token} />}

      {/* User footer */}
      <div className="p-3 border-t border-white/5 flex items-center gap-2">
        <div className="flex-1 min-w-0">
          <p className="text-xs font-medium text-gray-300 truncate">{user?.username}</p>
          <p className="text-xs text-gray-600 truncate">{user?.email}</p>
        </div>
        <button onClick={logout} className="btn-ghost p-1.5 text-gray-500" title="Sign out">
          <LogOut className="w-4 h-4" />
        </button>
      </div>
    </div>
  )
}

// ─── Session Item ──────────────────────────────────────────────────────────────

function SessionItem({ session, isActive, onSelect, token, onDelete }) {
  const [hovered, setHovered] = useState(false)

  const handleDelete = async (e) => {
    e.stopPropagation()
    await api.deleteSession(session.id, token)
    onDelete()
  }

  return (
    <div
      onClick={onSelect}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      className={clsx(
        'group flex items-center gap-2 px-3 py-2 rounded-lg cursor-pointer text-sm transition-colors',
        isActive ? 'bg-accent-500/15 text-gray-100' : 'text-gray-400 hover:bg-surface-800 hover:text-gray-200'
      )}
    >
      <MessageSquare className="w-3.5 h-3.5 shrink-0 opacity-60" />
      <span className="flex-1 truncate text-xs">{session.title || 'Untitled'}</span>
      {hovered && (
        <button onClick={handleDelete} className="opacity-0 group-hover:opacity-100 p-0.5 hover:text-red-400 transition-all">
          <Trash2 className="w-3 h-3" />
        </button>
      )}
    </div>
  )
}

// ─── Docs Panel ───────────────────────────────────────────────────────────────

function FileIcon({ ext }) {
  if (ext === '.pdf') return <span className="text-red-400 text-xs font-bold">PDF</span>
  if (ext === '.md')  return <span className="text-blue-400 text-xs font-bold">MD</span>
  return <Database className="w-3 h-3 text-gray-600" />
}

function DocsPanel({ token }) {
  const [docs, setDocs] = useState([])
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState('')

  const loadDocs = () => {
    api.getDocuments(token).then(setDocs).catch(() => {})
  }

  useEffect(() => { loadDocs() }, [])

  const handleUpload = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploadError('')
    setUploading(true)
    try {
      await api.uploadDocument(file, token)
      loadDocs()
    } catch (err) {
      setUploadError(err.message || 'Upload failed')
    } finally {
      setUploading(false)
      e.target.value = ''
    }
  }

  const handleDelete = async (id, filename) => {
    await api.deleteDocument(id, token).catch(() => {})
    loadDocs()
  }

  return (
    <div className="border-t border-white/5 p-3 max-h-56 overflow-y-auto">
      {/* Upload button */}
      <label className={clsx(
        'flex items-center gap-2 cursor-pointer text-xs mb-2 transition-colors',
        uploading ? 'text-gray-500 cursor-not-allowed' : 'text-accent-400 hover:text-accent-300'
      )}>
        {uploading
          ? <Loader2 className="w-3.5 h-3.5 animate-spin" />
          : <Upload className="w-3.5 h-3.5" />
        }
        {uploading ? 'Uploading…' : 'Upload file (.txt, .md, .pdf)'}
        <input
          type="file"
          accept=".txt,.md,.pdf"
          onChange={handleUpload}
          disabled={uploading}
          className="hidden"
        />
      </label>

      {/* Error */}
      {uploadError && (
        <p className="text-xs text-red-400 mb-2 bg-red-500/10 px-2 py-1 rounded">{uploadError}</p>
      )}

      {/* Document list */}
      {docs.length === 0 ? (
        <p className="text-xs text-gray-700">No documents uploaded yet</p>
      ) : (
        docs.map((d) => (
          <div key={d.id} className="flex items-center gap-2 py-1 group">
            <FileIcon ext={d.file_type} />
            <span className="text-xs text-gray-500 truncate flex-1">{d.filename}</span>
            <span className="text-xs text-gray-700 shrink-0">{d.chunk_count}c</span>
            <button
              onClick={() => handleDelete(d.id, d.filename)}
              className="opacity-0 group-hover:opacity-100 text-gray-600 hover:text-red-400 transition-all shrink-0"
            >
              <X className="w-3 h-3" />
            </button>
          </div>
        ))
      )}
    </div>
  )
}

// ─── Memory Panel ─────────────────────────────────────────────────────────────

function MemoryPanel({ token }) {
  const [memories, setMemories] = useState([])

  useEffect(() => {
    api.getMemories(token).then((data) => setMemories(data.memories || [])).catch(() => {})
  }, [])

  const handleDelete = async (id) => {
    await api.deleteMemory(id, token).catch(() => {})
    setMemories((prev) => prev.filter((m) => m.id !== id))
  }

  return (
    <div className="border-t border-white/5 p-3 max-h-48 overflow-y-auto">
      {memories.length === 0 ? (
        <p className="text-xs text-gray-600">No memories stored yet. Start chatting!</p>
      ) : (
        memories.map((m) => (
          <div key={m.id} className="flex items-start gap-2 py-1 group">
            <span className="text-xs text-gray-500 flex-1 leading-relaxed">{m.content}</span>
            <button
              onClick={() => handleDelete(m.id)}
              className="opacity-0 group-hover:opacity-100 text-gray-600 hover:text-red-400 transition-all shrink-0"
            >
              <X className="w-3 h-3" />
            </button>
          </div>
        ))
      )}
    </div>
  )
}
