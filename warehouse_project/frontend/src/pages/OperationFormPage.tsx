import { useState, useEffect, useCallback } from "react";
import { useAuth } from "../AuthContext";
import { generateClientId } from "../api";
import type { Product, Recipient } from "../types";

type OpType = "RECEIPT" | "ISSUE";

export default function OperationFormPage({ opType }: { opType: OpType }) {
  const { isAdmin } = useAuth();
  const [products, setProducts] = useState<Product[]>([]);
  const [recipients, setRecipients] = useState<Recipient[]>([]);
  const [selectedProductIds, setSelectedProductIds] = useState<Set<number>>(new Set());
  const [quantities, setQuantities] = useState<Record<number, string>>({});
  const [selectedRecipient, setSelectedRecipient] = useState<number | "">("");
  const [comment, setComment] = useState("");
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState("");
  const [clientId, setClientId] = useState<string>("");

  const loadData = useCallback(async () => {
    const token = localStorage.getItem("token");
    if (!token) return;
    try {
      const [prodRes, recRes] = await Promise.all([
        fetch("/api/v1/products", { headers: { Authorization: `Bearer ${token}` } }),
        fetch("/api/v1/recipients", { headers: { Authorization: `Bearer ${token}` } }),
      ]);
      const prodData = await prodRes.json();
      const recData = await recRes.json();
      setProducts(prodData);
      setRecipients(recData);
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
    setClientId(generateClientId());
  }, [loadData]);

  const handleProductSelect = (productId: number) => {
    setSelectedProductIds((prev) => {
      const next = new Set(prev);
      if (next.has(productId)) {
        next.delete(productId);
      } else {
        next.add(productId);
      }
      return next;
    });
    if (!quantities[productId]) {
      setQuantities((prev) => ({ ...prev, [productId]: "" }));
    }
  };

  const handleQuantityChange = (productId: number, value: string) => {
    setQuantities((prev) => ({ ...prev, [productId]: value }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSuccess(false);

    const selectedProducts = products.filter((p) => selectedProductIds.has(p.id));
    if (selectedProducts.length === 0) {
      setError("Выберите хотя бы одну товарную позицию");
      return;
    }

    for (const product of selectedProducts) {
      const qty = quantities[product.id];
      if (!qty || Number(qty) <= 0) {
        setError(`Укажите количество для "${product.name}"`);
        return;
      }
    }

    if (opType === "ISSUE" && !selectedRecipient) {
      setError("Укажите получателя");
      return;
    }

    setSubmitting(true);
    const token = localStorage.getItem("token");
    if (!token) return;

    try {
      const items = selectedProducts.map((p) => ({
        product_id: p.id,
        quantity: Number(quantities[p.id]),
      }));

      const body: Record<string, unknown> = {
        op_type: opType,
        items,
        client_operation_id: clientId,
      };
      if (opType === "ISSUE" && selectedRecipient) {
        body.recipient_id = Number(selectedRecipient);
      }
      if (comment) {
        body.comment = comment;
      }

      const res = await fetch("/api/v1/operations", {
        method: "POST",
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });

      if (!res.ok) {
        const data = await res.json();
        throw new Error(data.detail || `Ошибка ${res.status}`);
      }

      setSuccess(true);
      setSelectedProductIds(new Set());
      setQuantities({});
      setSelectedRecipient("");
      setComment("");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Ошибка при создании операции");
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return <div className="flex items-center justify-center h-64"><p className="text-gray-400">Загрузка...</p></div>;
  }

  const isReceipt = opType === "RECEIPT";

  const selectedProducts = products.filter((p) => selectedProductIds.has(p.id));
  const allQuantitiesFilled = selectedProducts.length > 0 && selectedProducts.every((p) => quantities[p.id] && Number(quantities[p.id]) > 0);

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <h2 className="text-lg font-semibold text-gray-800 mb-1">
          {isReceipt ? "📥 Приёмка товара" : "📤 Выдача товара"}
        </h2>
        <p className="text-sm text-gray-500 mb-6">
          {isReceipt ? "Оприходование товара на склад" : "Передача ТМЦ конкретному получателю"}
        </p>

        {success && (
          <div className="bg-green-50 border border-green-200 text-green-700 px-4 py-3 rounded-lg mb-4">
            Операция успешно создана!
          </div>
        )}

        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg mb-4">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Список товаров */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Выберите товарные позиции
            </label>
            <div className="border border-gray-200 rounded-lg divide-y max-h-80 overflow-y-auto">
              {products.length === 0 && (
                <div className="px-4 py-6 text-center text-gray-400 text-sm">
                  Нет товаров
                </div>
              )}
              {products.map((product) => {
                const isSelected = selectedProductIds.has(product.id);
                return (
                  <div
                    key={product.id}
                    className={`px-4 py-3 flex items-center gap-4 transition ${
                      isSelected ? "bg-blue-50 border-l-4 border-blue-500" : "hover:bg-gray-50"
                    }`}
                  >
                    <input
                      type="checkbox"
                      checked={isSelected}
                      onChange={() => handleProductSelect(product.id)}
                      className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                    />
                    <div className="flex-1 min-w-0">
                      <div className="font-medium text-sm text-gray-800 truncate">
                        {product.name}
                      </div>
                      <div className="text-xs text-gray-500">
                        SKU: {product.sku} {product.barcode && `| ШК: ${product.barcode}`}
                      </div>
                    </div>
                    <div className="text-xs text-gray-400">{product.unit}</div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs text-gray-500">Кол-во:</span>
                      <input
                        type="number"
                        value={quantities[product.id] || ""}
                        onChange={(e) => handleQuantityChange(product.id, e.target.value)}
                        min="0.001"
                        step="any"
                        placeholder="0"
                        className="w-24 px-2 py-1 border border-gray-300 rounded text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none"
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Получатель (только для выдачи) */}
          {!isReceipt && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Получатель *</label>
              <select
                value={selectedRecipient}
                onChange={(e) => setSelectedRecipient(e.target.value)}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none"
              >
                <option value="">Выберите получателя</option>
                {recipients.filter((r) => r.is_active).map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.name}{r.department ? ` (${r.department})` : ""}
                  </option>
                ))}
              </select>
            </div>
          )}

          {/* Комментарий */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Комментарий</label>
            <textarea
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none"
              rows={2}
              placeholder="Необязательно"
            />
          </div>

          {/* Итоговая информация */}
          {selectedProducts.length > 0 && (
            <div className="bg-gray-50 border border-gray-200 rounded-lg p-4">
              <h3 className="text-sm font-medium text-gray-700 mb-2">
                Выбрано позиций: {selectedProducts.length}
              </h3>
              <div className="space-y-1">
                {selectedProducts.map((p) => (
                  <div key={p.id} className="flex justify-between text-sm">
                    <span className="text-gray-600 truncate mr-2">{p.name}</span>
                    <span className="text-gray-800 font-medium whitespace-nowrap">
                      {quantities[p.id] || "—"} {p.unit}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          <button
            type="submit"
            disabled={submitting || !allQuantitiesFilled}
            className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white font-medium py-2.5 rounded-lg transition"
          >
            {submitting ? "Создание..." : `Создать ${isReceipt ? "приход" : "выдачу"}`}
          </button>
        </form>
      </div>
    </div>
  );
}
