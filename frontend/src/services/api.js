import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

export const api = axios.create({
  baseURL: API_BASE,
  headers: { 'Content-Type': 'application/json' },
})

export async function sendChat(messages, currentFormState) {
  const { data } = await api.post('/chat', {
    messages,
    current_form_state: currentFormState,
  })
  return data
}

export async function saveInteraction(form) {
  const { data } = await api.post('/interactions', form)
  return data
}
