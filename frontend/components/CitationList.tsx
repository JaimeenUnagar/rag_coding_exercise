"use client";

import { ExternalLink } from "lucide-react";
import { Citation } from "@/lib/types";

interface Props {
  citations: Citation[];
}

export default function CitationList({ citations }: Props) {
  if (!citations.length) return null;

  return (
    <div className="mt-4">
      <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
        Sources
      </p>
      <ol className="flex flex-col gap-2">
        {citations.map((c) => (
          <li key={c.chunk_id} className="flex gap-2 text-xs">
            <span className="flex-shrink-0 w-5 h-5 rounded-full bg-blue-100 text-blue-700 font-semibold flex items-center justify-center">
              {c.number}
            </span>
            <div className="flex flex-col gap-0.5">
              <span className="font-medium text-gray-800">{c.card_name}</span>
              {c.section && (
                <span className="text-gray-500">{c.section}</span>
              )}
              <span className="text-gray-400 italic">{c.source_document}</span>
              {c.source_url && (
                <a
                  href={c.source_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center gap-1 text-blue-500 hover:underline w-fit"
                >
                  View source <ExternalLink size={10} />
                </a>
              )}
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}
