import { useState, useEffect, useCallback } from "react";
import { useAuth } from "../AuthContext";
import type { Operation, Product, Recipient } from "../types";

interface SearchItem {
  id: number;
  name: string;
  sku: string;
  barcode: string | null;
  unit: string;
}

type OpType = "RECEIPT" | "ISSUE";

export default function OperationFormPage({ opType }: { opType: OpType }) {
  const { isAdmin } = useAuth();
  const [products, setProducts] = useState<Product[]>([]);
  const [recipients, setRecipients] = useState<Recipient[]>([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<SearchItem[]>([]);
  const [selectedProduct, setSelectedProduct] = useState<SearchItem | null>(null);
  const [quantity, setQuantity] = useState("");
  const [selectedRecipient, setSelectedRecipient] = useState<number | "">("");
  const [comment, setComment] = useState("");
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState("");
  const [items, setItems] = useState<{ product_id: number; name: string; quantity: number; unit: string }[]>([]);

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
  }, [loadData]);

  const handleSearch = async () => {
    if (!searchQuery.trim()) {
      setSearchResults([]);
      return;
    }
    const token = localStorage.getItem("token");
    if (!token) return;
    try {
      const res = await fetch(`/api/v1/products/search?q=${encodeURIComponent(searchQuery)}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      setSearchResults(data);
    } catch {
      // ignore
    }
  };

  const handleBarcodeSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await handleSearch();
  };

  const selectProduct = (item: SearchItem) => {
    setSelectedProduct(item);
    setSearchQuery("");
    setSearchResults([]);
  };

  const addItem = () => {
    if (!selectedProduct || !quantity || Number(quantity) <= 0) return;
    setItems((prev) => [
      ...prev,
      {
        product_id: selectedProduct.id,
        name: selectedProduct.name,
        quantity: Number(quantity),
        unit: selectedProduct.unit,
      },
    ]);
    setSelectedProduct(null);
    setQuantity("");
  };

  const removeItem = (index: number) => {
    setItems((prev) => prev.filter((_, i) => i !== index));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSuccess(false);

    if (items.length === 0) {
      setError("Добавьте хотя бы одну товарную позицию");
      return;
    }
    if (opType === "ISSUE" && !selectedRecipient) {
      setError("Укажите получателя");
      return;
    }

    setSubmitting(true);
    const token = localStorage.getItem("token");
    if (!token) return;

    try {
      const body: Record<string, unknown> = {
        op_type: opType,
        items: items.map((item) => ({ product_id: item.product_id, quantity: item.quantity })),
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
      setItems([]);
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
          {/* Поиск товара */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Поиск товара (название, SKU, штрихкод)
            </label>
            <form onSubmit={handleBarcodeSubmit} className="flex gap-2 mb-3">
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none"
                placeholder="Введите штрихкод или название..."
              />
              <button type="submit" className="px-4 py-2 bg-gray-100 hover:bg-gray-200 rounded-lg text-sm font-medium transition">
                Найти
              </button>
            </form>

            {searchResults.length > 0 && (
              <div className="border border-gray-200 rounded-lg divide-y max-h-48 overflow-y-auto">
                {searchResults.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => selectProduct(item)}
                    className="w-full text-left px-4 py-2 hover:bg-blue-50 transition text-sm"
                  >
                    <div className="font-medium">{item.name}</div>
                    <div className="text-gray-500 text-xs">
                      SKU: {item.sku} {item.barcode && `| ШК: ${item.barcode}`}
                    </div>
                  </button>
                ))}
              </div>
            )}

            {selectedProduct && (
              <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 mt-2">
                <div className="flex items-center justify-between">
                  <div>
                    <div className="font-medium text-blue-900">{selectedProduct.name}</div>
                    <div className="text-sm text-blue-600">SKU: {selectedProduct.sku} | {selectedProduct.unit}</div>
                  </div>
                  <button
                    type="button"
                    onClick={() => { setSelectedProduct(null); }}
                    className="text-blue-600 hover:text-blue-800 text-sm"
                  >
                    ✕
                  </button>
                </div>
              </div>
            )}
          </div>

          {/* Количество и добавление */}
          <div className="flex gap-3 items-end">
            <div className="flex-1">
              <label className="block text-sm font-medium text-gray-700 mb-1">Количество</label>
              <input
                type="number"
                value={quantity}
                onChange={(e) => setQuantity(e.target.value)}
                min="0.001"
                step="any"
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none"
                placeholder="0"
                disabled={!selectedProduct}
              />
            </div>
            <button
              type="button"
              onClick={addItem}
              disabled={!selectedProduct || !quantity || Number(quantity) <= 0}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-300 text-white rounded-lg text-sm font-medium transition"
            >
              + Добавить
            </button>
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
                  <option key={r.id} value={r.id}>{r.name}{r.department ? ` (${r.department})` : ""}</option>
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

          {/* Список добавленных позиций */}
          {items.length > 0 && (
            <div>
              <h3 className="text-sm font-medium text-gray-700 mb-2">Позиции ({items.length})</h3>
              <div className="border border-gray-200 rounded-lg divide-y">
                {items.map((item, index) => (
                  <div key={index} className="flex items-center justify-between px-4 py-2">
                    <div>
                      <span className="text-sm font-medium">{item.name}</span>
                      <span className="text-gray-500 text-sm ml-2">× {item.quantity} {item.unit}</span>
                    </div>
                    <button
                      type="button"
                      onClick={() => removeItem(index)}
                      className="text-red-500 hover:text-red-700 text-sm"
                    >
                      ✕
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          <button
            type="submit"
            disabled={submitting || items.length === 0}
            className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white font-medium py-2.5 rounded-lg transition"
          >
            {submitting ? "Создание..." : `Создать ${isReceipt ? "приход" : "выдачу"}`}
          </button>
        </form>
      </div>
    </div>
  );
}
