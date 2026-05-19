import React from 'react'
import { useDispatch } from 'react-redux'
import InteractionForm from './components/InteractionForm'
import AIAssistantPanel from './components/AIAssistantPanel'
import { resetForm } from './store/interactionSlice'
import { clearChat } from './store/chatSlice'

export default function App() {
  const dispatch = useDispatch()

  return (
    <div className="mx-auto max-w-[1400px] p-6">
      <header className="mb-4 flex items-center justify-between">
        <h1 className="text-xl font-semibold text-ink-900">Log HCP Interaction</h1>
        <button
          onClick={() => {
            dispatch(resetForm())
            dispatch(clearChat())
          }}
          className="rounded-md border border-ink-200 bg-white px-3 py-1.5 text-xs font-medium text-ink-700 hover:bg-ink-50"
        >
          ↻ New interaction
        </button>
      </header>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-[2fr_1fr]">
        <InteractionForm />
        <div className="lg:sticky lg:top-6 lg:h-[calc(100vh-7rem)]">
          <AIAssistantPanel />
        </div>
      </div>
    </div>
  )
}
