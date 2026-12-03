import { ApiError } from '../api/client'
import { type MessageDraftOut, useJobMessages, useSendJobMessages, useSingleFlight } from '../api/hooks'
import { formatTimestamp } from '../format'

const RECIPIENT_HEADINGS: Record<MessageDraftOut['recipient_type'], string> = {
  CUSTOMER: 'Asiakkaalle',
  CLEANER: 'Sijaiselle',
}

function errorText(error: unknown, fallback: string): string {
  return error instanceof ApiError && error.detail ? error.detail : fallback
}

// Message drafts of a reassigned job and the send button (AC-29). The texts are read-only:
// the server builds them again when sending.
export function JobMessages({ jobId }: { jobId: number }) {
  const messages = useJobMessages(jobId, true)
  const send = useSendJobMessages(jobId)
  const sendOnce = useSingleFlight()

  if (messages.isError) {
    return (
      <div role="alert" className="space-y-2 text-sm">
        <p className="text-red-800">
          {errorText(messages.error, 'Viestiluonnoksia ei saatu haettua.')}
        </p>
        <button
          type="button"
          onClick={() => void messages.refetch()}
          disabled={messages.isFetching}
          className="rounded-md bg-slate-800 px-3 py-1.5 text-sm font-medium text-white hover:bg-slate-700 disabled:opacity-50"
        >
          Yritä uudelleen
        </button>
      </div>
    )
  }
  if (messages.isPending) {
    return <p className="text-sm text-slate-600">Haetaan viestiluonnoksia…</p>
  }

  const { messages: drafts } = messages.data
  // The send response is used at once, so the button does not come back while the drafts
  // are refetched.
  const sentAt = messages.data.sent_at ?? send.data?.sent_at ?? null

  return (
    <div className="space-y-3 text-sm">
      <h3 className="font-semibold text-slate-900">Viestit</h3>
      {drafts.map((draft) => (
        <div
          key={`${draft.recipient_type}-${draft.recipient_id}`}
          className="space-y-1 rounded-md border border-slate-200 bg-slate-50 p-3"
        >
          <p className="font-medium text-slate-900">
            {RECIPIENT_HEADINGS[draft.recipient_type]}: {draft.recipient_name}
          </p>
          <p className="whitespace-pre-line text-slate-800">{draft.text}</p>
        </div>
      ))}
      {send.isSuccess && (
        <p
          role="status"
          className="rounded-md border border-green-300 bg-green-50 p-3 font-medium text-green-900"
        >
          Viestit lähetetty viestilokiin.
        </p>
      )}
      {sentAt ? (
        <p className="text-slate-700">Viestit lähetetty {formatTimestamp(sentAt)}</p>
      ) : (
        <button
          type="button"
          onClick={() => sendOnce((done) => send.mutate(undefined, { onSettled: done }))}
          disabled={send.isPending}
          className="rounded-md bg-slate-800 px-3 py-1.5 text-sm font-medium text-white hover:bg-slate-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {send.isPending ? 'Lähetetään…' : 'Lähetä viestit'}
        </button>
      )}
      {send.isError && (
        <p role="alert" className="rounded-md border border-red-300 bg-red-50 p-3 text-red-900">
          {errorText(send.error, 'Viestejä ei saatu lähetettyä.')}
        </p>
      )}
    </div>
  )
}
