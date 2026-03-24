/**
 * ChatWindow — scrollable message list.
 * Shows: empty state → messages → streaming bubble → typing indicator
 */

import { useEffect, useRef } from 'react'
import { Bot, Sparkles, Zap, Brain } from 'lucide-react'
import { useChatStore } from '../../store/chatStore'
import MessageBubble from './MessageBubble'
import { TypingIndicator, StreamingBubble } from './TypingIndicator'
import InputBar from './InputBar'

const SUGGESTIONS = [
  'What can you help me with?',
  'Summarize the uploaded documents',
  'What do you remember about me?',
  'Explain retrieval-augmented generation',
]

export default function ChatWindow() {
  const { messages, isStreaming, streamingContent, isLoading, sendMessage } = useChatStore()
  const bottomRef = useRef(null)

  // Auto-scroll to bottom on new messages
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, streamingContent])

  const isEmpty = messages.length === 0 && !isStreaming && !isLoading

  return (
    <div className="flex flex-col h-full">
      {/* Messages area */}
      <div className="flex-1 overflow-y-auto">
        {isEmpty ? (
          <EmptyState onSuggestion={sendMessage} />
        ) : (
          <div className="max-w-3xl mx-auto px-4 py-6 space-y-6">
            {isLoading && <TypingIndicator />}

            {messages.map((msg) => (
              <MessageBubble key={msg.id} message={msg} />
            ))}

            {/* Live streaming response */}
            {isStreaming && streamingContent && (
              <StreamingBubble content={streamingContent} />
            )}

            {/* Waiting for first token */}
            {isStreaming && !streamingContent && (
              <TypingIndicator />
            )}

            <div ref={bottomRef} />
          </div>
        )}
      </div>

      {/* Input */}
      <InputBar onSend={sendMessage} disabled={isStreaming || isLoading} />
    </div>
  )
}

// ─── Empty State ──────────────────────────────────────────────────────────────

function EmptyState({ onSuggestion }) {
  return (
    <div className="flex flex-col items-center justify-center h-full px-4 pb-8 text-center">
      {/* Icon */}
      <div className="w-16 h-16 bg-accent-500/10 border border-accent-500/20 rounded-2xl
                      flex items-center justify-center mb-6 animate-fade-in">
        <Bot className="w-8 h-8 text-accent-400" />
      </div>

      <h2 className="text-xl font-semibold text-gray-100 mb-2 animate-fade-in">
        How can I help you?
      </h2>
      <p className="text-sm text-gray-500 max-w-sm mb-8 animate-fade-in">
        I have access to your knowledge base and remember our past conversations.
      </p>

      {/* Capability pills */}
      <div className="flex flex-wrap gap-2 justify-center mb-8 animate-fade-in">
        {[
          { icon: Brain, label: 'Persistent Memory' },
          { icon: Zap, label: 'RAG Retrieval' },
          { icon: Sparkles, label: 'GPT-4o Powered' },
        ].map(({ icon: Icon, label }) => (
          <div key={label} className="flex items-center gap-1.5 bg-surface-800 border border-white/5
                                      rounded-full px-3 py-1.5 text-xs text-gray-400">
            <Icon className="w-3 h-3 text-accent-400" />
            {label}
          </div>
        ))}
      </div>

      {/* Suggestions */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 w-full max-w-xl animate-fade-in">
        {SUGGESTIONS.map((s) => (
          <button
            key={s}
            onClick={() => onSuggestion(s)}
            className="text-left bg-surface-800 hover:bg-surface-800/80 border border-white/5
                       hover:border-accent-500/30 rounded-xl px-4 py-3 text-sm text-gray-400
                       hover:text-gray-200 transition-all duration-200"
          >
            {s}
          </button>
        ))}
      </div>
    </div>
  )
}
