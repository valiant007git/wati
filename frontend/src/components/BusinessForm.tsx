"use client";
import { useState } from "react";
import { createBusiness, Business } from "@/lib/api";

interface Props {
  onCreated: (b: Business) => void;
  onCancel: () => void;
}

export default function BusinessForm({ onCreated, onCancel }: Props) {
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [prompt, setPrompt] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const business = await createBusiness({
        name,
        twilio_phone_number: phone,
        system_prompt: prompt || undefined,
      });
      onCreated(business);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create business");
    } finally {
      setLoading(false);
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="border rounded-lg p-6 mb-6 bg-white shadow-sm space-y-4"
    >
      <h2 className="text-lg font-semibold">New Business</h2>
      {error && <p className="text-red-600 text-sm">{error}</p>}
      <div>
        <label className="block text-sm font-medium mb-1">Business Name</label>
        <input
          className="w-full border rounded px-3 py-2 text-sm"
          value={name}
          onChange={(e) => setName(e.target.value)}
          required
          placeholder="Acme Store"
        />
      </div>
      <div>
        <label className="block text-sm font-medium mb-1">
          Twilio WhatsApp Number
        </label>
        <input
          className="w-full border rounded px-3 py-2 text-sm"
          value={phone}
          onChange={(e) => setPhone(e.target.value)}
          required
          placeholder="+15551234567"
        />
      </div>
      <div>
        <label className="block text-sm font-medium mb-1">
          System Prompt (optional)
        </label>
        <textarea
          className="w-full border rounded px-3 py-2 text-sm"
          rows={3}
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="You are a helpful assistant for Acme Store…"
        />
      </div>
      <div className="flex gap-3">
        <button
          type="submit"
          disabled={loading}
          className="bg-blue-600 text-white px-4 py-2 rounded text-sm disabled:opacity-50"
        >
          {loading ? "Creating…" : "Create Business"}
        </button>
        <button
          type="button"
          onClick={onCancel}
          className="border px-4 py-2 rounded text-sm"
        >
          Cancel
        </button>
      </div>
    </form>
  );
}
