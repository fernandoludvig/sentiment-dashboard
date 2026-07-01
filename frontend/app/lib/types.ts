export type Sentiment = "positivo" | "neutro" | "negativo";

export interface Post {
  id: string;
  title: string;
  author: string;
  score: number;
  num_comments: number;
  url: string;
  permalink: string;
  created_utc: number;
  sentiment: Sentiment;
  sentiment_score: number;
  processed_at: string;
}

export interface Stats {
  total: number;
  avg_sentiment_score: number;
  by_sentiment: { positivo: number; neutro: number; negativo: number };
}

export type WSMessage =
  | {
      type: "snapshot";
      posts: Post[];
      stats: Stats;
      threshold: number;
      recent_avg: number;
      alert_active: boolean;
    }
  | {
      type: "new_posts";
      posts: Post[];
      recent_avg: number;
      alert: boolean;
    };
