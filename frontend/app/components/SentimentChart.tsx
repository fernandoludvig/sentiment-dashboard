"use client";

import {
  CategoryScale,
  Chart as ChartJS,
  Filler,
  LineElement,
  LinearScale,
  PointElement,
  Tooltip,
  type ChartOptions,
} from "chart.js";
import { Line } from "react-chartjs-2";

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Filler,
  Tooltip,
);

export interface ChartPoint {
  t: string; // rótulo de tempo (HH:MM:SS)
  v: number; // sentimento médio
}

const options: ChartOptions<"line"> = {
  responsive: true,
  maintainAspectRatio: false,
  animation: { duration: 400 },
  interaction: { intersect: false, mode: "index" },
  scales: {
    y: {
      min: -1,
      max: 1,
      ticks: { color: "rgb(148 163 184)", stepSize: 0.5 },
      grid: { color: "rgba(148,163,184,0.12)" },
    },
    x: {
      ticks: { color: "rgb(148 163 184)", maxRotation: 0, autoSkip: true, maxTicksLimit: 8 },
      grid: { display: false },
    },
  },
  plugins: {
    tooltip: {
      callbacks: {
        label: (ctx) => ` average sentiment: ${Number(ctx.parsed.y).toFixed(3)}`,
      },
    },
  },
};

export default function SentimentChart({ points }: { points: ChartPoint[] }) {
  const data = {
    labels: points.map((p) => p.t),
    datasets: [
      {
        label: "Average sentiment",
        data: points.map((p) => p.v),
        borderColor: "rgb(56 189 248)",
        backgroundColor: "rgba(56,189,248,0.15)",
        borderWidth: 2,
        fill: true,
        tension: 0.35,
        pointRadius: 2,
        pointHoverRadius: 4,
      },
    ],
  };

  return (
    <div className="h-72">
      {points.length === 0 ? (
        <div className="flex h-full items-center justify-center text-sm text-slate-500">
          Waiting for data...
        </div>
      ) : (
        <Line data={data} options={options} />
      )}
    </div>
  );
}
