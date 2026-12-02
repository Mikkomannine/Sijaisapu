import { useEffect, useState } from 'react'
import { useResetDemo } from '../api/hooks'
import { ConfirmDialog } from './ConfirmDialog'

const SUCCESS_MESSAGE_MS = 5000

// "Nollaa demo": asks for confirmation in an app modal, then restores the demo data.
export function ResetDemoButton() {
  const reset = useResetDemo()
  const [confirmOpen, setConfirmOpen] = useState(false)
  // Time of the last successful reset while its message is shown, otherwise null.
  const [succeededAt, setSucceededAt] = useState<number | null>(null)

  useEffect(() => {
    if (succeededAt === null) return
    const timer = window.setTimeout(() => setSucceededAt(null), SUCCESS_MESSAGE_MS)
    return () => window.clearTimeout(timer)
  }, [succeededAt])

  function confirm() {
    setConfirmOpen(false)
    setSucceededAt(null)
    reset.mutate(undefined, { onSuccess: () => setSucceededAt(Date.now()) })
  }

  return (
    <div className="flex flex-wrap items-center justify-end gap-3">
      {succeededAt !== null && (
        <p role="status" className="text-sm text-green-800">
          Demo palautettu alkutilaan.
        </p>
      )}
      {reset.isError && (
        <p role="alert" className="text-sm text-red-800">
          Demon nollaus epäonnistui. Yritä uudelleen.
        </p>
      )}
      <button
        type="button"
        onClick={() => setConfirmOpen(true)}
        disabled={reset.isPending}
        className="rounded-md bg-slate-800 px-3 py-1.5 text-sm font-medium text-white hover:bg-slate-700 disabled:opacity-50"
      >
        {reset.isPending ? 'Nollataan…' : 'Nollaa demo'}
      </button>
      <ConfirmDialog
        open={confirmOpen}
        title="Nollataanko demo?"
        message="Kaikki tehdyt muutokset katoavat, ja demo palautuu alkutilaan."
        confirmLabel="Nollaa demo"
        onConfirm={confirm}
        onCancel={() => setConfirmOpen(false)}
      />
    </div>
  )
}
