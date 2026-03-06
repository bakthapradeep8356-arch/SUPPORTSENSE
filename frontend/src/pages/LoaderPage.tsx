import { useEffect, useState, useRef } from "react";
import { useNavigate } from "react-router-dom";
import Loader from "../components/Loader";
import { api } from "../api/endpoints";
import { useAuthStore } from "../store/authStore";

export default function LoaderPage() {
  const navigate = useNavigate();
  const hydrate = useAuthStore((state) => state.hydrate);
  const [subtitle, setSubtitle] = useState("Initializing services...");
  const hasRun = useRef(false);

  useEffect(() => {
    // Prevent double execution in strict mode
    if (hasRun.current) return;
    hasRun.current = true;

    const run = async () => {
      // Minimum display time for loader (1.5s for good UX)
      const minDisplayTime = 1500;
      const startTime = Date.now();

      try {
        // Step 1: Health check
        setSubtitle("Checking backend services...");
        await api.healthCheck();
        
        // Step 2: Backend is healthy
        setSubtitle("Backend connected successfully");
        await new Promise((r) => setTimeout(r, 400));
        
        // Step 3: Restore auth state
        setSubtitle("Restoring your session...");
        await hydrate();
        
        // Step 4: Determine destination
        const token = useAuthStore.getState().token;
        setSubtitle(token ? "Welcome back!" : "Preparing login...");
        
        // Ensure minimum display time for smooth animation
        const elapsed = Date.now() - startTime;
        const remaining = Math.max(0, minDisplayTime - elapsed);
        
        await new Promise((r) => setTimeout(r, remaining + 300));
        
        // Navigate to appropriate page
        navigate(token ? "/chat" : "/login", { replace: true });
        
      } catch (error) {
        console.error("Loader error:", error);
        setSubtitle("Unable to connect to backend. Retrying...");
        
        // Retry after 2 seconds
        await new Promise((r) => setTimeout(r, 2000));
        
        // Try one more time
        try {
          await api.healthCheck();
          setSubtitle("Connected! Loading...");
          await hydrate();
          const token = useAuthStore.getState().token;
          await new Promise((r) => setTimeout(r, 500));
          navigate(token ? "/chat" : "/login", { replace: true });
        } catch {
          setSubtitle("Backend service unavailable. Please try again later.");
        }
      }
    };

    void run();
  }, [hydrate, navigate]);

  return <Loader subtitle={subtitle} />;
}
