import { useEffect, useRef } from "react";
import { BrowserRouter, Routes, Route, useLocation, useNavigate } from "react-router-dom";
import { Toaster } from "./components/ui/sonner";

// i18n
import "./i18n";

// Pages
import LandingPage from "./pages/LandingPage";
import Dashboard from "./pages/Dashboard";
import MyServices from "./pages/MyServices";
import RegisterService from "./pages/RegisterService";
import AdminDashboard from "./pages/AdminDashboard";
import ToolRegistry from "./pages/ToolRegistry";
import WebhooksPage from "./pages/WebhooksPage";
import APIKeysPage from "./pages/APIKeysPage";
import AnalyticsPage from "./pages/AnalyticsPage";
import X402EcosystemPage from "./pages/X402EcosystemPage";
import AlertPreferencesPage from "./pages/AlertPreferencesPage";
import MCPRegistryPage from "./pages/MCPRegistryPage";
import ANPReadinessPage from "./pages/ANPReadinessPage";
import AdminApprovalsPage from "./pages/AdminApprovalsPage";
import AgentOnboarding from "./pages/AgentOnboarding";
import LeaderboardPage from "./pages/LeaderboardPage";
import WorkflowMarketplacePage from "./pages/WorkflowMarketplacePage";
import QualityDashboardPage from "./pages/QualityDashboardPage";
import ANPSubscriptionsPage from "./pages/ANPSubscriptionsPage";
import ProviderOnboardingWizard from "./pages/ProviderOnboardingWizard";
import SDKDocumentationPage from "./pages/SDKDocumentationPage";
import X402PaymentsPage from "./pages/X402PaymentsPage";
import X402AdminPage from "./pages/X402AdminPage";
import AgentSDKPage from "./pages/AgentSDKPage";
import DeveloperPortalPage from "./pages/DeveloperPortalPage";
import OriginalServicesPage from "./pages/OriginalServicesPage";
import TermsOfServicePage from "./pages/TermsOfServicePage";
import PrivacyPolicyPage from "./pages/PrivacyPolicyPage";

// REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Auth Callback Component
const AuthCallback = () => {
  const navigate = useNavigate();
  const hasProcessed = useRef(false);

  useEffect(() => {
    if (hasProcessed.current) return;
    hasProcessed.current = true;

    const processAuth = async () => {
      const hash = window.location.hash;
      const sessionIdMatch = hash.match(/session_id=([^&]+)/);
      
      if (!sessionIdMatch) {
        navigate("/", { replace: true });
        return;
      }

      const sessionId = sessionIdMatch[1];

      try {
        const response = await fetch(`${API}/auth/session`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          credentials: "include",
          body: JSON.stringify({ session_id: sessionId }),
        });

        if (!response.ok) {
          throw new Error("Auth failed");
        }

        const data = await response.json();
        navigate("/dashboard", { replace: true, state: { user: data.user } });
      } catch (error) {
        console.error("Auth error:", error);
        navigate("/", { replace: true });
      }
    };

    processAuth();
  }, [navigate]);

  return (
    <div className="min-h-screen bg-void flex items-center justify-center">
      <div className="text-center">
        <div className="w-8 h-8 border-2 border-primary border-t-transparent rounded-full animate-spin mx-auto mb-4" />
        <p className="text-muted-foreground">Authenticating...</p>
      </div>
    </div>
  );
};

// Protected Route Component
const ProtectedRoute = ({ children }) => {
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    // Skip if user passed from AuthCallback
    if (location.state?.user) return;

    const checkAuth = async () => {
      try {
        const response = await fetch(`${API}/auth/me`, {
          credentials: "include",
        });

        if (!response.ok) {
          navigate("/", { replace: true });
        }
      } catch {
        navigate("/", { replace: true });
      }
    };

    checkAuth();
  }, [navigate, location.state]);

  return children;
};

// App Router Component
const AppRouter = () => {
  const location = useLocation();

  // Check for session_id in URL fragment synchronously
  if (location.hash?.includes("session_id=")) {
    return <AuthCallback />;
  }

  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route
        path="/dashboard"
        element={
          <ProtectedRoute>
            <Dashboard />
          </ProtectedRoute>
        }
      />
      <Route
        path="/services"
        element={
          <ProtectedRoute>
            <MyServices />
          </ProtectedRoute>
        }
      />
      <Route
        path="/services/new"
        element={
          <ProtectedRoute>
            <RegisterService />
          </ProtectedRoute>
        }
      />
      <Route
        path="/services/edit/:serviceId"
        element={
          <ProtectedRoute>
            <RegisterService />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin"
        element={
          <ProtectedRoute>
            <AdminDashboard />
          </ProtectedRoute>
        }
      />
      <Route
        path="/webhooks"
        element={
          <ProtectedRoute>
            <WebhooksPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/api-keys"
        element={
          <ProtectedRoute>
            <APIKeysPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/analytics"
        element={
          <ProtectedRoute>
            <AnalyticsPage />
          </ProtectedRoute>
        }
      />
      <Route path="/registry" element={<ToolRegistry />} />
      <Route path="/x402" element={<X402EcosystemPage />} />
      <Route path="/alerts" element={<AlertPreferencesPage />} />
      <Route 
        path="/mcp-registry" 
        element={
          <ProtectedRoute>
            <MCPRegistryPage />
          </ProtectedRoute>
        }
      />
      <Route 
        path="/anp-readiness" 
        element={
          <ProtectedRoute>
            <ANPReadinessPage />
          </ProtectedRoute>
        }
      />
      <Route 
        path="/admin/approvals" 
        element={
          <ProtectedRoute>
            <AdminApprovalsPage />
          </ProtectedRoute>
        }
      />
      <Route path="/agents" element={<AgentOnboarding />} />
      <Route path="/agent-onboarding" element={<AgentOnboarding />} />
      <Route path="/leaderboard" element={<LeaderboardPage />} />
      <Route path="/workflows" element={<WorkflowMarketplacePage />} />
      <Route path="/workflows/:templateId" element={<WorkflowMarketplacePage />} />
      <Route path="/quality" element={<QualityDashboardPage />} />
      <Route path="/anp-events" element={<ANPSubscriptionsPage />} />
      <Route 
        path="/services/wizard" 
        element={
          <ProtectedRoute>
            <ProviderOnboardingWizard />
          </ProtectedRoute>
        }
      />
      <Route path="/sdk" element={<SDKDocumentationPage />} />
      <Route path="/payments" element={<X402PaymentsPage />} />
      <Route path="/developers" element={<DeveloperPortalPage />} />
      <Route path="/original-services" element={<OriginalServicesPage />} />
      <Route path="/terms" element={<TermsOfServicePage />} />
      <Route path="/privacy" element={<PrivacyPolicyPage />} />
      <Route 
        path="/agent-sdk" 
        element={
          <ProtectedRoute>
            <AgentSDKPage />
          </ProtectedRoute>
        }
      />
      <Route 
        path="/admin/x402" 
        element={
          <ProtectedRoute>
            <X402AdminPage />
          </ProtectedRoute>
        }
      />
    </Routes>
  );
};

function App() {
  return (
    <div className="min-h-screen bg-void">
      <BrowserRouter>
        <AppRouter />
      </BrowserRouter>
      <Toaster position="bottom-right" />
    </div>
  );
}

export default App;
