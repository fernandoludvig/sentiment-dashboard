"use client";

export default function LiveIndicator({
  connected,
  processed,
}: {
  connected: boolean;
  processed: number;
}) {
  return (
    <div className="flex items-center gap-4">
      <span className="flex items-center gap-2 text-sm">
        <span className="relative flex h-2.5 w-2.5">
          {connected && (
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-green-400 opacity-75" />
          )}
          <span
            className={`relative inline-flex h-2.5 w-2.5 rounded-full ${
              connected ? "bg-green-400" : "bg-slate-500"
            }`}
          />
        </span>
        <span className={connected ? "text-green-400" : "text-slate-500"}>
          {connected ? "ao vivo" : "desconectado"}
        </span>
      </span>
      <span className="text-sm text-slate-400">
        <span className="font-semibold text-slate-100">{processed}</span> processados nesta sessão
      </span>
    </div>
  );
}
