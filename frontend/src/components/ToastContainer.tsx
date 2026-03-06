import { useUiStore } from "../store/uiStore";

const CloseIcon = () => (
  <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
  </svg>
);

const SuccessIcon = () => (
  <svg className="h-5 w-5 text-emerald-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
  </svg>
);

const ErrorIcon = () => (
  <svg className="h-5 w-5 text-red-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
  </svg>
);

const InfoIcon = () => (
  <svg className="h-5 w-5 text-primary-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
  </svg>
);

export default function ToastContainer() {
  const toasts = useUiStore((state) => state.toasts);
  const removeToast = useUiStore((state) => state.removeToast);

  return (
    <div className="pointer-events-none fixed right-4 top-4 z-50 flex w-full max-w-sm flex-col gap-2">
      {toasts.map((toast, idx) => (
        <div
          key={toast.id}
          className={`pointer-events-auto flex items-start gap-3 rounded-xl border p-4 shadow-2xl backdrop-blur-sm animate-slideIn ${
            toast.type === "error"
              ? "border-red-500/30 bg-dark-800/95 text-red-200"
              : toast.type === "success"
              ? "border-emerald-500/30 bg-dark-800/95 text-emerald-200"
              : "border-primary-500/30 bg-dark-800/95 text-slate-200"
          }`}
          style={{ animationDelay: `${idx * 50}ms` }}
        >
          {/* Icon */}
          <div className="shrink-0">
            {toast.type === "success" && <SuccessIcon />}
            {toast.type === "error" && <ErrorIcon />}
            {toast.type === "info" && <InfoIcon />}
          </div>
          
          {/* Message */}
          <p className="flex-1 text-sm">{toast.message}</p>
          
          {/* Close button */}
          <button
            type="button"
            className="shrink-0 rounded-lg p-1 text-slate-400 transition hover:bg-dark-700 hover:text-white"
            onClick={() => removeToast(toast.id)}
          >
            <CloseIcon />
          </button>
        </div>
      ))}
    </div>
  );
}
