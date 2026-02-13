"use client";

import { useEffect, useRef, useState } from "react";
import { streamQuery, fetchCards } from "@/lib/api";
import { CardMetadata, Citation, DonePayload, LatencyMs, StreamStatus } from "@/lib/types";
import ChatInput from "@/components/ChatInput";
import StreamingMessage from "@/components/StreamingMessage";
import CitationList from "@/components/CitationList";
import CardFilter from "@/components/CardFilter";
import LatencyBadge from "@/components/LatencyBadge";
import { CreditCard } from "lucide-react";

interface Message {
  id: string;
  role: "user" | "assistant";
  text: string;
  citations: Citation[];
  latency: LatencyMs | null;
  chunkCount: number;
}

export default function Home() {
  const [cards, setCards] = useState<CardMetadata[]>([]);
  const [selectedCardIds, setSelectedCardIds] = useState<string[]>([]);
  const [selectedIssuers, setSelectedIssuers] = useState<string[]>([]);
  const [messages, setMessages] = useState<Message[]>([]);
  const [streamStatus, setStreamStatus] = useState<StreamStatus>("idle");
  const [streamingText, setStreamingText] = useState("");
  const abortRef = useRef<AbortController | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fetchCards()
      .then(setCards)
      .catch(() => {});
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingText]);

  function toggleCard(id: string) {
    setSelectedCardIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  }

  function toggleIssuer(issuer: string) {
    setSelectedIssuers((prev) =>
      prev.includes(issuer) ? prev.filter((x) => x !== issuer) : [...prev, issuer]
    );
  }

  function clearFilters() {
    setSelectedCardIds([]);
    setSelectedIssuers([]);
  }

  async function handleQuery(query: string) {
    const userMsg: Message = {
      id: crypto.randomUUID(),
      role: "user",
      text: query,
      citations: [],
      latency: null,
      chunkCount: 0,
    };
    setMessages((prev) => [...prev, userMsg]);
    setStreamingText("");
    setStreamStatus("streaming");

    abortRef.current = new AbortController();

    const filters =
      selectedCardIds.length > 0 || selectedIssuers.length > 0
        ? {
            card_ids: selectedCardIds,
            issuers: selectedIssuers,
            categories: [],
            is_comparison: false,
          }
        : null;

    let accumulated = "";

    await streamQuery(
      query,
      filters,
      {
        onToken(token) {
          accumulated += token;
          setStreamingText(accumulated);
        },
        onDone(payload: DonePayload) {
          const assistantMsg: Message = {
            id: payload.query_id,
            role: "assistant",
            text: payload.answer,
            citations: payload.citations,
            latency: payload.latency_ms,
            chunkCount: payload.retrieved_chunks,
          };
          setMessages((prev) => [...prev, assistantMsg]);
          setStreamingText("");
          setStreamStatus("done");
        },
        onError(message) {
          const errMsg: Message = {
            id: crypto.randomUUID(),
            role: "assistant",
            text: `Error: ${message}`,
            citations: [],
            latency: null,
            chunkCount: 0,
          };
          setMessages((prev) => [...prev, errMsg]);
          setStreamingText("");
          setStreamStatus("error");
        },
      },
      abortRef.current.signal
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      <header className="bg-white border-b border-gray-200 px-6 py-4 flex items-center gap-3">
        <CreditCard className="text-blue-600" size={22} />
        <h1 className="text-lg font-semibold text-gray-900">
          Credit Card Assistant
        </h1>
        <span className="text-xs text-gray-400 ml-auto">
          {cards.length} cards indexed
        </span>
      </header>

      <div className="flex flex-1 overflow-hidden max-w-7xl mx-auto w-full px-6 py-6 gap-6">
        <CardFilter
          cards={cards}
          selectedCardIds={selectedCardIds}
          selectedIssuers={selectedIssuers}
          onCardToggle={toggleCard}
          onIssuerToggle={toggleIssuer}
          onClear={clearFilters}
        />

        <main className="flex-1 flex flex-col gap-4 min-h-0">
          <div className="flex-1 overflow-y-auto flex flex-col gap-4 pr-1">
            {messages.length === 0 && (
              <div className="flex-1 flex items-center justify-center">
                <div className="text-center text-gray-400">
                  <CreditCard size={40} className="mx-auto mb-3 opacity-30" />
                  <p className="text-sm">
                    Ask about annual fees, rewards, APR, benefits, and more.
                  </p>
                  <p className="text-xs mt-1">
                    All answers are grounded in curated card documents.
                  </p>
                </div>
              </div>
            )}

            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
              >
                {msg.role === "user" ? (
                  <div className="max-w-lg bg-blue-600 text-white text-sm rounded-2xl rounded-br-sm px-4 py-2.5">
                    {msg.text}
                  </div>
                ) : (
                  <div className="max-w-2xl bg-white border border-gray-200 rounded-2xl rounded-bl-sm px-4 py-3 shadow-sm">
                    <StreamingMessage text={msg.text} streaming={false} />
                    <CitationList citations={msg.citations} />
                    {msg.latency && (
                      <div className="mt-3 pt-3 border-t border-gray-100">
                        <LatencyBadge
                          latency={msg.latency}
                          chunkCount={msg.chunkCount}
                        />
                      </div>
                    )}
                  </div>
                )}
              </div>
            ))}

            {streamStatus === "streaming" && streamingText && (
              <div className="flex justify-start">
                <div className="max-w-2xl bg-white border border-gray-200 rounded-2xl rounded-bl-sm px-4 py-3 shadow-sm">
                  <StreamingMessage text={streamingText} streaming={true} />
                </div>
              </div>
            )}

            {streamStatus === "streaming" && !streamingText && (
              <div className="flex justify-start">
                <div className="bg-white border border-gray-200 rounded-2xl rounded-bl-sm px-4 py-3 shadow-sm">
                  <div className="flex gap-1.5 items-center h-4">
                    {[0, 1, 2].map((i) => (
                      <span
                        key={i}
                        className="w-1.5 h-1.5 rounded-full bg-gray-400 animate-bounce"
                        style={{ animationDelay: `${i * 0.15}s` }}
                      />
                    ))}
                  </div>
                </div>
              </div>
            )}

            <div ref={bottomRef} />
          </div>

          <ChatInput
            onSubmit={handleQuery}
            disabled={streamStatus === "streaming"}
          />
        </main>
      </div>
    </div>
  );
}
