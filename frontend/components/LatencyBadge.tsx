"use client";

import { LatencyMs } from "@/lib/types";

interface Props {
  latency: LatencyMs;
  chunkCount: number;
}

export default function LatencyBadge({ latency, chunkCount }: Props) {
  return (
    <div className="flex flex-wrap gap-2 text-xs text-gray-400">
      {latency.retrieval != null && (
        <span>retrieval {latency.retrieval}ms</span>
      )}
      {latency.rerank != null && <span>· rerank {latency.rerank}ms</span>}
      {latency.llm != null && <span>· llm {latency.llm}ms</span>}
      {latency.total != null && (
        <span className="font-medium text-gray-500">· total {latency.total}ms</span>
      )}
      <span>· {chunkCount} chunks used</span>
    </div>
  );
}
