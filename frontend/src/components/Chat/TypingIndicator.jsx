/**
 * TypingIndicator — animated dots shown while waiting for the first token
 * StreamingBubble — renders the live streaming content as it arrives
 */

import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Bot } from 'lucide-react'

export function TypingIndicator() {
  return (
    <div className="flex gap-3 animate-fade-in">
      <div className="shrink-0 w-7 h-7 rounded-full bg-accent-500/15 border border-accent-500/20 flex items-center justify-center mt-0.5">
        <Bot className="w-3.5 h-3.5 text-accent-400" />
      </div>
      <div className="bg-surface-800 border border-white/5 rounded-2xl rounded-tl-sm px-4 py-3">
        <div className="flex items-center gap-1.5 h-5">
          <span className="typing-dot" />
          <span className="typing-dot" />
          <span className="typing-dot" />
        </div>
      </div>
    </div>
  )
}

export function StreamingBubble({ content }) {
  return (
    <div className="flex gap-3 animate-fade-in">
      <div className="shrink-0 w-7 h-7 rounded-full bg-accent-500/15 border border-accent-500/20 flex items-center justify-center mt-0.5">
        <Bot className="w-3.5 h-3.5 text-accent-400" />
      </div>
      <div className="bg-surface-800 border border-white/5 rounded-2xl rounded-tl-sm px-4 py-3 flex-1 min-w-0 max-w-[85%]">
        <div className="prose-chat text-gray-200">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>
            {content}
          </ReactMarkdown>
        </div>
        {/* Blinking cursor */}
        <span className="inline-block w-0.5 h-4 bg-accent-400 animate-pulse ml-0.5 align-middle" />
      </div>
    </div>
  )
}
