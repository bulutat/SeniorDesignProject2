import type {
  Category, ChatResponse, ChatStatus, CostOptions, ProductDetail, ProductSummary, QuickAction,
} from "./types";
import type { Lang } from "./i18n";
import { costsQuery, personalQuery, type Costs, type Personal } from "./personal";

// Carries the HTTP status so the UI can show the error in the chosen language.
export class ApiError extends Error {
  constructor(public status: number, public detail: string | null) {
    super(detail ?? `HTTP ${status}`);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new ApiError(res.status, typeof body.detail === "string" ? body.detail : null);
  }
  return res.json() as Promise<T>;
}

const q = encodeURIComponent;

// lang changes names, labels and explanation texts only; scores and data are the same.
// The API answers 100 products unless asked; 500 is its maximum and above any category's size.
const PRODUCT_LIMIT = 500;

export const api = {
  categories: (lang: Lang) => request<Category[]>(`/api/categories?lang=${lang}`),
  products: (category: string, costs: Costs, lang: Lang) =>
    request<ProductSummary[]>(
      `/api/products?category=${q(category)}&lang=${lang}&limit=${PRODUCT_LIMIT}${costsQuery(costs)}`),
  product: (id: string, lang: Lang, personal: Personal) =>
    request<ProductDetail>(`/api/products/${q(id)}?lang=${lang}${personalQuery(personal)}`),
  compare: (ids: string[], lang: Lang, personal: Personal) =>
    request<ProductDetail[]>(`/api/compare?ids=${ids.map(q).join(",")}&lang=${lang}${personalQuery(personal)}`),
  costOptions: () => request<CostOptions>("/api/cost-options"),
  customScore: (category: string, { weights, costs }: Personal, lang: Lang) =>
    request<ProductSummary[]>(`/api/score?lang=${lang}${costsQuery(costs)}`, {
      method: "POST",
      body: JSON.stringify({ category, weights }),
    }),
  chatStatus: () => request<ChatStatus>("/api/chat/status"),
  chat: (body: { action: QuickAction } | { message: string }, category: string | null, lang: Lang) =>
    request<ChatResponse>(`/api/chat?lang=${lang}`, {
      method: "POST",
      body: JSON.stringify({ ...body, category }),
    }),
};
