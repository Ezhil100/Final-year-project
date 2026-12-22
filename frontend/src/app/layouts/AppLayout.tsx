import type { ReactNode } from "react";
import {
  FlaskConical,
  FolderOpen,
  LayoutDashboard,
  MessagesSquare,
} from "lucide-react";

export type PageId = "dashboard" | "files" | "assistant" | "research";

interface AppLayoutProps {
  currentPage: PageId;
  backendOk: boolean | null;
  onNavigate: (page: PageId) => void;
  children: ReactNode;
}

const NAV_ITEMS: Array<{ id: PageId; label: string; icon: typeof LayoutDashboard }> = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { id: "files", label: "Files", icon: FolderOpen },
  { id: "assistant", label: "AI Assistant", icon: MessagesSquare },
  { id: "research", label: "Research", icon: FlaskConical },
];

/** Application shell: sidebar navigation + content area. Presentation only. */
export function AppLayout({ currentPage, backendOk, onNavigate, children }: AppLayoutProps) {
  return (
    <div className="flex min-h-screen w-full flex-col bg-muted/40 md:flex-row">
      <aside className="flex w-full shrink-0 flex-col gap-6 border-r bg-background p-5 md:w-64">
        <div>
          <p className="text-base font-semibold leading-tight">
            Evidence-Aware
            <br />
            File Manager
          </p>
          <p className="mt-1 text-xs text-muted-foreground">
            Adaptive retrieval with calibrated decision control
          </p>
        </div>
        <nav className="flex gap-1 md:flex-col" aria-label="Primary">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = item.id === currentPage;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onNavigate(item.id)}
                aria-current={active ? "page" : undefined}
                className={`flex items-center gap-2 rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                  active
                    ? "bg-primary text-primary-foreground"
                    : "text-muted-foreground hover:bg-muted hover:text-foreground"
                }`}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </button>
            );
          })}
        </nav>
        <div className="mt-auto hidden items-center gap-2 text-xs text-muted-foreground md:flex">
          <span
            className={`h-2 w-2 rounded-full ${
              backendOk === null
                ? "bg-muted-foreground"
                : backendOk
                  ? "bg-emerald-500"
                  : "bg-destructive"
            }`}
          />
          {backendOk === null
            ? "Checking backend…"
            : backendOk
              ? "Backend connected"
              : "Backend unreachable"}
        </div>
      </aside>
      <div className="min-w-0 flex-1">{children}</div>
    </div>
  );
}
