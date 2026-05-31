"use client";
import { useEffect, useState, useRef } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { getMessages, Message } from "@/lib/api";
import MessageThread from "@/components/MessageThread";

export default function ConversationDetailPage() {
  const params = useParams<{ id: string; convId: string }>();
  const { id, convId } = params;
  const [messages, setMessages] = useState<Message[]>([]);
  const [loading, setLoading] = useState(true);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    getMessages(convId)
      .then(setMessages)
      .finally(() => setLoading(false));
  }, [convId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  return (
    <main className="max-w-2xl mx-auto p-8 flex flex-col h-screen">
      <div className="flex items-center gap-4 mb-6">
        <Link
          href={`/businesses/${id}/conversations`}
          className="text-blue-600 hover:underline text-sm"
        >
          ← Conversations
        </Link>
      </div>

      <h1 className="text-xl font-bold mb-4">Conversation</h1>

      <div className="flex-1 overflow-y-auto space-y-3 pb-4">
        {loading ? (
          <p className="text-gray-500">Loading…</p>
        ) : (
          <MessageThread messages={messages} />
        )}
        <div ref={bottomRef} />
      </div>
    </main>
  );
}
