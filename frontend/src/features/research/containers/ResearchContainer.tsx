import { ResearchView } from "@/features/research/components/ResearchView";
import { useResearch } from "@/features/research/hooks/useResearch";

export function ResearchContainer() {
  const state = useResearch();
  return <ResearchView {...state} />;
}
