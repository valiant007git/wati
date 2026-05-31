"use client";
import { useState } from "react";
import { FAQ, createFAQ, updateFAQ, deleteFAQ } from "@/lib/api";

interface Props {
  businessId: string;
  initialFaqs: FAQ[];
}

export default function FaqManager({ businessId, initialFaqs }: Props) {
  const [faqs, setFaqs] = useState<FAQ[]>(initialFaqs);
  const [newQ, setNewQ] = useState("");
  const [newA, setNewA] = useState("");
  const [editId, setEditId] = useState<string | null>(null);
  const [editQ, setEditQ] = useState("");
  const [editA, setEditA] = useState("");

  async function handleAdd(e: React.FormEvent) {
    e.preventDefault();
    if (!newQ.trim() || !newA.trim()) return;
    const faq = await createFAQ(businessId, { question: newQ, answer: newA });
    setFaqs((prev) => [...prev, faq]);
    setNewQ("");
    setNewA("");
  }

  function startEdit(faq: FAQ) {
    setEditId(faq.id);
    setEditQ(faq.question);
    setEditA(faq.answer);
  }

  async function handleSaveEdit(faqId: string) {
    const updated = await updateFAQ(faqId, { question: editQ, answer: editA });
    setFaqs((prev) => prev.map((f) => (f.id === faqId ? updated : f)));
    setEditId(null);
  }

  async function handleDelete(faqId: string) {
    if (!confirm("Delete this FAQ?")) return;
    await deleteFAQ(faqId);
    setFaqs((prev) => prev.filter((f) => f.id !== faqId));
  }

  return (
    <div className="space-y-4">
      <h2 className="text-lg font-semibold">FAQ Pairs</h2>

      {faqs.map((faq) =>
        editId === faq.id ? (
          <div key={faq.id} className="border rounded p-3 space-y-2 bg-yellow-50">
            <input
              className="w-full border rounded px-2 py-1 text-sm"
              value={editQ}
              onChange={(e) => setEditQ(e.target.value)}
            />
            <textarea
              className="w-full border rounded px-2 py-1 text-sm"
              rows={2}
              value={editA}
              onChange={(e) => setEditA(e.target.value)}
            />
            <div className="flex gap-2">
              <button
                onClick={() => handleSaveEdit(faq.id)}
                className="bg-green-600 text-white px-3 py-1 rounded text-sm"
              >
                Save
              </button>
              <button
                onClick={() => setEditId(null)}
                className="border px-3 py-1 rounded text-sm"
              >
                Cancel
              </button>
            </div>
          </div>
        ) : (
          <div
            key={faq.id}
            className="border rounded p-3 flex justify-between items-start bg-white"
          >
            <div className="text-sm space-y-1">
              <p className="font-medium">Q: {faq.question}</p>
              <p className="text-gray-600">A: {faq.answer}</p>
            </div>
            <div className="flex gap-2 ml-4 shrink-0">
              <button
                onClick={() => startEdit(faq)}
                className="text-blue-600 text-sm hover:underline"
              >
                Edit
              </button>
              <button
                onClick={() => handleDelete(faq.id)}
                className="text-red-500 text-sm hover:underline"
              >
                Delete
              </button>
            </div>
          </div>
        )
      )}

      <form onSubmit={handleAdd} className="border rounded p-4 space-y-3 bg-gray-50">
        <p className="text-sm font-medium">Add FAQ</p>
        <input
          className="w-full border rounded px-3 py-2 text-sm"
          placeholder="Question"
          value={newQ}
          onChange={(e) => setNewQ(e.target.value)}
        />
        <textarea
          className="w-full border rounded px-3 py-2 text-sm"
          rows={2}
          placeholder="Answer"
          value={newA}
          onChange={(e) => setNewA(e.target.value)}
        />
        <button
          type="submit"
          className="bg-blue-600 text-white px-4 py-2 rounded text-sm"
        >
          Add FAQ
        </button>
      </form>
    </div>
  );
}
