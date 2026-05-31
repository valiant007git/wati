"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { getBusiness, updateBusiness, BusinessWithFAQs } from "@/lib/api";
import FaqManager from "@/components/FaqManager";

export default function BusinessConfigPage() {
  const params = useParams<{ id: string }>();
  const id = params.id;
  const [business, setBusiness] = useState<BusinessWithFAQs | null>(null);
  const [prompt, setPrompt] = useState("");
  const [name, setName] = useState("");
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    getBusiness(id).then((b) => {
      setBusiness(b);
      setName(b.name);
      setPrompt(b.system_prompt ?? "");
    });
  }, [id]);

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    if (!business) return;
    setSaving(true);
    const updated = await updateBusiness(id, { name, system_prompt: prompt });
    setBusiness((prev) => prev ? { ...prev, ...updated } : prev);
    setSaving(false);
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  }

  if (!business) return <p className="p-8 text-gray-500">Loading…</p>;

  return (
    <main className="max-w-3xl mx-auto p-8 space-y-8">
      <div className="flex items-center gap-4">
        <Link href="/" className="text-blue-600 hover:underline text-sm">
          ← All Businesses
        </Link>
        <Link
          href={`/businesses/${id}/conversations`}
          className="text-sm text-gray-600 hover:underline ml-auto"
        >
          View Conversations →
        </Link>
      </div>

      <div>
        <h1 className="text-2xl font-bold">{business.name}</h1>
        <p className="text-sm text-gray-500">{business.twilio_phone_number}</p>
      </div>

      <form onSubmit={handleSave} className="space-y-4">
        <h2 className="text-lg font-semibold">Agent Configuration</h2>
        <div>
          <label className="block text-sm font-medium mb-1">Business Name</label>
          <input
            className="w-full border rounded px-3 py-2 text-sm"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
        </div>
        <div>
          <label className="block text-sm font-medium mb-1">System Prompt</label>
          <textarea
            className="w-full border rounded px-3 py-2 text-sm"
            rows={6}
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="Describe who the agent is and how it should behave…"
          />
        </div>
        <div className="flex items-center gap-3">
          <button
            type="submit"
            disabled={saving}
            className="bg-blue-600 text-white px-4 py-2 rounded text-sm disabled:opacity-50"
          >
            {saving ? "Saving…" : "Save Changes"}
          </button>
          {saved && <span className="text-green-600 text-sm">Saved!</span>}
        </div>
      </form>

      <FaqManager businessId={id} initialFaqs={business.faqs} />
    </main>
  );
}
