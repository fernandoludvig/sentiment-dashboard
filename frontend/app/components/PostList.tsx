"use client";

import type { Post, Sentiment } from "@/app/lib/types";

const BADGE: Record<Sentiment, string> = {
  positivo: "bg-green-500/15 text-green-400 border border-green-500/30",
  neutro: "bg-slate-500/15 text-slate-300 border border-slate-500/30",
  negativo: "bg-red-500/15 text-red-400 border border-red-500/30",
};

// O backend envia o sentimento em português; traduzimos só para exibição.
const LABEL: Record<Sentiment, string> = {
  positivo: "positive",
  neutro: "neutral",
  negativo: "negative",
};

function timeAgo(createdUtc: number): string {
  const secs = Math.max(0, Math.floor(Date.now() / 1000 - createdUtc));
  if (secs < 60) return `${secs}s ago`;
  const mins = Math.floor(secs / 60);
  if (mins < 60) return `${mins}min ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs}h ago`;
  return `${Math.floor(hrs / 24)}d ago`;
}

function PostRow({ post, isNew }: { post: Post; isNew: boolean }) {
  return (
    <li
      className={`rounded-lg border border-slate-800 bg-slate-900/50 p-3 transition-colors ${
        isNew ? "animate-pulse-once ring-1 ring-sky-500/40" : ""
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <a
          href={post.url}
          target="_blank"
          rel="noopener noreferrer"
          className="line-clamp-2 text-sm font-medium text-slate-100 hover:text-sky-400"
        >
          {post.title}
        </a>
        <span
          className={`shrink-0 rounded-full px-2 py-0.5 text-xs font-semibold ${BADGE[post.sentiment]}`}
        >
          {LABEL[post.sentiment]} {post.sentiment_score >= 0 ? "+" : ""}
          {post.sentiment_score.toFixed(2)}
        </span>
      </div>
      <div className="mt-1 flex items-center gap-3 text-xs text-slate-500">
        <span>by {post.author}</span>
        <span>▲ {post.score}</span>
        <span>💬 {post.num_comments}</span>
        <span>{timeAgo(post.created_utc)}</span>
      </div>
    </li>
  );
}

export default function PostList({
  posts,
  newIds,
}: {
  posts: Post[];
  newIds: Set<string>;
}) {
  if (posts.length === 0) {
    return (
      <p className="py-8 text-center text-sm text-slate-500">
        No posts yet. Stories will appear here once the backend classifies them.
      </p>
    );
  }
  return (
    <ul className="flex flex-col gap-2">
      {posts.map((p) => (
        <PostRow key={p.id} post={p} isNew={newIds.has(p.id)} />
      ))}
    </ul>
  );
}
