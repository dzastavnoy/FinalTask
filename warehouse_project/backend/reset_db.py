import psycopg

conn = psycopg.connect('postgresql://warehouse_user:warehouse_secret@localhost:5432/warehouse')
cur = conn.cursor()
cur.execute('DROP TABLE IF EXISTS schema_migrations, stock_operation_items, stock_operations, stock_balances, recipients, products, users, warehouses CASCADE')
conn.commit()
print('DB reset')
conn.close()
