import { SharedButton } from "@/shared/components/SharedButton";
import { appConfig } from "@/config/app.config";

export default function App() {
  return (
    <main className="mx-auto flex min-h-screen w-full max-w-3xl flex-col items-start justify-center gap-4 p-8">
      <h1 className="text-2xl font-semibold">{appConfig.appName}</h1>
      <p className="text-muted-foreground">
        Base setup complete. Backend health:{" "}
        <span className="font-mono">{appConfig.apiBaseUrl}/health</span>
      </p>
      <SharedButton disabled>Features land in Phase 1</SharedButton>
    </main>
  );
}
