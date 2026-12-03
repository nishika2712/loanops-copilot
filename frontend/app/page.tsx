"use client";

import {
  MessageSquare,
  Plus,
  ChartBar,
  Settings,
  Sparkles,
  Send,
  FileText,
  ShieldCheck,
} from "lucide-react";
import { useState } from "react";

type AskResponse = {
  question: string;
  abstain: boolean;
  answer: string;
  sources: string[];
  latency_ms: number;
  model: string;
};

type Message = {
  role: "user" | "assistant";
  content: string;
  sources?: string[];
  abstain?: boolean;
  latency_ms?: number;
  model?: string;
};

export default function Home() {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  async function handleSend() {
    const trimmedQuestion = question.trim();

    if (!trimmedQuestion || isLoading) {
      return;
    }

    // Display the user's question immediately
    setMessages((previousMessages) => [
      ...previousMessages,
      {
        role: "user",
        content: trimmedQuestion,
      },
    ]);

    setQuestion("");
    setIsLoading(true);

    try {
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL}/ask`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            question: trimmedQuestion,
          }),
        }
      );

      if (!response.ok) {
        throw new Error(`API request failed: ${response.status}`);
      }

      const data: AskResponse = await response.json();

      // Display the AI response
      setMessages((previousMessages) => [
        ...previousMessages,
        {
          role: "assistant",
          content: data.abstain
            ? "I couldn't find sufficient information in the available policy documents."
            : data.answer,
          sources: data.sources,
          abstain: data.abstain,
          latency_ms: data.latency_ms,
          model: data.model,
        },
      ]);
    } catch (error) {
      console.error("Error communicating with LoanOps API:", error);

      setMessages((previousMessages) => [
        ...previousMessages,
        {
          role: "assistant",
          content: "Something went wrong while processing your question. Please try again.",
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  }
  return (
    <main className="flex min-h-screen bg-slate-50">

      {/* Sidebar */}
      <aside className="hidden w-64 flex-col bg-slate-900 p-5 text-white md:flex">

        <div className="mb-10 flex items-center gap-3">
          <ShieldCheck className="h-7 w-7 text-blue-400" />
          <h1 className="text-xl font-bold">
            LoanOps Copilot
          </h1>
        </div>

        <button className="mb-8 flex items-center gap-3 rounded-lg bg-slate-800 px-4 py-3 text-sm hover:bg-slate-700">
          <Plus size={18} />
          New Chat
        </button>

        <p className="mb-4 text-xs font-semibold uppercase tracking-wider text-slate-400">
          Workspace
        </p>

        <nav className="space-y-2">
          <div className="flex items-center gap-3 rounded-lg bg-blue-600 px-4 py-3 text-sm">
            <MessageSquare size={18} />
            Chat
          </div>

          <div className="flex items-center gap-3 rounded-lg px-4 py-3 text-sm text-slate-300 hover:bg-slate-800">
            <ChartBar size={18} />
            Evaluation
          </div>

          <div className="flex items-center gap-3 rounded-lg px-4 py-3 text-sm text-slate-300 hover:bg-slate-800">
            <FileText size={18} />
            Policy Documents
          </div>
        </nav>

        <div className="mt-auto border-t border-slate-700 pt-5">
          <div className="flex items-center gap-3 text-sm text-slate-300">
            <Settings size={18} />
            Settings
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <section className="flex min-w-0 flex-1 flex-col">

        {/* Header */}
        <header className="flex h-16 items-center justify-between border-b bg-white px-6">
          <div>
            <h2 className="font-semibold text-slate-800">
              Loan Policy Assistant
            </h2>
            <p className="text-xs text-slate-500">
              AI-powered policy intelligence
            </p>
          </div>

          <div className="flex items-center gap-2 rounded-full bg-green-50 px-3 py-1.5 text-xs font-medium text-green-700">
            <span className="h-2 w-2 rounded-full bg-green-500" />
            System Online
          </div>
        </header>

        {/* Chat Area */}
        <div className="flex flex-1 flex-col items-center justify-center px-6 py-12">
          {messages.length > 0 ? (
            <div className="w-full max-w-3xl space-y-4">
              {messages.map((message, index) => (
                <div
                  key={index}
                  className={`max-w-[80%] rounded-2xl px-5 py-3 ${
                    message.role === "user"
                      ? "ml-auto bg-blue-600 text-white"
                      : "mr-auto border bg-white text-slate-800 shadow-sm"
                  }`}
                >
                  <p>{message.content}</p>

                  {message.role === "assistant" && (
                    <div className="mt-3 space-y-2">
                      {message.abstain && (
                        <p className="text-xs font-medium text-amber-700">
                          Insufficient policy evidence
                        </p>
                      )}

                      {message.sources && message.sources.length > 0 && (
                        <div className="border-t pt-2">
                          <p className="mb-1 text-xs font-semibold text-slate-500">
                            Sources
                          </p>

                          {message.sources.map((source, sourceIndex) => (
                            <p
                              key={sourceIndex}
                              className="flex items-center gap-2 text-xs text-blue-600"
                            >
                              <FileText size={14} />
                              {source}
                            </p>
                          ))}
                        </div>
                      )}

                      {message.latency_ms !== undefined && (
                        <p className="text-xs text-slate-400">
                          {(message.latency_ms / 1000).toFixed(2)}s
                          {" · "}
                          {message.model}
                        </p>
                      )}
                    </div>
                  )}
                </div>
              ))}
              {isLoading && (
                <div className="mr-auto rounded-2xl border bg-white px-5 py-3 text-sm text-slate-500 shadow-sm">
                  <span className="animate-pulse">
                    LoanOps Copilot is thinking...
                  </span>
                </div>
              )}
            </div>
          ) : (

          <div className="flex flex-col items-center">
          <div className="mb-5 rounded-2xl bg-blue-100 p-4">
            <Sparkles className="h-8 w-8 text-blue-600" />
          </div>

          <h1 className="text-3xl font-bold text-slate-800">
            How can I help you?
          </h1>

          <p className="mt-3 max-w-lg text-center text-slate-500">
            Ask questions about loan policies, eligibility,
            interest rates, tenure, and lending guidelines.
          </p>

          {/* Suggested Questions */}
          <div className="mt-10 grid w-full max-w-2xl gap-4 sm:grid-cols-2">

            <button
              type="button"
              onClick={() => setQuestion("What is the maximum home loan tenure?")}
              className="rounded-xl border bg-white p-4 text-left shadow-sm transition hover:border-blue-400 hover:shadow-md"
            >
              <p className="text-sm font-medium text-slate-700">
                What is the maximum home loan tenure?
              </p>
              <p className="mt-2 text-xs text-slate-400">
                Loan eligibility
              </p>
            </button>

            <button
              type="button"
              onClick={() => setQuestion("What is the minimum credit score?")}
              className="rounded-xl border bg-white p-4 text-left shadow-sm transition hover:border-blue-400 hover:shadow-md"
            >
              <p className="text-sm font-medium text-slate-700">
                What is the minimum credit score?
              </p>
              <p className="mt-2 text-xs text-slate-400">
                Credit assessment
              </p>
            </button>

            <button
              type="button"
              onClick={() => setQuestion("What documents are required for a personal loan?")}
              className="rounded-xl border bg-white p-4 text-left shadow-sm transition hover:border-blue-400 hover:shadow-md"
            >
              <p className="text-sm font-medium text-slate-700">
                What documents are required for a personal loan?
              </p>
              <p className="mt-2 text-xs text-slate-400">
                Documentation
              </p>
            </button>

            <button
              type="button"
              onClick={() => setQuestion("What happens if a loan payment is overdue?")}
              className="rounded-xl border bg-white p-4 text-left shadow-sm transition hover:border-blue-400 hover:shadow-md"
            >
              <p className="text-sm font-medium text-slate-700">
                What happens if a loan payment is overdue?
              </p>
              <p className="mt-2 text-xs text-slate-400">
                Collections policy
              </p>
            </button>
            </div>
          </div>
          )}
        </div>

        {/* Message Input - Visual only for now */}
        <div className="border-t bg-white p-5">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
            className="mx-auto flex max-w-3xl items-center gap-3 rounded-xl border bg-slate-50 p-3"
          >
            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask a question about loan policies..."
              className="flex-1 bg-transparent px-2 text-sm outline-none"
            />

            <button
              type="submit"
              disabled={isLoading}
              className="rounded-lg bg-blue-600 p-3 text-white hover:bg-blue-700"
            >
              <Send size={18} />
            </button>
          </form>

          <p className="mt-3 text-center text-xs text-slate-400">
            LoanOps Copilot can make mistakes. Verify important policy details against source documents.
          </p>
        </div>

      </section>
    </main>
  );
}
