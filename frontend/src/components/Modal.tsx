import { useEffect, useRef, type ReactNode } from 'react'

type ModalProps = {
  open: boolean
  // Id of the element that names the dialog, usually its heading.
  labelledBy: string
  onCancel: () => void
  children: ReactNode
  // Tailwind max-width class of the dialog.
  widthClass?: string
}

// App modal built on the native <dialog> (decision P-020). The browser traps focus and turns
// Esc into a `cancel` event. Esc and a click on the backdrop call `onCancel`; the caller owns
// the open state.
export function Modal({ open, labelledBy, onCancel, children, widthClass = 'max-w-md' }: ModalProps) {
  const dialogRef = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const dialog = dialogRef.current
    if (!dialog) return
    if (open && !dialog.open) {
      dialog.showModal()
    } else if (!open && dialog.open) {
      dialog.close()
    }
  }, [open])

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby={labelledBy}
      onCancel={(event) => {
        // Keep the dialog's open state in React's hands.
        event.preventDefault()
        onCancel()
      }}
      onClick={(event) => {
        // A click on the backdrop targets the <dialog> itself, not its content.
        if (event.target === event.currentTarget) onCancel()
      }}
      className={`m-auto w-full ${widthClass} rounded-lg p-0 shadow-xl backdrop:bg-slate-900/40`}
    >
      {children}
    </dialog>
  )
}
