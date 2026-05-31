const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface Business {
  id: string;
  name: string;
  twilio_phone_number: string;
  system_prompt: string | null;
  created_at: string;
}

export interface FAQ {
  id: string;
  business_id: string;
  question: string;
  answer: string;
  created_at: string;
}

export interface BusinessWithFAQs extends Business {
  faqs: FAQ[];
}

export interface Conversation {
  id: string;
  customer_phone: string;
  created_at: string;
  updated_at: string;
  last_message_preview: string | null;
}

export interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  created_at: string;
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...options?.headers },
    ...options,
  });
  if (!res.ok) {
    const body = await res.text().catch(() => "");
    throw new Error(`API ${res.status}: ${body}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const getBusinesses = () =>
  request<Business[]>("/api/businesses");

export const getBusiness = (id: string) =>
  request<BusinessWithFAQs>(`/api/businesses/${id}`);

export const createBusiness = (data: {
  name: string;
  twilio_phone_number: string;
  system_prompt?: string;
}) => request<Business>("/api/businesses", { method: "POST", body: JSON.stringify(data) });

export const updateBusiness = (
  id: string,
  data: { name?: string; system_prompt?: string }
) =>
  request<Business>(`/api/businesses/${id}`, {
    method: "PUT",
    body: JSON.stringify(data),
  });

export const deleteBusiness = (id: string) =>
  request<void>(`/api/businesses/${id}`, { method: "DELETE" });

export const createFAQ = (businessId: string, data: { question: string; answer: string }) =>
  request<FAQ>(`/api/businesses/${businessId}/faqs`, {
    method: "POST",
    body: JSON.stringify(data),
  });

export const updateFAQ = (
  faqId: string,
  data: { question?: string; answer?: string }
) =>
  request<FAQ>(`/api/faqs/${faqId}`, { method: "PUT", body: JSON.stringify(data) });

export const deleteFAQ = (faqId: string) =>
  request<void>(`/api/faqs/${faqId}`, { method: "DELETE" });

export const getConversations = (businessId: string, page = 1) =>
  request<Conversation[]>(`/api/businesses/${businessId}/conversations?page=${page}`);

export const getMessages = (conversationId: string) =>
  request<Message[]>(`/api/conversations/${conversationId}/messages`);
