/**
 * InputBar — message input with send button and keyboard shortcuts.
 * Supports multi-line input (Shift+Enter) and auto-resize.
 */

import { useState, useRef, useEffect } from 'react'
import { Send, Loader2 } from 'lucide-react'
import clsx from 'clsx'

export default function InputBar({ onSend, disabled }) {
  const [value, setValue] = useState('')
  const textareaRef = useRef(null)

  // Auto-resize textarea
  useEffect(() => {
    const el = textareaRef.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = Math.min(el.scrollHeight, 180) + 'px'
  }, [value])

  const handleSend = () => {
    const msg = value.trim()
    if (!msg || disabled) return
    onSend(msg)
    setValue('')
    // Reset height
    if (textareaRef.current) textareaRef.current.style.height = 'auto'
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div className="p-4 border-t border-white/5">
      <div className="max-w-3xl mx-auto">
        <div
          className={clsx(
            'flex items-end gap-3 bg-surface-800 border rounded-2xl px-4 py-3 transition-all',
            disabled
              ? 'border-white/5 opacity-60'
              : 'border-white/10 focus-within:border-accent-500/50 focus-within:ring-1 focus-within:ring-accent-500/20'
          )}
        >
          <textarea
            ref={textareaRef}
            value={value}
            onChange={(e) => setValue(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={disabled}
            placeholder="Ask anything… (Shift+Enter for new line)"
            rows={1}
            className="flex-1 bg-transparent text-gray-100 text-sm placeholder-gray-600
                       resize-none outline-none leading-relaxed max-h-[180px] min-h-[24px]"
          />
          <button
            onClick={handleSend}
            disabled={disabled || !value.trim()}
            className={clsx(
              'shrink-0 w-8 h-8 rounded-lg flex items-center justify-center transition-all',
              disabled || !value.trim()
                ? 'text-gray-700 cursor-not-allowed'
                : 'bg-accent-500 hover:bg-accent-600 text-white shadow-sm hover:shadow-accent-500/20 hover:shadow-md'
            )}
          >
            {disabled
              ? <Loader2 className="w-4 h-4 animate-spin" />
              : <Send className="w-3.5 h-3.5" />
            }
          </button>
        </div>
        <p className="text-center text-xs text-gray-700 mt-2">
          RAG-powered · Sources cited · Memory-aware
        </p>
      </div>
    </div>
  )
}
