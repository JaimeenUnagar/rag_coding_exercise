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
    <div className="flex flex-col h-screen bg-gray-50">
      {/* Header */}
      <header className="flex-shrink-0 bg-white border-b border-gray-200 px-6 py-4 flex items-center gap-3">
        <CreditCard className="text-blue-600" size={20} />
        <h1 className="text-base font-semibold text-gray-900">Credit Card Assistant</h1>
      </header>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-8">
        <div className="max-w-2xl mx-auto flex flex-col gap-8">
          {messages.length === 0 && (
            <div className="text-center text-gray-400 mt-24">
              <CreditCard size={36} className="mx-auto mb-3 opacity-25" />
              <p className="text-sm font-medium">Ask anything about credit cards</p>
              <p className="text-xs mt-1 opacity-70">
                Annual fees · Rewards · APR · Benefits · Comparisons
              </p>
            </div>
          )}

          {messages.map((msg) =>
            msg.role === "user" ? (
              <div key={msg.id} className="flex justify-end">
                <div className="max-w-lg bg-blue-600 text-white text-sm rounded-2xl rounded-br-sm px-4 py-2.5">
                  {msg.text}
                </div>
              </div>
            ) : (
              <div key={msg.id} className="flex justify-start">
                {msg.text === "__no_data__" ? (
                  <div className="max-w-2xl bg-gray-50 border border-gray-200 rounded-2xl rounded-bl-sm px-4 py-3 text-sm text-gray-400 italic">
                    No relevant information found for this query.
                  </div>
                ) : (
                  <div className="max-w-2xl bg-white border border-gray-200 rounded-2xl rounded-bl-sm px-5 py-4 shadow-sm">
                    <StreamingMessage text={msg.text} streaming={false} />
                  </div>
                )}
              </div>
            )
          )}

          {/* Live streaming bubble */}
          {streamStatus === "streaming" && streamingText && (
            <div className="flex justify-start">
              <div className="max-w-2xl bg-white border border-gray-200 rounded-2xl rounded-bl-sm px-4 py-3 shadow-sm">
                <StreamingMessage text={streamingText} streaming={true} />
              </div>
            </div>
          )}

          {/* Thinking dots */}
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
      </div>

      {/* Input */}
      <div className="flex-shrink-0 border-t border-gray-200 bg-white px-4 py-4">
        <div className="max-w-2xl mx-auto">
          <ChatInput
            onSubmit={handleQuery}
            disabled={streamStatus === "streaming"}
          />
        </div>
      </div>
    </div>
  );
}
