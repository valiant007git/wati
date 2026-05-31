"use client";
import { Message } from "@/lib/api";

interface Props {
  messages: Message[];
}

function formatTime(iso: string) {
  return new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export default function MessageThread({ messages }: Props) {
  if (messages.length === 0) {
    return <p className="text-gray-500">No messages.</p>;
  }

  return (
    <div className="space-y-3">
      {messages.map((msg) => (
        <div
          key={msg.id}
          className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
        >
          <div
            className={`max-w-[70%] rounded-2xl px-4 py-2 text-sm ${
              msg.role === "user"
                ? "bg-blue-600 text-white rounded-br-sm"
                : "bg-gray-100 text-gray-900 rounded-bl-sm"
            }`}
          >
            <p className="whitespace-pre-wrap">{msg.content}</p>
            <p
              className={`text-xs mt-1 ${
                msg.role === "user" ? "text-blue-200" : "text-gray-400"
              } text-right`}
            >
              {formatTime(msg.created_at)}
            </p>
          </div>
        </div>
      ))}
    </div>
  );
}
