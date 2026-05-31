"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { getBusinesses, deleteBusiness, Business } from "@/lib/api";
import BusinessForm from "@/components/BusinessForm";

export default function HomePage() {
  const [businesses, setBusinesses] = useState<Business[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getBusinesses()
      .then(setBusinesses)
      .finally(() => setLoading(false));
  }, []);

  async function handleDelete(id: string) {
    if (!confirm("Delete this business and all its data?")) return;
    await deleteBusiness(id);
    setBusinesses((prev) => prev.filter((b) => b.id !== id));
  }

  return (
    <main className="max-w-3xl mx-auto p-8">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-2xl font-bold">Wati — AI WhatsApp Agents</h1>
        <button
          onClick={() => setShowForm(true)}
          className="bg-blue-600 text-white px-4 py-2 rounded text-sm"
        >
          + New Business
        </button>
      </div>

      {showForm && (
        <BusinessForm
          onCreated={(b) => {
            setBusinesses((prev) => [b, ...prev]);
            setShowForm(false);
          }}
          onCancel={() => setShowForm(false)}
        />
      )}

      {loading ? (
        <p className="text-gray-500">Loading…</p>
      ) : businesses.length === 0 ? (
        <p className="text-gray-500">
          No businesses yet. Create one to get started.
        </p>
      ) : (
        <div className="space-y-3">
          {businesses.map((b) => (
            <div
              key={b.id}
              className="border rounded-lg p-4 flex justify-between items-center bg-white"
            >
              <div>
                <p className="font-semibold">{b.name}</p>
                <p className="text-sm text-gray-500">{b.twilio_phone_number}</p>
              </div>
              <div className="flex gap-3 items-center">
                <Link
                  href={`/businesses/${b.id}/conversations`}
                  className="text-sm text-gray-600 hover:underline"
                >
                  Conversations
                </Link>
                <Link
                  href={`/businesses/${b.id}`}
                  className="text-sm text-blue-600 hover:underline"
                >
                  Configure →
                </Link>
                <button
                  onClick={() => handleDelete(b.id)}
                  className="text-sm text-red-500 hover:underline"
                >
                  Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </main>
  );
}
