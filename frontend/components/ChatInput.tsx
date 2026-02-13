"use client";

import { Send } from "lucide-react";
import { useRef, useState } from "react";
import clsx from "clsx";

const MAX_LENGTH = 500;

interface Props {
  onSubmit: (query: string) => void;
  disabled: boolean;
}

export default function ChatInput({ onSubmit, disabled }: Props) {
  const [value, setValue] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const remaining = MAX_LENGTH - value.length;

  function handleSubmit() {
    const trimmed = value.trim();
    if (!trimmed || disabled) return;
    onSubmit(trimmed);
    setValue("");
  }

  function handleKeyDown(e: React.KeyboardEvent) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  }

  return (
    <div className="border border-gray-200 rounded-xl bg-white shadow-sm p-3 flex flex-col gap-2">
      <textarea
        ref={textareaRef}
        value={value}
        onChange={(e) => setValue(e.target.value)}
        onKeyDown={handleKeyDown}
        disabled={disabled}
        placeholder="Ask about credit card benefits, fees, rewards..."
        maxLength={MAX_LENGTH}
        rows={3}
        className={clsx(
          "w-full resize-none text-sm outline-none text-gray-800 placeholder-gray-400",
          disabled && "opacity-50 cursor-not-allowed"
        )}
      />
      <div className="flex items-center justify-between">
        <span
          className={clsx(
            "text-xs",
            remaining < 50 ? "text-red-500" : "text-gray-400"
          )}
        >
          {remaining} characters left
        </span>
        <button
          onClick={handleSubmit}
          disabled={disabled || !value.trim()}
          className={clsx(
            "flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium transition-colors",
            disabled || !value.trim()
              ? "bg-gray-100 text-gray-400 cursor-not-allowed"
              : "bg-blue-600 text-white hover:bg-blue-700"
          )}
        >
          <Send size={14} />
          Send
        </button>
      </div>
    </div>
  );
}
