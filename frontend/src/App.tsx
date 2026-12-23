import React, { useEffect, useState } from "react";
import { AuthProvider } from "./context/AuthContext";
import { Layout } from "./components/Layout";
import { AuthModal } from "./components/AuthModal";
import { Dashboard } from "./pages/Dashboard";
import { NumberIntelligence } from "./pages/NumberIntelligence";
import { ReportSpam } from "./pages/ReportSpam";
import { CallHistory } from "./pages/CallHistory";
import { PatternAnalysis } from "./pages/PatternAnalysis";
import { CommunityDatabase } from "./pages/CommunityDatabase";
import { ComplaintGenerator } from "./pages/ComplaintGenerator";
import { Settings } from "./pages/Settings";
import { AboutProject } from "./pages/AboutProject";
import type { NavSection } from "./types";

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

const AppShell: React.FC = () => {
  const [activeSection, setActiveSection] = useState<NavSection>("dashboard");
  const [lookupQuery, setLookupQuery] = useState("");
  const [complaintNumber, setComplaintNumber] = useState("");
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [isOffline, setIsOffline] = useState(!navigator.onLine);
  const [installPrompt, setInstallPrompt] = useState<BeforeInstallPromptEvent | null>(null);

  useEffect(() => {
    const onOnline = () => setIsOffline(false);
    const onOffline = () => setIsOffline(true);
    const onBeforeInstall = (e: Event) => {
      e.preventDefault();
      setInstallPrompt(e as BeforeInstallPromptEvent);
    };

    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);
    window.addEventListener("beforeinstallprompt", onBeforeInstall);

    return () => {
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
      window.removeEventListener("beforeinstallprompt", onBeforeInstall);
    };
  }, []);

  const handleInstallPwa = async () => {
    if (!installPrompt) return;
    await installPrompt.prompt();
    await installPrompt.userChoice;
    setInstallPrompt(null);
  };

  const handleLookupNumber = (num: string) => {
    setLookupQuery(num);
    setActiveSection("intelligence");
  };

  const handleStartComplaint = (num: string) => {
    setComplaintNumber(num);
    setActiveSection("complaints");
  };

  return (
    <>
      <Layout
        activeSection={activeSection}
        onNavigate={setActiveSection}
        onOpenAuth={() => setAuthModalOpen(true)}
        isOffline={isOffline}
        canInstallPwa={Boolean(installPrompt)}
        onInstallPwa={handleInstallPwa}
      >
        {activeSection === "dashboard" && (
          <Dashboard
            onLookupNumber={handleLookupNumber}
            onNavigate={setActiveSection}
            onOpenAuth={() => setAuthModalOpen(true)}
          />
        )}
        {activeSection === "intelligence" && (
          <NumberIntelligence initialQuery={lookupQuery} onStartComplaint={handleStartComplaint} />
        )}
        {activeSection === "report" && <ReportSpam onLookupNumber={handleLookupNumber} />}
        {activeSection === "history" && (
          <CallHistory
            onOpenAuth={() => setAuthModalOpen(true)}
            onStartComplaint={handleStartComplaint}
          />
        )}
        {activeSection === "patterns" && <PatternAnalysis onLookupNumber={handleLookupNumber} />}
        {activeSection === "community" && <CommunityDatabase onLookupNumber={handleLookupNumber} />}
        {activeSection === "complaints" && <ComplaintGenerator initialNumber={complaintNumber} />}
        {activeSection === "settings" && (
          <Settings
            onOpenAuth={() => setAuthModalOpen(true)}
            canInstallPwa={Boolean(installPrompt)}
            onInstallPwa={handleInstallPwa}
          />
        )}
        {activeSection === "about" && <AboutProject />}
      </Layout>

      <AuthModal open={authModalOpen} onClose={() => setAuthModalOpen(false)} />
    </>
  );
};

export const App: React.FC = () => (
  <AuthProvider>
    <AppShell />
  </AuthProvider>
);

export default App;
