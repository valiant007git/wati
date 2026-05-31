"use client";
import Link from "next/link";
import { Conversation } from "@/lib/api";

interface Props {
  conversations: Conversation[];
  businessId: string;
}

function formatDate(iso: string) {
  return new Date(iso).toLocaleString();
}

export default function ConversationList({ conversations, businessId }: Props) {
  if (conversations.length === 0) {
    return <p className="text-gray-500">No conversations yet.</p>;
  }

  return (
    <div className="space-y-3">
      {conversations.map((conv) => (
        <Link
          key={conv.id}
          href={`/businesses/${businessId}/conversations/${conv.id}`}
          className="block border rounded-lg p-4 bg-white hover:border-blue-400 transition"
        >
          <div className="flex justify-between items-start">
            <p className="font-medium text-sm">{conv.customer_phone}</p>
            <p className="text-xs text-gray-400">{formatDate(conv.updated_at)}</p>
          </div>
          {conv.last_message_preview && (
            <p className="text-sm text-gray-500 mt-1 truncate">
              {conv.last_message_preview}
            </p>
          )}
        </Link>
      ))}
    </div>
  );
}
