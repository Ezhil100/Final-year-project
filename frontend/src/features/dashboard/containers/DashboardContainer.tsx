import type { PageId } from "@/app/layouts/AppLayout";
import { DashboardView } from "@/features/dashboard/components/DashboardView";
import { useDashboard } from "@/features/dashboard/hooks/useDashboard";

export function DashboardContainer({ onNavigate }: { onNavigate: (page: PageId) => void }) {
  const state = useDashboard();
  return <DashboardView {...state} onNavigate={onNavigate} />;
}
