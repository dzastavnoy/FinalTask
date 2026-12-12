export interface User {
  id: number;
  login: string;
  full_name: string;
  role: "admin" | "worker";
  is_active: boolean;
}

export interface Product {
  id: number;
  sku: string;
  barcode: string | null;
  name: string;
  unit: string;
  min_stock: number;
  is_archived: boolean;
  created_at: string;
}

export interface Recipient {
  id: number;
  name: string;
  department: string | null;
  is_active: boolean;
}

export interface OperationItem {
  id: number;
  operation_id: number;
  product_id: number;
  qty_delta: number;
}

export interface Operation {
  id: number;
  op_type: string;
  user_id: number;
  recipient_id: number | null;
  comment: string | null;
  is_cancelled: boolean;
  cancelled_by_user_id: number | null;
  cancelled_at: string | null;
  cancel_reason: string | null;
  created_at: string;
  items: OperationItem[];
}

export interface OperationWithDetails extends Operation {
  product_name?: string;
  product_sku?: string;
  recipient_name?: string;
  user_login?: string;
  qty_delta_abs?: number;
}
