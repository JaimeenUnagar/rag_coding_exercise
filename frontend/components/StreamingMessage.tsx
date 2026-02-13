"use client";

import ReactMarkdown from "react-markdown";

interface Props {
  text: string;
  streaming: boolean;
}

function stripCitations(text: string): string {
  return text.replace(/\[\d+\](\[\d+\])*/g, "").replace(/ {2,}/g, " ").trim();
}

export default function StreamingMessage({ text, streaming }: Props) {
  if (!text) return null;

  const display = stripCitations(text);

  return (
    <div className="md-answer">
      <ReactMarkdown>{display}</ReactMarkdown>
      {streaming && (
        <span className="inline-block w-1.5 h-4 ml-0.5 bg-blue-500 align-text-bottom animate-pulse" />
      )}
    </div>
  );
}
