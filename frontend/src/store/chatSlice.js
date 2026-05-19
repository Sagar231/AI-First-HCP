import { createSlice } from '@reduxjs/toolkit'

const initialState = {
  messages: [], // {role: 'user'|'assistant', content: string, toolCalls?: [{name, result}]}
  sending: false,
  error: null,
}

const chatSlice = createSlice({
  name: 'chat',
  initialState,
  reducers: {
    appendMessage(state, action) {
      state.messages.push(action.payload)
    },
    setSending(state, action) {
      state.sending = action.payload
      if (action.payload) state.error = null
    },
    setError(state, action) {
      state.error = action.payload
      state.sending = false
    },
    clearChat() {
      return initialState
    },
  },
})

export const { appendMessage, setSending, setError, clearChat } = chatSlice.actions
export default chatSlice.reducer
