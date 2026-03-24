/**
 * MessageBubble — renders a single chat message.
 * - User messages: right-aligned, plain text
 * - Assistant messages: left-aligned, markdown rendered, with sources + feedback
 */

import { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { ThumbsUp, ThumbsDown, ChevronDown, ChevronUp, Bot, User } from 'lucide-react'
import clsx from 'clsx'
import { useChatStore } from '../../store/chatStore'

export default function MessageBubble({ message }) {
  const { submitFeedback } = useChatStore()
  const [showSources, setShowSources] = useState(false)
  const isAssistant = message.role === 'assistant'

  const handleFeedback = (type) => {
    if (message.feedback) return // already voted
    submitFeedback(message.id, type)
  }

  return (
    <div
      className={clsx(
        'flex gap-3 animate-slide-up',
        isAssistant ? 'flex-row' : 'flex-row-reverse'
      )}
    >
      {/* Avatar */}
      <div
        className={clsx(
          'shrink-0 w-7 h-7 rounded-full flex items-center justify-center mt-0.5',
          isAssistant
            ? 'bg-accent-500/15 border border-accent-500/20'
            : 'bg-surface-800 border border-white/5'
        )}
      >
        {isAssistant
          ? <Bot className="w-3.5 h-3.5 text-accent-400" />
          : <User className="w-3.5 h-3.5 text-gray-400" />
        }
      </div>

      {/* Content */}
      <div className={clsx('flex-1 min-w-0', !isAssistant && 'flex flex-col items-end')}>
        <div
          className={clsx(
            'rounded-2xl px-4 py-3 max-w-[85%]',
            isAssistant
              ? 'bg-surface-800 border border-white/5 rounded-tl-sm'
              : 'bg-accent-500/20 border border-accent-500/20 rounded-tr-sm'
          )}
        >
          {isAssistant ? (
            <div className="prose-chat text-gray-200">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {message.content}
              </ReactMarkdown>
            </div>
          ) : (
            <p className="text-sm text-gray-100 leading-relaxed whitespace-pre-wrap">
              {message.content}
            </p>
          )}
        </div>

        {/* Sources + Feedback row (assistant only) */}
        {isAssistant && (
          <div className="flex items-center gap-3 mt-1.5 px-1">
            {/* Sources toggle */}
            {message.sources?.length > 0 && (
              <button
                onClick={() => setShowSources(!showSources)}
                className="flex items-center gap-1 text-xs text-gray-600 hover:text-gray-400 transition-colors"
              >
                {showSources ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
                {message.sources.length} source{message.sources.length > 1 ? 's' : ''}
              </button>
            )}

            {/* Feedback buttons */}
            <div className="flex items-center gap-1 ml-auto">
              <button
                onClick={() => handleFeedback('up')}
                disabled={!!message.feedback}
                className={clsx(
                  'p-1 rounded transition-colors',
                  message.feedback === 'up'
                    ? 'text-green-400'
                    : 'text-gray-700 hover:text-gray-400 disabled:cursor-default'
                )}
              >
                <ThumbsUp className="w-3 h-3" />
              </button>
              <button
                onClick={() => handleFeedback('down')}
                disabled={!!message.feedback}
                className={clsx(
                  'p-1 rounded transition-colors',
                  message.feedback === 'down'
                    ? 'text-red-400'
                    : 'text-gray-700 hover:text-gray-400 disabled:cursor-default'
                )}
              >
                <ThumbsDown className="w-3 h-3" />
              </button>
            </div>
          </div>
        )}

        {/* Expanded sources */}
        {isAssistant && showSources && message.sources?.length > 0 && (
          <div className="mt-2 space-y-1.5 max-w-[85%]">
            {message.sources.map((src, i) => (
              <div
                key={i}
                className="bg-surface-900 border border-white/5 rounded-lg px-3 py-2 text-xs"
              >
                <p className="text-gray-500 font-medium mb-0.5 truncate">
                  📄 {src.source}
                  <span className="ml-2 text-gray-700">score: {src.score?.toFixed(2)}</span>
                </p>
                <p className="text-gray-600 line-clamp-2">{src.text}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
