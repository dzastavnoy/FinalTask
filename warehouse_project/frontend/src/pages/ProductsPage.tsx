import { useState, useEffect, useCallback } from "react";
import { useAuth } from "../AuthContext";
import type { Product } from "../types";

export default function ProductsPage() {
  const { isAdmin } = useAuth();
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showModal, setShowModal] = useState(false);
  const [editingProduct, setEditingProduct] = useState<Product | null>(null);
  const [showArchived, setShowArchived] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<Product[]>([]);
  const [searching, setSearching] = useState(false);

  // Form state
  const [formSku, setFormSku] = useState("");
  const [formName, setFormName] = useState("");
  const [formBarcode, setFormBarcode] = useState("");
  const [formUnit, setFormUnit] = useState("шт");
  const [formMinStock, setFormMinStock] = useState("0");

  const loadProducts = useCallback(async (archived?: boolean) => {
    const token = localStorage.getItem("token");
    if (!token) return;
    try {
      const url = archived ? "/api/v1/products?archived=true" : "/api/v1/products";
      const res = await fetch(url, { headers: { Authorization: `Bearer ${token}` } });
      const data = await res.json();
      setProducts(data);
    } catch {
      setError("Не удалось загрузить товары");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadProducts(showArchived);
  }, [loadProducts, showArchived]);

  const openCreateModal = () => {
    setEditingProduct(null);
    setFormSku("");
    setFormName("");
    setFormBarcode("");
    setFormUnit("шт");
    setFormMinStock("0");
    setShowModal(true);
  };

  const openEditModal = (product: Product) => {
    setEditingProduct(product);
    setFormSku(product.sku);
    setFormName(product.name);
    setFormBarcode(product.barcode || "");
    setFormUnit(product.unit);
    setFormMinStock(String(product.min_stock));
    setShowModal(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    const token = localStorage.getItem("token");
    if (!token) return;

    try {
      if (editingProduct) {
        const res = await fetch(`/api/v1/products/${editingProduct.id}`, {
          method: "PUT",
          headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
          body: JSON.stringify({
            name: formName || undefined,
            unit: formUnit || undefined,
            min_stock: Number(formMinStock) || undefined,
            barcode: formBarcode || undefined,
          }),
        });
        if (!res.ok) {
          const data = await res.json();
          throw new Error(data.detail || "Ошибка обновления");
        }
      } else {
        const res = await fetch("/api/v1/products", {
          method: "POST",
          headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
          body: JSON.stringify({
            sku: formSku,
            name: formName,
            barcode: formBarcode || undefined,
            unit: formUnit,
            min_stock: Number(formMinStock) || 0,
          }),
        });
        if (!res.ok) {
          const data = await res.json();
          throw new Error(data.detail || "Ошибка создания");
        }
      }

      setShowModal(false);
      loadProducts(showArchived);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Ошибка");
    }
  };

  const handleArchive = async (product: Product) => {
    const token = localStorage.getItem("token");
    if (!token) return;
    try {
      const res = await fetch(`/api/v1/products/${product.id}/archive`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) {
        const data = await res.json();
        throw new Error(data.detail || "Ошибка архивации");
      }
      loadProducts(showArchived);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Ошибка");
    }
  };

  const handleSearch = async () => {
    if (!searchQuery.trim()) {
      setSearchResults([]);
      return;
    }
    setSearching(true);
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
    } finally {
      setSearching(false);
    }
  };

  const displayedProducts = searchQuery ? searchResults : products;

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-lg font-semibold text-gray-800">📦 Управление товарами</h2>
          <div className="flex gap-2">
            <button
              onClick={() => { setShowArchived(!showArchived); setSearchQuery(""); setSearchResults([]); }}
              className={`px-3 py-1.5 text-sm rounded-lg transition ${
                showArchived ? "bg-gray-800 text-white" : "bg-gray-100 text-gray-600 hover:bg-gray-200"
              }`}
            >
              {showArchived ? "Активные" : "Архив"}
            </button>
            {isAdmin && (
              <button
                onClick={openCreateModal}
                className="px-4 py-1.5 bg-blue-600 hover:bg-blue-700 text-white text-sm rounded-lg transition"
              >
                + Добавить товар
              </button>
            )}
          </div>
        </div>

        {/* Search */}
        <div className="flex gap-2 mb-6">
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSearch()}
            className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none"
            placeholder="Поиск по названию, SKU или штрихкоду..."
          />
          <button
            onClick={handleSearch}
            disabled={searching}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white rounded-lg text-sm transition"
          >
            {searching ? "..." : "Найти"}
          </button>
          {searchQuery && (
            <button
              onClick={() => { setSearchQuery(""); setSearchResults([]); }}
              className="px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-600 rounded-lg text-sm transition"
            >
              ✕
            </button>
          )}
        </div>

        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg mb-4">
            {error}
          </div>
        )}

        {loading ? (
          <p className="text-gray-400 text-center py-8">Загрузка...</p>
        ) : displayedProducts.length === 0 ? (
          <p className="text-gray-500 text-center py-8">
            {searchQuery ? "Ничего не найдено" : showArchived ? "Архив пуст" : "Товаров нет"}
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-200 text-left text-gray-500">
                  <th className="pb-3 font-medium">SKU</th>
                  <th className="pb-3 font-medium">Штрихкод</th>
                  <th className="pb-3 font-medium">Название</th>
                  <th className="pb-3 font-medium">Ед.</th>
                  <th className="pb-3 font-medium">Остатки по складам</th>
                  <th className="pb-3 font-medium">Статус</th>
                  {isAdmin && <th className="pb-3 font-medium">Действия</th>}
                </tr>
              </thead>
              <tbody>
                {displayedProducts.map((p) => (
                  <tr key={p.id} className="border-b border-gray-100 hover:bg-gray-50">
                    <td className="py-3 font-mono text-gray-600">{p.sku}</td>
                    <td className="py-3 font-mono text-gray-500">{p.barcode || "—"}</td>
                    <td className="py-3 font-medium text-gray-800">{p.name}</td>
                    <td className="py-3 text-gray-600">{p.unit}</td>
                    <td className="py-3">
                      {p.balances && p.balances.length > 0 ? (
                        <div className="flex flex-wrap gap-1">
                          {p.balances.map((b) => (
                            <span
                              key={b.warehouse_id}
                              className={`px-2 py-0.5 rounded-full text-xs ${
                                b.quantity > 0
                                  ? "bg-green-100 text-green-700"
                                  : "bg-gray-100 text-gray-500"
                              }`}
                              title={`${b.warehouse_name}: ${b.quantity}`}
                            >
                              {b.warehouse_name}: {b.quantity}
                            </span>
                          ))}
                        </div>
                      ) : (
                        <span className="text-gray-400">—</span>
                      )}
                    </td>
                    <td className="py-3">
                      {p.is_archived ? (
                        <span className="px-2 py-0.5 bg-gray-100 text-gray-600 rounded-full text-xs">Архив</span>
                      ) : (
                        <span className="px-2 py-0.5 bg-green-100 text-green-700 rounded-full text-xs">Активен</span>
                      )}
                    </td>
                    {isAdmin && (
                      <td className="py-3">
                        <div className="flex gap-2">
                          <button
                            onClick={() => openEditModal(p)}
                            className="text-blue-600 hover:text-blue-700 text-sm"
                          >
                            Ред.
                          </button>
                          {!p.is_archived && (
                            <button
                              onClick={() => handleArchive(p)}
                              className="text-gray-500 hover:text-gray-700 text-sm"
                            >
                              Архив
                            </button>
                          )}
                        </div>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Create/Edit Modal */}
      {showModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4" onClick={() => setShowModal(false)}>
          <div className="bg-white rounded-xl shadow-xl max-w-lg w-full" onClick={(e) => e.stopPropagation()}>
            <div className="p-6">
              <h3 className="text-lg font-semibold text-gray-800 mb-4">
                {editingProduct ? "Редактировать товар" : "Новый товар"}
              </h3>

              <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">SKU *</label>
                  <input
                    type="text"
                    value={formSku}
                    onChange={(e) => setFormSku(e.target.value)}
                    disabled={!!editingProduct}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none disabled:bg-gray-100"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Название *</label>
                  <input
                    type="text"
                    value={formName}
                    onChange={(e) => setFormName(e.target.value)}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Штрихкод</label>
                  <input
                    type="text"
                    value={formBarcode}
                    onChange={(e) => setFormBarcode(e.target.value)}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none"
                  />
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Ед. изм.</label>
                    <input
                      type="text"
                      value={formUnit}
                      onChange={(e) => setFormUnit(e.target.value)}
                      className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Мин. остаток</label>
                    <input
                      type="number"
                      value={formMinStock}
                      onChange={(e) => setFormMinStock(e.target.value)}
                      min="0"
                      step="any"
                      className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none"
                    />
                  </div>
                </div>

                <div className="flex gap-3 pt-2">
                  <button
                    type="button"
                    onClick={() => setShowModal(false)}
                    className="flex-1 px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 text-sm font-medium transition"
                  >
                    Отмена
                  </button>
                  <button
                    type="submit"
                    className="flex-1 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition"
                  >
                    {editingProduct ? "Сохранить" : "Создать"}
                  </button>
                </div>
              </form>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
