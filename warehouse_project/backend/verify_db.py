"""Проверка восстановленной БД."""
import os
import asyncio
import psycopg

async def main():
    conn = psycopg.connect("postgresql://warehouse_user:warehouse_secret@localhost:5432/warehouse")
    
    print("=== warehouses ===")
    for r in conn.execute("SELECT * FROM warehouses ORDER BY id"):
        print(r)
    
    print("\n=== users ===")
    for r in conn.execute("SELECT id, login, role FROM users ORDER BY id"):
        print(r)
    
    print("\n=== products with balances ===")
    for r in conn.execute("""
        SELECT p.id, p.name, w.name as warehouse, sb.quantity 
        FROM stock_balances sb 
        JOIN products p ON p.id = sb.product_id 
        JOIN warehouses w ON w.id = sb.warehouse_id 
        ORDER BY p.id, w.id
    """):
        print(r)
    
    conn.close()
    print("\n[OK] DB verified")

if os.name == "nt":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

asyncio.run(main())
