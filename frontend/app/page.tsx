"use client";

import { useEffect, useRef, useState } from "react";

import AlertToast from "@/app/components/AlertToast";
import LiveIndicator from "@/app/components/LiveIndicator";
import PostList from "@/app/components/PostList";
import SentimentChart, { type ChartPoint } from "@/app/components/SentimentChart";
import type { Post, Stats, WSMessage } from "@/app/lib/types";

const WS_URL = process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000/ws";
const MAX_POSTS = 60;
const MAX_POINTS = 120;

function nowLabel(): string {
  return new Date().toLocaleTimeString("pt-BR", { hour12: false });
}

function round(n: number): number {
  return Math.round(n * 1000) / 1000;
}

function dedup(posts: Post[]): Post[] {
  const seen = new Set<string>();
  const out: Post[] = [];
  for (const p of posts) {
    if (!seen.has(p.id)) {
      seen.add(p.id);
      out.push(p);
    }
  }
  return out;
}

export default function Home() {
  const [posts, setPosts] = useState<Post[]>([]);
  const [stats, setStats] = useState<Stats | null>(null);
  const [points, setPoints] = useState<ChartPoint[]>([]);
  const [connected, setConnected] = useState(false);
  const [processed, setProcessed] = useState(0);
  const [newIds, setNewIds] = useState<Set<string>>(new Set());
  const [showAlert, setShowAlert] = useState(false);
  const [recentAvg, setRecentAvg] = useState<number | null>(null);
  const [threshold, setThreshold] = useState<number | null>(null);

  // Média corrente calculada incrementalmente (soma/contagem).
  const sumRef = useRef(0);
  const countRef = useRef(0);
  // Timer do toast de alerta (para não sobrepor / spammar).
  const alertTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    let closedByUs = false;
    let ws: WebSocket | null = null;
    let reconnect: ReturnType<typeof setTimeout> | null = null;

    // Mostra o toast de alerta por 5s; um novo disparo reinicia a contagem.
    function triggerAlert() {
      setShowAlert(true);
      if (alertTimer.current) clearTimeout(alertTimer.current);
      alertTimer.current = setTimeout(() => setShowAlert(false), 5000);
    }

    function connect() {
      ws = new WebSocket(WS_URL);

      ws.onopen = () => setConnected(true);

      ws.onclose = () => {
        setConnected(false);
        if (!closedByUs) reconnect = setTimeout(connect, 2000);
      };

      ws.onerror = () => ws?.close();

      ws.onmessage = (ev) => {
        const msg: WSMessage = JSON.parse(ev.data);

        if (msg.type === "snapshot") {
          setPosts(dedup(msg.posts).slice(0, MAX_POSTS));
          setStats(msg.stats);
          sumRef.current = msg.stats.avg_sentiment_score * msg.stats.total;
          countRef.current = msg.stats.total;
          setPoints([{ t: nowLabel(), v: round(msg.stats.avg_sentiment_score) }]);
          setThreshold(msg.threshold);
          setRecentAvg(msg.recent_avg);
          if (msg.alert_active) triggerAlert();
          return;
        }

        if (msg.type === "new_posts" && msg.posts.length > 0) {
          setPosts((prev) => dedup([...msg.posts, ...prev]).slice(0, MAX_POSTS));
          setProcessed((n) => n + msg.posts.length);

          // Atualiza a média corrente e o gráfico.
          for (const p of msg.posts) {
            sumRef.current += p.sentiment_score;
            countRef.current += 1;
          }
          const avg = countRef.current ? sumRef.current / countRef.current : 0;
          setPoints((prev) =>
            [...prev, { t: nowLabel(), v: round(avg) }].slice(-MAX_POINTS),
          );

          // Atualiza as estatísticas agregadas localmente.
          setStats((prev) => {
            const by = {
              positivo: prev?.by_sentiment.positivo ?? 0,
              neutro: prev?.by_sentiment.neutro ?? 0,
              negativo: prev?.by_sentiment.negativo ?? 0,
            };
            for (const p of msg.posts) by[p.sentiment] += 1;
            return {
              total: countRef.current,
              avg_sentiment_score: round(avg),
              by_sentiment: by,
            };
          });

          // Estado do alerta vindo do backend.
          setRecentAvg(msg.recent_avg);
          if (msg.alert) triggerAlert();

          // Destaque temporário dos posts recém-chegados.
          const ids = new Set(msg.posts.map((p) => p.id));
          setNewIds(ids);
          setTimeout(() => setNewIds(new Set()), 2500);
        }
      };
    }

    connect();

    return () => {
      closedByUs = true;
      if (reconnect) clearTimeout(reconnect);
      ws?.close();
    };
  }, []);

  const avg = stats?.avg_sentiment_score ?? 0;
  const avgColor =
    avg > 0.15 ? "text-green-400" : avg < -0.15 ? "text-red-400" : "text-slate-300";

  return (
    <main className="mx-auto max-w-5xl px-4 py-8">
      <AlertToast visible={showAlert} recentAvg={recentAvg} threshold={threshold} />

      {/* Cabeçalho */}
      <header className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Sentiment Dashboard</h1>
          <p className="text-sm text-slate-400">
            Análise de sentimento do Hacker News em tempo real
          </p>
        </div>
        <LiveIndicator connected={connected} processed={processed} />
      </header>

      {/* Cartões de estatística */}
      <section className="mb-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
        <StatCard label="Total processados" value={stats?.total ?? 0} />
        <StatCard
          label="Sentimento médio"
          value={avg.toFixed(3)}
          valueClass={avgColor}
        />
        <StatCard
          label="Positivos"
          value={stats?.by_sentiment.positivo ?? 0}
          valueClass="text-green-400"
        />
        <StatCard
          label="Negativos"
          value={stats?.by_sentiment.negativo ?? 0}
          valueClass="text-red-400"
        />
      </section>

      {/* Gráfico */}
      <section className="mb-6 rounded-xl border border-slate-800 bg-slate-900/40 p-4">
        <h2 className="mb-3 text-sm font-semibold text-slate-300">
          Sentimento médio ao longo do tempo
        </h2>
        <SentimentChart points={points} />
      </section>

      {/* Lista de posts */}
      <section className="rounded-xl border border-slate-800 bg-slate-900/40 p-4">
        <h2 className="mb-3 text-sm font-semibold text-slate-300">Posts recentes</h2>
        <PostList posts={posts} newIds={newIds} />
      </section>
    </main>
  );
}

function StatCard({
  label,
  value,
  valueClass = "text-slate-100",
}: {
  label: string;
  value: string | number;
  valueClass?: string;
}) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-4">
      <div className="text-xs uppercase tracking-wide text-slate-500">{label}</div>
      <div className={`mt-1 text-2xl font-bold ${valueClass}`}>{value}</div>
    </div>
  );
}
