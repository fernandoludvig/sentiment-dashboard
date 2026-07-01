"use client";

export default function AlertToast({
  visible,
  recentAvg,
  threshold,
}: {
  visible: boolean;
  recentAvg: number | null;
  threshold: number | null;
}) {
  if (!visible) return null;
  return (
    <div className="fixed inset-x-0 top-4 z-50 flex justify-center px-4">
      <div className="flex items-center gap-3 rounded-lg border border-red-500/40 bg-red-950/90 px-4 py-3 text-sm text-red-100 shadow-lg backdrop-blur">
        <span className="text-lg">⚠️</span>
        <div>
          <div className="font-semibold">Sentimento em queda</div>
          <div className="text-xs text-red-300">
            Média recente {recentAvg !== null ? recentAvg.toFixed(3) : "—"}
            {threshold !== null ? ` (abaixo do limite ${threshold})` : ""}
          </div>
        </div>
      </div>
    </div>
  );
}
