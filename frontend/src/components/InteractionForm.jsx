import React from 'react'
import { useSelector } from 'react-redux'

/**
 * The left panel. ALL inputs are read-only (per spec — only the AI assistant on the right
 * can mutate this form via Redux dispatches from /chat responses). Inputs are styled to look
 * normal; the cursor and focus rings stay subtle so it doesn't scream "disabled" at the user.
 */
function Field({ label, children }) {
  return (
    <div className="flex flex-col gap-1">
      <label className="text-xs font-semibold text-ink-700">{label}</label>
      {children}
    </div>
  )
}

const inputBase =
  'w-full rounded-md border border-ink-200 bg-white px-3 py-2 text-sm text-ink-900 placeholder:text-ink-400 focus:outline-none focus:ring-1 focus:ring-brand-500'

export default function InteractionForm() {
  const f = useSelector((s) => s.interaction)

  return (
    <section className="ai-driven rounded-lg border border-ink-200 bg-white p-6 shadow-sm">
      <h2 className="mb-4 text-sm font-semibold text-ink-900">Interaction Details</h2>

      <div className="grid grid-cols-2 gap-x-4 gap-y-4">
        <Field label="HCP Name">
          <input
            readOnly
            className={inputBase}
            placeholder="Search or select HCP..."
            value={f.hcp_name || ''}
          />
        </Field>

        <Field label="Interaction Type">
          <div className="relative">
            <select
              disabled
              className={`${inputBase} appearance-none pr-8`}
              value={f.interaction_type || 'Meeting'}
              onChange={() => {}}
            >
              <option>Meeting</option>
              <option>Call</option>
              <option>Email</option>
              <option>Conference</option>
            </select>
            <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-ink-400">
              ⌄
            </span>
          </div>
        </Field>

        <Field label="Date">
          <input readOnly className={inputBase} value={f.date || ''} />
        </Field>

        <Field label="Time">
          <input readOnly className={inputBase} value={f.time || ''} />
        </Field>

        <div className="col-span-2">
          <Field label="Attendees">
            <input
              readOnly
              className={inputBase}
              placeholder="Enter names or search..."
              value={(f.attendees || []).join(', ')}
            />
          </Field>
        </div>

        <div className="col-span-2">
          <Field label="Topics Discussed">
            <div className="relative">
              <textarea
                readOnly
                className={`${inputBase} min-h-[88px] resize-y pr-8`}
                placeholder="Enter key discussion points..."
                value={f.topics_discussed || ''}
              />
              <span className="absolute bottom-2 right-2 text-ink-400" title="Voice note">
                🎙
              </span>
            </div>
          </Field>
        </div>

        <div className="col-span-2">
          <button
            type="button"
            disabled
            className="rounded-md border border-ink-200 bg-ink-50 px-3 py-2 text-xs font-medium text-ink-700"
          >
            ✦ Summarize from Voice Note (Requires Consent)
          </button>
        </div>

        <div className="col-span-2 mt-2">
          <h3 className="mb-2 text-xs font-semibold text-ink-700">
            Materials Shared / Samples Distributed
          </h3>

          <div className="rounded-md border border-ink-200 p-3">
            <div className="mb-3 flex items-center justify-between">
              <div>
                <div className="text-xs font-medium text-ink-900">Materials Shared</div>
                <div className="text-xs italic text-ink-400">
                  {f.materials_shared?.length
                    ? f.materials_shared.join(', ')
                    : 'No materials added.'}
                </div>
              </div>
              <button
                type="button"
                disabled
                className="rounded-md border border-ink-200 bg-white px-3 py-1.5 text-xs font-medium text-ink-700"
              >
                🔍 Search/Add
              </button>
            </div>

            <div className="flex items-center justify-between">
              <div>
                <div className="text-xs font-medium text-ink-900">Samples Distributed</div>
                <div className="text-xs italic text-ink-400">
                  {f.samples_distributed?.length
                    ? f.samples_distributed.join(', ')
                    : 'No samples added.'}
                </div>
              </div>
              <button
                type="button"
                disabled
                className="rounded-md border border-ink-200 bg-white px-3 py-1.5 text-xs font-medium text-ink-700"
              >
                📦 Add Sample
              </button>
            </div>
          </div>
        </div>

        <div className="col-span-2">
          <Field label="Observed/Inferred HCP Sentiment">
            <div className="flex items-center gap-6 text-sm">
              {['Positive', 'Neutral', 'Negative'].map((s) => (
                <label key={s} className="flex items-center gap-2">
                  <input
                    type="radio"
                    name="sentiment"
                    readOnly
                    checked={f.sentiment === s}
                    onChange={() => {}}
                  />
                  <span className="text-ink-700">
                    {s === 'Positive' && '🙂 '}
                    {s === 'Neutral' && '😐 '}
                    {s === 'Negative' && '🙁 '}
                    {s}
                  </span>
                </label>
              ))}
            </div>
          </Field>
        </div>

        <div className="col-span-2">
          <Field label="Outcomes">
            <textarea
              readOnly
              className={`${inputBase} min-h-[64px] resize-y`}
              placeholder="Key outcomes or agreements..."
              value={f.outcomes || ''}
            />
          </Field>
        </div>

        <div className="col-span-2">
          <Field label="Follow-up Actions">
            <textarea
              readOnly
              className={`${inputBase} min-h-[64px] resize-y`}
              placeholder="Enter next steps or tasks..."
              value={f.follow_up_actions || ''}
            />
          </Field>
        </div>

        {f.ai_suggested_follow_ups?.length > 0 && (
          <div className="col-span-2">
            <h3 className="mb-1 text-xs font-semibold text-ink-700">AI Suggested Follow-ups:</h3>
            <ul className="space-y-0.5">
              {f.ai_suggested_follow_ups.map((s, i) => (
                <li key={i}>
                  <span className="cursor-pointer text-xs text-brand-600 underline-offset-2 hover:underline">
                    → {s}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {f.lastSavedId && (
          <div className="col-span-2 mt-2 rounded-md bg-green-50 px-3 py-2 text-xs text-green-700">
            ✓ Saved as interaction #{f.lastSavedId}
          </div>
        )}
      </div>
    </section>
  )
}
