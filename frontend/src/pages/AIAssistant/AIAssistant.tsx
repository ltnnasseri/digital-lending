/**
 * AI Lending Assistant page.
 * Supports both standard and streaming chat.
 * Shows message history with suggested prompts accessible at all times.
 */
import React, { useRef, useEffect, useState } from "react";
import { useChat } from "@/hooks/useChat";
import { Button } from "@/components/ui/Button";
import { cn, shortId } from "@/lib/utils";
import {
  Send,
  Bot,
  User,
  Trash2,
  StopCircle,
  MessageSquare,
  Zap,
  ChevronDown,
  ChevronUp,
} from "lucide-react";

const SUGGESTED_PROMPTS = [
  "What is the status of my loan application?",
  "How much can I afford to borrow on a $75,000 salary?",
  "What documents do I need for a personal loan?",
  "Why might a loan application be declined?",
  "What is a good debt-to-income ratio?",
  "How long does the approval process take?",
];

function ChatBubble({
  role,
  content,
  isStreaming,
}: {
  role: "user" | "assistant";
  content: string;
  isStreaming?: boolean;
}) {
  const isUser = role === "user";
  return (
    <div className={cn("flex gap-3", isUser && "flex-row-reverse")}>
      <div
        className={cn(
          "flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center",
          isUser ? "bg-primary text-primary-foreground" : "bg-muted"
        )}
      >
        {isUser ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
      </div>
      <div
        className={cn(
          "max-w-[75%] rounded-2xl px-4 py-2.5 text-sm",
          isUser
            ? "bg-primary text-primary-foreground rounded-tr-none"
            : "bg-muted text-foreground rounded-tl-none"
        )}
      >
        <p className="whitespace-pre-wrap">{content}</p>
        {isStreaming && (
          <span className="inline-block w-1.5 h-4 ml-0.5 bg-current animate-pulse rounded" />
        )}
      </div>
    </div>
  );
}

export function AIAssistant({ applicationId }: { applicationId?: string }) {
  const {
    messages,
    isLoading,
    streamingText,
    error,
    streamMessage,
    sendMessage,
    clearMessages,
    stopStreaming,
  } = useChat();

  const [input, setInput] = useState("");
  const [useStreaming, setUseStreaming] = useState(false); // default to standard mode for reliability
  const [showPrompts, setShowPrompts] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingText]);

  // After each response: auto-focus input and re-show suggested prompts
  useEffect(() => {
    if (!isLoading && messages.length > 0) {
      inputRef.current?.focus();
      setShowPrompts(true);
    }
  }, [isLoading]);

  async function handleSend() {
    if (!input.trim() || isLoading) return;
    const text = input.trim();
    setInput("");
    setShowPrompts(false);
    if (useStreaming) {
      await streamMessage(text);
    } else {
      await sendMessage(text, applicationId);
    }
    inputRef.current?.focus();
  }

  function handleKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  }

  function handlePromptClick(prompt: string) {
    setInput(prompt);
    setShowPrompts(false);
    inputRef.current?.focus();
  }

  const hasMessages = messages.length > 0 || !!streamingText;

  return (
    <div
      className="flex flex-col max-w-3xl mx-auto"
      style={{ height: "calc(100vh - 56px)" }} // 56px = mobile top header height; sidebar handles desktop
    >
      {/* ── Header ─────────────────────────────────────────────────────── */}
      <div className="flex items-center justify-between px-4 py-3 border-b shrink-0">
        <div className="flex items-center gap-2">
          <Bot className="w-5 h-5 text-primary" />
          <h2 className="font-semibold">LendIQ Assistant</h2>
          <span className="text-xs px-2 py-0.5 rounded-full bg-green-100 text-green-700">
            Online
          </span>
        </div>
        <div className="flex items-center gap-2">
          <button
            title={useStreaming ? "Streaming mode — click to switch to standard" : "Standard mode — click to enable streaming"}
            onClick={() => setUseStreaming((s) => !s)}
            className={cn(
              "flex items-center gap-1 text-xs px-2 py-1 rounded-full transition-colors",
              useStreaming
                ? "bg-primary/10 text-primary"
                : "bg-muted text-muted-foreground"
            )}
          >
            <Zap className="w-3 h-3" />
            {useStreaming ? "Streaming" : "Standard"}
          </button>
          {hasMessages && (
            <Button
              size="sm"
              variant="ghost"
              onClick={clearMessages}
              title="Clear conversation"
            >
              <Trash2 className="w-4 h-4" />
            </Button>
          )}
        </div>
      </div>

      {/* ── Messages area ──────────────────────────────────────────────── */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4 min-h-0">
        {!hasMessages ? (
          /* Welcome / initial prompt grid */
          <div className="text-center py-8">
            <MessageSquare className="w-12 h-12 text-muted-foreground/40 mx-auto mb-3" />
            <p className="text-sm text-muted-foreground mb-6">
              Ask me anything about your loan application, eligibility, or requirements.
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-left">
              {SUGGESTED_PROMPTS.map((prompt) => (
                <button
                  key={prompt}
                  onClick={() => handlePromptClick(prompt)}
                  className="text-xs p-2.5 rounded-lg border hover:bg-accent text-left transition-colors"
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <>
            {messages.map((msg) => (
              <ChatBubble key={msg.id} role={msg.role} content={msg.content} />
            ))}
            {streamingText && (
              <ChatBubble role="assistant" content={streamingText} isStreaming />
            )}
          </>
        )}

        {error && (
          <div className="text-center text-sm text-red-600 bg-red-50 rounded-lg px-4 py-2">
            {error}
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* ── Suggested prompts panel (shown after conversation starts) ──── */}
      {hasMessages && (
        <div className="border-t shrink-0">
          <button
            onClick={() => setShowPrompts((s) => !s)}
            className="w-full flex items-center justify-center gap-1 py-1.5 text-xs text-muted-foreground hover:text-foreground hover:bg-accent/50 transition-colors"
          >
            {showPrompts ? (
              <>
                <ChevronDown className="w-3 h-3" /> Hide suggestions
              </>
            ) : (
              <>
                <ChevronUp className="w-3 h-3" /> Show suggested questions
              </>
            )}
          </button>
          {showPrompts && (
            <div className="grid grid-cols-2 gap-1.5 px-4 pb-3">
              {SUGGESTED_PROMPTS.map((prompt) => (
                <button
                  key={prompt}
                  onClick={() => handlePromptClick(prompt)}
                  className="text-xs p-2 rounded-lg border hover:bg-accent text-left transition-colors leading-snug"
                >
                  {prompt}
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      {/* ── Input area ─────────────────────────────────────────────────── */}
      <div className="border-t px-4 py-3 shrink-0">
        <div className="flex gap-2 items-end">
          <textarea
            ref={inputRef}
            rows={1}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={isLoading ? "Waiting for response…" : "Ask the LendIQ assistant…"}
            disabled={isLoading && !useStreaming}
            className={cn(
              "flex-1 resize-none rounded-xl border border-input bg-transparent px-3 py-2 text-sm",
              "focus:outline-none focus:ring-1 focus:ring-ring",
              "max-h-32 overflow-y-auto",
              (isLoading && !useStreaming) && "opacity-60 cursor-not-allowed"
            )}
            style={{ minHeight: "40px" }}
          />
          {isLoading && useStreaming ? (
            <Button
              size="icon"
              variant="outline"
              onClick={stopStreaming}
              title="Stop streaming"
            >
              <StopCircle className="w-4 h-4" />
            </Button>
          ) : (
            <Button
              size="icon"
              onClick={handleSend}
              disabled={!input.trim() || isLoading}
              isLoading={isLoading && !useStreaming}
            >
              <Send className="w-4 h-4" />
            </Button>
          )}
        </div>
        <p className="text-xs text-muted-foreground mt-1.5 text-center">
          Enter to send · Shift+Enter for new line
          {useStreaming && " · Click ⏹ to stop"}
        </p>
      </div>
    </div>
  );
}
