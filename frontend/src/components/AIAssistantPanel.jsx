import React, { useEffect, useRef, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { sendChat } from '../services/api'
import { appendMessage, setError, setSending } from '../store/chatSlice'
import { applyPatch, setLastSavedId } from '../store/interactionSlice'

const examplePrompts = [
  "Today I met with Dr. Smith and discussed Product X efficacy. Sentiment was positive and I shared the brochure.",
  "Actually the name was Dr. John and the sentiment was negative.",
  "Schedule a follow-up next Tuesday at 2pm to discuss pricing.",
  "Suggest follow-ups for this interaction.",
  "Save this interaction.",
]

export default function AIAssistantPanel() {
  const dispatch = useDispatch()
  const { messages, sending, error } = useSelector((s) => s.chat)
  const form = useSelector((s) => s.interaction)
  const [input, setInput] = useState('')
  const scrollRef = useRef(null)

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight })
  }, [messages, sending])

  async function send(textOverride) {
    const text = (textOverride ?? input).trim()
    if (!text || sending) return

    const userMsg = { role: 'user', content: text }
    dispatch(appendMessage(userMsg))
    setInput('')
    dispatch(setSending(true))

    // Use the post-user-message history when calling the backend
    const history = [...messages, userMsg].map((m) => ({ role: m.role, content: m.content }))
    // Strip frontend-only fields from form state before sending
    const { ai_suggested_follow_ups, lastSavedId, ...formForApi } = form

    try {
      const res = await sendChat(history, formForApi)
      dispatch(
        appendMessage({
          role: 'assistant',
          content: res.assistant_message || '(no message)',
          toolCalls: res.tool_calls,
        })
      )
      if (res.form_patch && Object.keys(res.form_patch).length) {
        dispatch(applyPatch(res.form_patch))
      }
      // If save_interaction ran, capture the new DB id
      const saveCall = res.tool_calls?.find((tc) => tc.name === 'save_interaction')
      if (saveCall?.result?.interaction_id) {
        dispatch(setLastSavedId(saveCall.result.interaction_id))
      }
    } catch (e) {
      const msg = e.response?.data?.detail || e.message || 'Request failed'
      dispatch(setError(msg))
      dispatch(
        appendMessage({
          role: 'assistant',
          content: `⚠ ${msg}`,
        })
      )
    } finally {
      dispatch(setSending(false))
    }
  }

  return (
    <section className="flex h-full flex-col rounded-lg border border-ink-200 bg-white shadow-sm">
      <header className="border-b border-ink-200 px-4 py-3">
        <div className="flex items-center gap-2">
          <span className="text-base">🔵</span>
          <span className="text-sm font-semibold text-ink-900">AI Assistant</span>
        </div>
        <p className="text-xs text-ink-500">Log interaction via chat</p>
      </header>

      <div ref={scrollRef} className="flex-1 space-y-3 overflow-y-auto p-4">
        {messages.length === 0 && (
          <div className="rounded-md bg-ink-50 p-3 text-xs leading-relaxed text-ink-700">
            Log interaction details here (e.g., <em>"Met Dr. Smith, discussed Product X efficacy,
            positive sentiment, shared brochure"</em>) or ask for help.
            <div className="mt-3 space-y-1">
              {examplePrompts.map((p) => (
                <button
                  key={p}
                  onClick={() => send(p)}
                  className="block w-full rounded border border-ink-200 bg-white px-2 py-1 text-left text-[11px] text-ink-700 hover:bg-ink-50"
                >
                  ↳ {p}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m, i) => (
          <Message key={i} m={m} />
        ))}

        {sending && (
          <div className="text-xs italic text-ink-400">AI is thinking…</div>
        )}
      </div>

      <footer className="border-t border-ink-200 p-3">
        <form
          onSubmit={(e) => {
            e.preventDefault()
            send()
          }}
          className="flex items-center gap-2"
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Describe interaction..."
            className="flex-1 rounded-md border border-ink-200 bg-white px-3 py-2 text-sm placeholder:text-ink-400 focus:outline-none focus:ring-1 focus:ring-brand-500"
            disabled={sending}
          />
          <button
            type="submit"
            disabled={sending || !input.trim()}
            className="flex items-center gap-1 rounded-md bg-ink-700 px-3 py-2 text-xs font-medium text-white hover:bg-ink-900 disabled:opacity-50"
          >
            ▲ Log
          </button>
        </form>
        {error && <div className="mt-2 text-xs text-red-600">{error}</div>}
      </footer>
    </section>
  )
}

function Message({ m }) {
  const isUser = m.role === 'user'
  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
      <div
        className={`max-w-[90%] rounded-lg px-3 py-2 text-xs leading-relaxed ${
          isUser
            ? 'bg-brand-50 text-ink-900'
            : 'bg-ink-50 text-ink-900'
        }`}
      >
        <div className="whitespace-pre-wrap">{m.content}</div>
        {m.toolCalls?.length > 0 && (
          <div className="mt-2 space-y-1 border-t border-ink-200 pt-2">
            {m.toolCalls.map((tc, i) => (
              <div key={i} className="text-[10px] text-ink-500">
                🔧 <span className="font-mono">{tc.name}</span>
                {tc.result?.interaction_id && ` → #${tc.result.interaction_id}`}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
