import { useEffect, useState } from "react";

interface LoaderProps {
  subtitle?: string;
}

export default function Loader({ subtitle }: LoaderProps) {
  const title = "SupportSense AI";
  const tagline = "Customer Support Copilot";
  const [visibleTitle, setVisibleTitle] = useState("");
  const [visibleTagline, setVisibleTagline] = useState("");
  const [showTagline, setShowTagline] = useState(false);
  const [fadeIn, setFadeIn] = useState(false);

  useEffect(() => {
    // Trigger fade in immediately
    setFadeIn(true);
    
    // Type out the title
    let i = 0;
    const titleTimer = setInterval(() => {
      i += 1;
      setVisibleTitle(title.slice(0, i));
      if (i >= title.length) {
        clearInterval(titleTimer);
        setShowTagline(true);
      }
    }, 50);

    return () => clearInterval(titleTimer);
  }, []);

  useEffect(() => {
    if (!showTagline) return;
    
    // Type out the tagline
    let j = 0;
    const taglineTimer = setInterval(() => {
      j += 1;
      setVisibleTagline(tagline.slice(0, j));
      if (j >= tagline.length) {
        clearInterval(taglineTimer);
      }
    }, 40);

    return () => clearInterval(taglineTimer);
  }, [showTagline]);

  return (
    <div className={`relative flex min-h-screen items-center justify-center overflow-hidden bg-dark-900 px-6 transition-opacity duration-700 ${fadeIn ? "opacity-100" : "opacity-0"}`}>
      {/* Animated gradient orbs */}
      <div className="absolute -left-32 -top-32 h-96 w-96 rounded-full bg-primary-600/20 blur-3xl animate-gradientPulse" />
      <div className="absolute -bottom-32 -right-32 h-96 w-96 rounded-full bg-primary-500/15 blur-3xl animate-gradientPulse" style={{ animationDelay: "1.5s" }} />
      <div className="absolute left-1/2 top-1/4 h-64 w-64 -translate-x-1/2 rounded-full bg-accent-500/10 blur-3xl animate-gradientPulse" style={{ animationDelay: "0.75s" }} />

      {/* Main content card */}
      <div className={`relative z-10 w-full max-w-lg transform transition-all duration-700 ${fadeIn ? "translate-y-0 opacity-100" : "translate-y-8 opacity-0"}`}>
        <div className="rounded-3xl border border-white/10 bg-white/5 p-10 text-center shadow-2xl backdrop-blur-xl">
          {/* Animated spinner */}
          <div className="relative mx-auto mb-8 h-16 w-16">
            {/* Outer ring */}
            <div className="absolute inset-0 rounded-full border-2 border-primary-500/20" />
            {/* Spinning gradient ring */}
            <div className="absolute inset-0 animate-spin rounded-full border-2 border-transparent border-t-primary-500" style={{ animationDuration: "1s" }} />
            {/* Inner glow */}
            <div className="absolute inset-2 rounded-full bg-primary-500/10 animate-pulseSoft" />
            {/* Center dot */}
            <div className="absolute inset-0 flex items-center justify-center">
              <div className="h-2 w-2 rounded-full bg-primary-500 shadow-glow" />
            </div>
          </div>

          {/* Title with typing effect */}
          <h1 className="font-display text-3xl font-bold tracking-tight text-white md:text-4xl">
            {visibleTitle}
            {visibleTitle.length < title.length && (
              <span className="animate-pulseSoft text-primary-400">|</span>
            )}
          </h1>

          {/* Tagline with typing effect */}
          <div className="mt-2 h-8">
            {showTagline && (
              <p className="font-display text-lg text-primary-400/90">
                {visibleTagline}
                {visibleTagline.length < tagline.length && (
                  <span className="animate-pulseSoft">|</span>
                )}
              </p>
            )}
          </div>

          {/* Status text */}
          <div className="mt-8 flex items-center justify-center gap-2">
            <div className="flex gap-1">
              <span className="h-1.5 w-1.5 rounded-full bg-primary-400 typing-dot" />
              <span className="h-1.5 w-1.5 rounded-full bg-primary-400 typing-dot" />
              <span className="h-1.5 w-1.5 rounded-full bg-primary-400 typing-dot" />
            </div>
            <p className="text-sm text-slate-400">{subtitle || "Initializing..."}</p>
          </div>

          {/* Progress bar */}
          <div className="mt-6 h-1 overflow-hidden rounded-full bg-white/5">
            <div className="h-full w-1/3 animate-pulse rounded-full bg-gradient-to-r from-primary-600 to-primary-400" style={{ animation: "slideProgress 2s ease-in-out infinite" }} />
          </div>
        </div>

        {/* Branding footer */}
        <p className="mt-6 text-center text-xs text-slate-500">
          Powered by AI • Built for exceptional support
        </p>
      </div>

      {/* Add keyframes for progress bar */}
      <style>{`
        @keyframes slideProgress {
          0% { transform: translateX(-100%); width: 30%; }
          50% { transform: translateX(100%); width: 60%; }
          100% { transform: translateX(300%); width: 30%; }
        }
      `}</style>
    </div>
  );
}
