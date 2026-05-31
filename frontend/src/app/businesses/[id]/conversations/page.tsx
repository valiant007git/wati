"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { getConversations, Conversation } from "@/lib/api";
import ConversationList from "@/components/ConversationList";

export default function ConversationsPage() {
  const params = useParams<{ id: string }>();
  const id = params.id;
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getConversations(id)
      .then(setConversations)
      .finally(() => setLoading(false));
  }, [id]);

  return (
    <main className="max-w-3xl mx-auto p-8 space-y-6">
      <div className="flex items-center gap-4">
        <Link href={`/businesses/${id}`} className="text-blue-600 hover:underline text-sm">
          ← Agent Config
        </Link>
        <Link href="/" className="text-gray-500 hover:underline text-sm">
          All Businesses
        </Link>
      </div>

      <h1 className="text-2xl font-bold">Conversations</h1>

      {loading ? (
        <p className="text-gray-500">Loading…</p>
      ) : (
        <ConversationList conversations={conversations} businessId={id} />
      )}
    </main>
  );
}
