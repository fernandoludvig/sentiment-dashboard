import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      keyframes: {
        "pulse-once": {
          "0%": { backgroundColor: "rgba(56,189,248,0.18)" },
          "100%": { backgroundColor: "rgba(15,23,42,0.5)" },
        },
      },
      animation: {
        "pulse-once": "pulse-once 2.5s ease-out",
      },
    },
  },
  plugins: [],
};
export default config;
