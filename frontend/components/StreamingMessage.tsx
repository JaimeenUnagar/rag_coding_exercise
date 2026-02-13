"use client";

import clsx from "clsx";

interface Props {
  text: string;
  streaming: boolean;
}

export default function StreamingMessage({ text, streaming }: Props) {
  if (!text) return null;

  return (
    <div className="text-sm text-gray-800 leading-relaxed whitespace-pre-wrap">
      {text}
      {streaming && (
        <span className="inline-block w-1.5 h-4 ml-0.5 bg-blue-500 align-text-bottom animate-pulse" />
      )}
    </div>
  );
}
