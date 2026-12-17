const API_BASE = "/api/v1";

// eslint-disable-next-line @typescript-eslint/no-unused-vars
import type { ReportData } from "./types";

/** Генерация уникального идентификатора клиента для идемпотентности */
export function generateClientId(): string {
  return crypto.randomUUID();
}

function getHeaders(token: string | null, extra: Record<string, string> = {}): Record<string, string> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...extra,
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  return headers;
}

async function request<T>(
  url: string,
  options: { method?: string; body?: unknown } = {}
): Promise<T> {
  const { method = "GET", body } = options;
  const token = localStorage.getItem("token");

  console.log(`[API] ${method} ${url} - token:`, !!token);

  const res = await fetch(url, {
    method,
    headers: getHeaders(token),
    body: body ? JSON.stringify(body) : undefined,
  });

  console.log(`[API] Response: ${res.status} ${res.statusText} for ${url}`);

  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    const message = data.detail || `Ошибка ${res.status}`;
    if (res.status === 401) {
      console.log("[API] 401 - clearing session");
      localStorage.removeItem("token");
      localStorage.removeItem("user");
      window.location.href = "/login";
      throw new Error(message);
    }
    throw new Error(message);
  }

  return res.json();
}

export const api = {
  health: () => request<{ status: string }>(`${API_BASE}/health`),

  login: (login: string, password: string) =>
    request<{ access_token: string; token_type: string }>(`${API_BASE}/auth`, {
      method: "POST",
      body: { login, password },
    }),

  // Products
  getProducts: (archived?: boolean) =>
    request<Product[]>(`${API_BASE}/products${archived ? "?archived=true" : ""}`),
  getProduct: (id: number) => request<Product>(`${API_BASE}/products/${id}`),
  searchProducts: (q: string) => request<Product[]>(`${API_BASE}/products/search?q=${encodeURIComponent(q)}`),
  createProduct: (data: { sku: string; name: string; barcode?: string; unit?: string; min_stock?: number }) =>
    request<Product>(`${API_BASE}/products`, { method: "POST", body: data }),
  updateProduct: (id: number, data: Partial<{ name: string; unit: string; min_stock: number; barcode: string }>) =>
    request<Product>(`${API_BASE}/products/${id}`, { method: "PUT", body: data }),
  archiveProduct: (id: number) =>
    request<Product>(`${API_BASE}/products/${id}/archive`, { method: "POST" }),

  // Warehouses
  getWarehouses: () => request<Warehouse[]>(`${API_BASE}/warehouses`),
  createWarehouse: (data: { name: string }) =>
    request<Warehouse>(`${API_BASE}/warehouses`, { method: "POST", body: data }),
  updateWarehouse: (id: number, data: Partial<{ name: string; is_active: boolean }>) =>
    request<Warehouse>(`${API_BASE}/warehouses/${id}`, { method: "PUT", body: data }),

  // Recipients
  getRecipients: () => request<Recipient[]>(`${API_BASE}/recipients`),
  getRecipient: (id: number) => request<Recipient>(`${API_BASE}/recipients/${id}`),
  createRecipient: (data: { name: string; department?: string }) =>
    request<Recipient>(`${API_BASE}/recipients`, { method: "POST", body: data }),
  updateRecipient: (id: number, data: Partial<{ name: string; department: string; is_active: boolean }>) =>
    request<Recipient>(`${API_BASE}/recipients/${id}`, { method: "PUT", body: data }),

  // Operations
  getOperations: () => request<Operation[]>(`${API_BASE}/operations`),
  getOperation: (id: number) => request<Operation>(`${API_BASE}/operations/${id}`),
  createOperation: (data: {
    op_type: string;
    items: { product_id: number; quantity: number }[];
    recipient_id?: number;
    comment?: string;
    client_operation_id?: string;
    warehouse_id?: number;
    source_warehouse_id?: number;
    target_warehouse_id?: number;
  }) => request<Operation>(`${API_BASE}/operations`, { method: "POST", body: data }),
  cancelOperation: (id: number, cancel_reason: string) =>
    request<Operation>(`${API_BASE}/operations/${id}/cancel`, {
      method: "POST",
      body: { cancel_reason },
    }),

  // Reports
  getReceiptReport: (year: number, month: number) =>
    request<ReportData>(`${API_BASE}/reports/receipts/json`, {
      method: "GET",
    }),
  getIssueReport: (year: number, month: number) =>
    request<ReportData>(`${API_BASE}/reports/issues/json`, {
      method: "GET",
    }),
  getBalanceReport: () =>
    request<ReportData>(`${API_BASE}/reports/balances/json`, {
      method: "GET",
    }),
};
