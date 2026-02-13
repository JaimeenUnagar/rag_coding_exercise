"use client";

import ReactMarkdown from "react-markdown";

interface Props {
  text: string;
  streaming: boolean;
}

function stripCitations(text: string): string {
  return text
    .replace(/\[\d+\](\[\d+\])*/g, "")
    .replace(/ {2,}/g, " ")
    .trim();
}

export default function StreamingMessage({ text, streaming }: Props) {
  if (!text) return null;

  const display = stripCitations(text);

  return (
    <div className="md-answer">
      <ReactMarkdown>{display}</ReactMarkdown>
      {streaming && (
        <span className="ml-0.5 inline-block h-4 w-1.5 animate-pulse bg-blue-500 align-text-bottom" />
      )}
    </div>
  );
}
