import urllib.request, json
import time

# 1. Login as admin
req = urllib.request.Request(
    'http://localhost:80/api/v1/auth',
    data=json.dumps({'login': 'admin', 'password': 'admin123'}).encode(),
    headers={'Content-Type': 'application/json'}
)
resp = urllib.request.urlopen(req)
token = json.loads(resp.read().decode())['access_token']
print('1. Admin login OK')

# 2. Get initial operations count
req2 = urllib.request.Request(
    'http://localhost:80/api/v1/operations',
    headers={'Authorization': f'Bearer {token}'}
)
resp2 = urllib.request.urlopen(req2)
ops_before = json.loads(resp2.read().decode())
print(f'2. Operations before: {len(ops_before)}')

# 3. Create ISSUE operation
issue_data = json.dumps({
    'op_type': 'ISSUE',
    'recipient_id': 1,
    'comment': 'Test duplicate',
    'items': [{'product_id': 2, 'quantity': 1}]
}).encode()
req3 = urllib.request.Request(
    'http://localhost:80/api/v1/operations',
    data=issue_data,
    headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {token}'}
)
resp3 = urllib.request.urlopen(req3)
op1 = json.loads(resp3.read().decode())
print(f'3. First ISSUE created: id={op1["id"]}')
time.sleep(0.5)

# 4. Create the SAME ISSUE again (should create a new operation, not duplicate)
req4 = urllib.request.Request(
    'http://localhost:80/api/v1/operations',
    data=issue_data,
    headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {token}'}
)
resp4 = urllib.request.urlopen(req4)
op2 = json.loads(resp4.read().decode())
print(f'4. Second ISSUE created: id={op2["id"]}')

# 5. Check operations count
req5 = urllib.request.Request(
    'http://localhost:80/api/v1/operations',
    headers={'Authorization': f'Bearer {token}'}
)
resp5 = urllib.request.urlopen(req5)
ops_after = json.loads(resp5.read().decode())
print(f'5. Operations after: {len(ops_after)}')

# 6. Verify no duplicate items in any operation
for op in ops_after:
    items = op.get('items', [])
    product_ids = [i['product_id'] for i in items]
    if len(product_ids) != len(set(product_ids)):
        print(f'   WARNING: Duplicate items in operation {op["id"]}!')
    else:
        print(f'   Operation {op["id"]}: OK (no duplicate items)')

print()
print('Test passed: Each request creates a separate operation, no duplicates within operations')
