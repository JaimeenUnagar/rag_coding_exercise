"use client";

import { CardMetadata } from "@/lib/types";
import clsx from "clsx";

interface Props {
  cards: CardMetadata[];
  selectedCardIds: string[];
  selectedIssuers: string[];
  onCardToggle: (cardId: string) => void;
  onIssuerToggle: (issuer: string) => void;
  onClear: () => void;
}

export default function CardFilter({
  cards,
  selectedCardIds,
  selectedIssuers,
  onCardToggle,
  onIssuerToggle,
  onClear,
}: Props) {
  const issuers = Array.from(new Set(cards.map((c) => c.issuer))).sort();
  const hasFilters = selectedCardIds.length > 0 || selectedIssuers.length > 0;

  return (
    <aside className="w-64 flex-shrink-0 flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-gray-700">Filters</h2>
        {hasFilters && (
          <button
            onClick={onClear}
            className="text-xs text-blue-500 hover:underline"
          >
            Clear all
          </button>
        )}
      </div>

      <div>
        <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1.5">
          Issuer
        </p>
        <div className="flex flex-col gap-1">
          {issuers.map((issuer) => (
            <label key={issuer} className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={selectedIssuers.includes(issuer)}
                onChange={() => onIssuerToggle(issuer)}
                className="rounded border-gray-300 text-blue-600"
              />
              <span className="text-sm text-gray-700">{issuer}</span>
            </label>
          ))}
        </div>
      </div>

      <div>
        <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1.5">
          Cards
        </p>
        <div className="flex flex-col gap-1 max-h-96 overflow-y-auto pr-1">
          {cards.map((card) => (
            <label key={card.card_id} className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={selectedCardIds.includes(card.card_id)}
                onChange={() => onCardToggle(card.card_id)}
                className="rounded border-gray-300 text-blue-600"
              />
              <span className={clsx(
                "text-sm",
                selectedIssuers.length > 0 && !selectedIssuers.includes(card.issuer)
                  ? "text-gray-300"
                  : "text-gray-700"
              )}>
                {card.card_name}
              </span>
            </label>
          ))}
        </div>
      </div>
    </aside>
  );
}
