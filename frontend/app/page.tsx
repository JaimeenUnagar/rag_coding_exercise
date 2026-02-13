"use client";

import { useRef, useState } from "react";
import { streamQuery } from "@/lib/api";
import { DonePayload, StreamStatus } from "@/lib/types";
import ChatInput from "@/components/ChatInput";
import StreamingMessage from "@/components/StreamingMessage";
import { CreditCard } from "lucide-react";

interface Message {
  id: string;
  role: "user" | "assistant";
  text: string;
}

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [streamStatus, setStreamStatus] = useState<StreamStatus>("idle");
  const [streamingText, setStreamingText] = useState("");
  const abortRef = useRef<AbortController | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  function scrollToBottom() {
    setTimeout(() => bottomRef.current?.scrollIntoView({ behavior: "smooth" }), 50);
  }

  async function handleQuery(query: string) {
    const userMsg: Message = {
      id: crypto.randomUUID(),
      role: "user",
      text: query,
    };
    setMessages((prev) => [...prev, userMsg]);
    setStreamingText("");
    setStreamStatus("streaming");
    scrollToBottom();

    abortRef.current = new AbortController();
    let accumulated = "";

    await streamQuery(
      query,
      null,
      {
        onToken(token) {
          accumulated += token;
          setStreamingText(accumulated);
          scrollToBottom();
        },
        onDone(payload: DonePayload) {
          setMessages((prev) => [
            ...prev,
            {
              id: payload.query_id,
              role: "assistant",
              text: payload.answer,
            },
          ]);
          setStreamingText("");
          setStreamStatus("done");
          scrollToBottom();
        },
        onError(message) {
          setMessages((prev) => [
            ...prev,
            {
              id: crypto.randomUUID(),
              role: "assistant",
              text: `Sorry, something went wrong: ${message}`,
            },
          ]);
          setStreamingText("");
          setStreamStatus("error");
        },
      },
      abortRef.current.signal
    );
  }

  return (
    <div className="flex h-screen flex-col bg-gray-50">
      {/* Header */}
      <header className="flex flex-shrink-0 items-center gap-3 border-b border-gray-200 bg-white px-6 py-4">
        <CreditCard className="text-blue-600" size={20} />
        <h1 className="text-base font-semibold text-gray-900">Credit Card Assistant</h1>
      </header>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-8">
        <div className="mx-auto flex max-w-2xl flex-col gap-8">
          {messages.length === 0 && (
            <div className="mt-24 text-center text-gray-400">
              <CreditCard size={36} className="mx-auto mb-3 opacity-25" />
              <p className="text-sm font-medium">Ask anything about credit cards</p>
              <p className="mt-1 text-xs opacity-70">
                Annual fees · Rewards · APR · Benefits · Comparisons
              </p>
            </div>
          )}

          {messages.map((msg) =>
            msg.role === "user" ? (
              <div key={msg.id} className="flex justify-end">
                <div className="max-w-lg rounded-2xl rounded-br-sm bg-blue-600 px-4 py-2.5 text-sm text-white">
                  {msg.text}
                </div>
              </div>
            ) : (
              <div key={msg.id} className="flex justify-start">
                {msg.text === "__no_data__" ? (
                  <div className="max-w-2xl rounded-2xl rounded-bl-sm border border-gray-200 bg-gray-50 px-4 py-3 text-sm text-gray-400 italic">
                    No relevant information found for this query.
                  </div>
                ) : (
                  <div className="max-w-2xl rounded-2xl rounded-bl-sm border border-gray-200 bg-white px-5 py-4 shadow-sm">
                    <StreamingMessage text={msg.text} streaming={false} />
                  </div>
                )}
              </div>
            )
          )}

          {/* Live streaming bubble */}
          {streamStatus === "streaming" && streamingText && (
            <div className="flex justify-start">
              <div className="max-w-2xl rounded-2xl rounded-bl-sm border border-gray-200 bg-white px-4 py-3 shadow-sm">
                <StreamingMessage text={streamingText} streaming={true} />
              </div>
            </div>
          )}

          {/* Thinking dots */}
          {streamStatus === "streaming" && !streamingText && (
            <div className="flex justify-start">
              <div className="rounded-2xl rounded-bl-sm border border-gray-200 bg-white px-4 py-3 shadow-sm">
                <div className="flex h-4 items-center gap-1.5">
                  {[0, 1, 2].map((i) => (
                    <span
                      key={i}
                      className="h-1.5 w-1.5 animate-bounce rounded-full bg-gray-400"
                      style={{ animationDelay: `${i * 0.15}s` }}
                    />
                  ))}
                </div>
              </div>
            </div>
          )}

          <div ref={bottomRef} />
        </div>
      </div>

      {/* Input */}
      <div className="flex-shrink-0 border-t border-gray-200 bg-white px-4 py-4">
        <div className="mx-auto max-w-2xl">
          <ChatInput onSubmit={handleQuery} disabled={streamStatus === "streaming"} />
        </div>
      </div>
    </div>
  );
}
