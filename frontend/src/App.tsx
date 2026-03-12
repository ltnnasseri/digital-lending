/**
 * App — simple hash-router linking all pages.
 * In production, replace with react-router-dom.
 */
import React, { useEffect, useState } from "react";
import { useAuth } from "@/context/AuthContext";
import { LoanApplicationWizard } from "@/pages/LoanApplication/LoanApplicationWizard";
import { OfficerDashboard } from "@/pages/OfficerDashboard/OfficerDashboard";
import { MyApplications } from "@/pages/MyApplications/MyApplications";
import { AIAssistant } from "@/pages/AIAssistant/AIAssistant";
import { DocumentUpload } from "@/pages/DocumentUpload/DocumentUpload";
import { Button } from "@/components/ui/Button";
import { cn } from "@/lib/utils";
import {
  LayoutDashboard,
  PlusCircle,
  MessageSquare,
  FileUp,
  LogOut,
  Building2,
  Menu,
  X,
  ClipboardList,
} from "lucide-react";

/** Returns the default landing page for a given role. */
function defaultPathForRole(role: string): string {
  return role === "officer" || role === "admin" ? "#/dashboard" : "#/my-applications";
}

/** True if the current user's role is allowed to access the given path. */
function isRouteAllowed(path: string, role: string): boolean {
  if (path.startsWith("#/dashboard")) {
    return role === "officer" || role === "admin";
  }
  return true; // all other routes are accessible to any authenticated user
}

/** All known route prefixes — anything else falls back to role home. */
const KNOWN_ROUTES = ["#/dashboard", "#/my-applications", "#/apply", "#/assistant", "#/documents"];

function NavItem({
  href,
  label,
  icon,
  active,
}: {
  href: string;
  label: string;
  icon: React.ReactNode;
  active: boolean;
}) {
  return (
    <a
      href={href}
      className={cn(
        "flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium transition-colors",
        active ? "bg-primary/10 text-primary" : "text-muted-foreground hover:bg-accent hover:text-foreground"
      )}
    >
      {icon}
      {label}
    </a>
  );
}

function LoginPage() {
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const user = await login(email, password);
      // Redirect to the correct landing page based on the user's role
      window.location.hash = defaultPathForRole(user.role);
    } catch {
      setError("Invalid email or password.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-indigo-100 p-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="flex items-center justify-center gap-2 mb-2">
            <Building2 className="w-8 h-8 text-primary" />
            <h1 className="text-2xl font-bold">LendIQ</h1>
          </div>
          <p className="text-muted-foreground text-sm">AI-Powered Digital Lending Platform</p>
        </div>
        <form
          onSubmit={handleSubmit}
          className="bg-white rounded-2xl shadow-lg p-8 space-y-4"
        >
          <h2 className="text-xl font-semibold">Sign In</h2>
          {error && (
            <p className="text-sm text-red-600 bg-red-50 rounded-lg px-3 py-2">{error}</p>
          )}
          <div className="space-y-1">
            <label className="text-sm font-medium">Email</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full h-9 rounded-md border border-input px-3 py-1 text-sm"
              placeholder="you@example.com"
              required
            />
          </div>
          <div className="space-y-1">
            <label className="text-sm font-medium">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full h-9 rounded-md border border-input px-3 py-1 text-sm"
              placeholder="••••••••"
              required
            />
          </div>
          <Button type="submit" className="w-full" isLoading={loading}>
            Sign In
          </Button>
          <p className="text-xs text-center text-muted-foreground">
            Demo: applicant@demo.com / officer@demo.com · password: Demo@1234
          </p>
        </form>
      </div>
    </div>
  );
}

function AppShell({ children, currentPath }: { children: React.ReactNode; currentPath: string }) {
  const { user, logout } = useAuth();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const isOfficer = user?.role === "officer" || user?.role === "admin";

  const navItems = [
    // Officer/Admin: full application queue with approve/decline
    ...(isOfficer
      ? [{ href: "#/dashboard", label: "Dashboard", icon: <LayoutDashboard className="w-4 h-4" /> }]
      : []),
    // Applicant: view their own submitted applications
    ...(!isOfficer
      ? [{ href: "#/my-applications", label: "My Applications", icon: <ClipboardList className="w-4 h-4" /> }]
      : []),
    { href: "#/apply", label: "Apply for Loan", icon: <PlusCircle className="w-4 h-4" /> },
    { href: "#/assistant", label: "AI Assistant", icon: <MessageSquare className="w-4 h-4" /> },
    { href: "#/documents", label: "Documents", icon: <FileUp className="w-4 h-4" /> },
  ];

  return (
    <div className="min-h-screen flex flex-col">
      {/* ── Mobile top header ─────────────────────────────────────────── */}
      <header className="md:hidden flex items-center justify-between px-4 py-3 border-b bg-card sticky top-0 z-30">
        <a href={defaultPathForRole(user?.role ?? "applicant")} className="flex items-center gap-2">
          <Building2 className="w-5 h-5 text-primary" />
          <span className="font-bold">LendIQ</span>
        </a>
        <button
          onClick={() => setMobileMenuOpen((o) => !o)}
          className="p-1 rounded-md hover:bg-accent"
          aria-label="Toggle menu"
        >
          {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </header>

      {/* ── Mobile slide-down menu ──────────────────────────────────────── */}
      {mobileMenuOpen && (
        <div className="md:hidden border-b bg-card shadow-sm z-20">
          <nav className="px-4 py-2 space-y-1">
            {navItems.map((item) => (
              <a
                key={item.href}
                href={item.href}
                onClick={() => setMobileMenuOpen(false)}
                className={cn(
                  "flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium transition-colors",
                  currentPath === item.href
                    ? "bg-primary/10 text-primary"
                    : "text-muted-foreground hover:bg-accent"
                )}
              >
                {item.icon}
                {item.label}
              </a>
            ))}
            <div className="border-t pt-2 mt-1">
              <p className="px-3 py-1 text-xs text-muted-foreground">{user?.full_name} · {user?.role}</p>
              <button
                onClick={logout}
                className="flex items-center gap-2 px-3 py-2 w-full rounded-lg text-sm text-muted-foreground hover:bg-accent"
              >
                <LogOut className="w-4 h-4" /> Sign Out
              </button>
            </div>
          </nav>
        </div>
      )}

      <div className="flex flex-1 min-h-0">
        {/* ── Desktop sidebar ────────────────────────────────────────────── */}
        <aside className="w-56 border-r bg-card hidden md:flex flex-col p-4 sticky top-0 h-screen">
          <a href={defaultPathForRole(user?.role ?? "applicant")} className="flex items-center gap-2 mb-8 px-1">
            <Building2 className="w-6 h-6 text-primary" />
            <span className="font-bold text-lg">LendIQ</span>
          </a>
          <nav className="space-y-1 flex-1">
            {navItems.map((item) => (
              <NavItem
                key={item.href}
                href={item.href}
                label={item.label}
                icon={item.icon}
                active={currentPath.startsWith(item.href)}
              />
            ))}
          </nav>
          <div className="border-t pt-3 mt-3">
            <div className="px-3 py-1 mb-2">
              <p className="text-sm font-medium truncate">{user?.full_name}</p>
              <p className="text-xs text-muted-foreground capitalize">{user?.role}</p>
            </div>
            <Button variant="ghost" size="sm" className="w-full justify-start gap-2" onClick={logout}>
              <LogOut className="w-4 h-4" /> Sign Out
            </Button>
          </div>
        </aside>

        {/* ── Main content ───────────────────────────────────────────────── */}
        <main className="flex-1 overflow-auto pb-16 md:pb-0">{children}</main>
      </div>

      {/* ── Mobile bottom navigation bar ───────────────────────────────── */}
      <nav className="md:hidden fixed bottom-0 left-0 right-0 bg-card border-t z-30 flex">
        {navItems.map((item) => (
          <a
            key={item.href}
            href={item.href}
            className={cn(
              "flex-1 flex flex-col items-center gap-0.5 py-2 text-xs font-medium transition-colors",
              currentPath.startsWith(item.href)
                ? "text-primary"
                : "text-muted-foreground hover:text-foreground"
            )}
          >
            {item.icon}
            {item.label.split(" ")[0]}
          </a>
        ))}
      </nav>
    </div>
  );
}

export function App() {
  const { isAuthenticated, isLoading, user } = useAuth();
  const [path, setPath] = useState(window.location.hash || "#/apply");

  useEffect(() => {
    const handleHashChange = () => setPath(window.location.hash || "#/apply");
    window.addEventListener("hashchange", handleHashChange);
    return () => window.removeEventListener("hashchange", handleHashChange);
  }, []);

  // After auth resolves, enforce role-based route guard
  useEffect(() => {
    if (!isLoading && isAuthenticated && user) {
      if (!isRouteAllowed(path, user.role)) {
        // Applicant tried to access a restricted route → redirect to their home
        window.location.hash = defaultPathForRole(user.role);
      }
    }
  }, [isLoading, isAuthenticated, user, path]);

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
      </div>
    );
  }

  if (!isAuthenticated) return <LoginPage />;

  const appId = new URLSearchParams(path.replace(/^#[^?]*/, "")).get("app") ?? "demo-app-id";
  const isOfficer = user?.role === "officer" || user?.role === "admin";

  return (
    <AppShell currentPath={path}>
      {/* Officer-only: full application queue with approve/decline */}
      {path.startsWith("#/dashboard") && isOfficer && <OfficerDashboard />}

      {/* Applicant-only: their own applications dashboard */}
      {path.startsWith("#/my-applications") && <MyApplications />}

      {/* All roles: submit a new loan application */}
      {path.startsWith("#/apply") && <LoanApplicationWizard />}

      {/* All roles: AI lending assistant */}
      {path.startsWith("#/assistant") && <AIAssistant applicationId={appId} />}

      {/* All roles: document upload & extraction */}
      {path.startsWith("#/documents") && <DocumentUpload applicationId={appId} />}

      {/* Fallback: unknown route → role-appropriate home */}
      {!KNOWN_ROUTES.some((p) => path.startsWith(p)) && (
        isOfficer ? <OfficerDashboard /> : <MyApplications />
      )}
    </AppShell>
  );
}
