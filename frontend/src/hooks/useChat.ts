import { useState, useCallback, useRef } from "react";
import { chatApi } from "@/lib/api";
import type { ChatMessage } from "@/types";
import { shortId } from "@/lib/utils";

export function useChat(initialSessionId?: string) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [sessionId, setSessionId] = useState<string | undefined>(initialSessionId);
  const [isLoading, setIsLoading] = useState(false);
  const [streamingText, setStreamingText] = useState("");
  const [error, setError] = useState<string | null>(null);

  // useRef so guard checks in callbacks always read the CURRENT value,
  // not a stale snapshot captured at render time.
  const isLoadingRef = useRef(false);
  const abortRef = useRef<() => void>(() => {});
  const sessionIdRef = useRef<string | undefined>(initialSessionId);

  function setLoadingState(value: boolean) {
    isLoadingRef.current = value;
    setIsLoading(value);
  }

  function updateSessionId(id: string) {
    sessionIdRef.current = id;
    setSessionId(id);
  }

  // ── Core API call (no loading guard — callers manage that) ─────────────
  async function _callApi(text: string, appId?: string): Promise<void> {
    try {
      const response = await chatApi.send(text, sessionIdRef.current, appId);
      updateSessionId(response.session_id);
      setMessages((prev) => [
        ...prev,
        {
          id: response.message_id,
          role: "assistant" as const,
          content: response.response,
          timestamp: new Date(),
        },
      ]);
      setError(null);
    } catch (err: unknown) {
      const raw = (err as { response?: { data?: { detail?: unknown } } })
        ?.response?.data?.detail;
      const msg =
        typeof raw === "object"
          ? (raw as { detail?: string })?.detail ?? "Request failed."
          : typeof raw === "string"
          ? raw
          : "Failed to send message.";
      setError(msg);
    }
  }

  // ── sendMessage (standard, non-streaming) ──────────────────────────────
  const sendMessage = useCallback(async (text: string, applicationId?: string) => {
    if (!text.trim() || isLoadingRef.current) return;

    setMessages((prev) => [
      ...prev,
      { id: shortId(), role: "user" as const, content: text, timestamp: new Date() },
    ]);
    setLoadingState(true);
    setError(null);

    await _callApi(text, applicationId);
    setLoadingState(false);
  }, []); // stable — uses refs instead of state in deps

  // ── streamMessage (SSE streaming) ──────────────────────────────────────
  const streamMessage = useCallback(async (text: string) => {
    if (!text.trim() || isLoadingRef.current) return;

    setMessages((prev) => [
      ...prev,
      { id: shortId(), role: "user" as const, content: text, timestamp: new Date() },
    ]);
    setLoadingState(true);
    setStreamingText("");
    setError(null);

    let fullText = "";
    let doneReceived = false;
    const url = chatApi.streamUrl(text, sessionIdRef.current);
    const controller = new AbortController();
    abortRef.current = () => controller.abort();

    try {
      const res = await fetch(url, {
        headers: {
          Authorization: `Bearer ${localStorage.getItem("access_token") ?? ""}`,
        },
        signal: controller.signal,
      });

      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`);
      }

      const reader = res.body?.getReader();
      const decoder = new TextDecoder();

      if (reader) {
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          const chunk = decoder.decode(value, { stream: true });
          for (const line of chunk.split("\n")) {
            if (!line.startsWith("data: ")) continue;
            try {
              const event = JSON.parse(line.slice(6));

              if (event.type === "session") {
                updateSessionId(event.session_id);
              }

              if (event.type === "token") {
                fullText += event.text;
                setStreamingText(fullText);
              }

              if (event.type === "error") {
                setError(event.message ?? "An error occurred.");
              }

              if (event.type === "done" && !doneReceived) {
                doneReceived = true;
                // Commit the completed message and clear streaming display
                // immediately — don't wait for the HTTP stream to close.
                if (fullText) {
                  setMessages((prev) => [
                    ...prev,
                    {
                      id: shortId(),
                      role: "assistant" as const,
                      content: fullText,
                      timestamp: new Date(),
                    },
                  ]);
                }
                setStreamingText("");
                setLoadingState(false); // ← unblock input NOW
              }
            } catch {
              // ignore malformed SSE lines
            }
          }
        }
      }
    } catch (err: unknown) {
      const name = (err as { name?: string }).name;
      if (name === "AbortError") {
        // User stopped streaming — commit whatever arrived
        if (fullText) {
          setMessages((prev) => [
            ...prev,
            {
              id: shortId(),
              role: "assistant" as const,
              content: fullText,
              timestamp: new Date(),
            },
          ]);
        }
      } else {
        // Streaming failed — fall back to standard API call
        setError(null);
        await _callApi(text);
      }
    } finally {
      setStreamingText("");
      // Only clear loading here if `done` event was never received
      // (prevents double-clear on the normal path).
      if (!doneReceived) {
        setLoadingState(false);
      }
    }
  }, []); // stable — uses refs

  const clearMessages = useCallback(() => {
    setMessages([]);
    sessionIdRef.current = undefined;
    setSessionId(undefined);
    setError(null);
  }, []);

  const stopStreaming = useCallback(() => {
    abortRef.current();
  }, []);

  return {
    messages,
    sessionId,
    isLoading,
    streamingText,
    error,
    sendMessage,
    streamMessage,
    clearMessages,
    stopStreaming,
  };
}
