import { createSlice } from '@reduxjs/toolkit'

const todayStr = () => new Date().toISOString().slice(0, 10)
const nowTimeStr = () => {
  const d = new Date()
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

const initialState = {
  hcp_name: '',
  interaction_type: 'Meeting',
  date: todayStr(),
  time: nowTimeStr(),
  attendees: [],
  topics_discussed: '',
  materials_shared: [],
  samples_distributed: [],
  sentiment: 'Neutral',
  outcomes: '',
  follow_up_actions: '',
  ai_suggested_follow_ups: [],
  lastSavedId: null,
}

/**
 * applyPatch: shallow-merge whatever the LangGraph agent sends back.
 * Lists are replaced wholesale (matches `log_interaction` / `edit_interaction` semantics);
 * scalars are simply overwritten.
 */
const interactionSlice = createSlice({
  name: 'interaction',
  initialState,
  reducers: {
    applyPatch(state, action) {
      const patch = action.payload || {}
      for (const [key, value] of Object.entries(patch)) {
        if (value === null || value === undefined) continue
        state[key] = value
      }
    },
    resetForm() {
      return { ...initialState, date: todayStr(), time: nowTimeStr() }
    },
    setLastSavedId(state, action) {
      state.lastSavedId = action.payload
    },
  },
})

export const { applyPatch, resetForm, setLastSavedId } = interactionSlice.actions
export default interactionSlice.reducer
