import urllib.request, json

# 1. Login as admin
req = urllib.request.Request(
    'http://localhost:80/api/v1/auth',
    data=json.dumps({'login': 'admin', 'password': 'admin123'}).encode(),
    headers={'Content-Type': 'application/json'}
)
resp = urllib.request.urlopen(req)
token = json.loads(resp.read().decode())['access_token']
print('1. Admin login OK')

# 2. Create ISSUE operation
issue_data = json.dumps({
    'op_type': 'ISSUE',
    'recipient_id': 1,
    'comment': 'Test issue',
    'items': [{'product_id': 1, 'quantity': 1}]
}).encode()
req2 = urllib.request.Request(
    'http://localhost:80/api/v1/operations',
    data=issue_data,
    headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {token}'}
)
resp2 = urllib.request.urlopen(req2)
op = json.loads(resp2.read().decode())
print(f'2. ISSUE operation created: id={op["id"]}, type={op["op_type"]}')

# 3. Create RETURN operation
return_data = json.dumps({
    'op_type': 'RETURN',
    'recipient_id': 1,
    'comment': 'Test return',
    'items': [{'product_id': 1, 'quantity': 1}]
}).encode()
req3 = urllib.request.Request(
    'http://localhost:80/api/v1/operations',
    data=return_data,
    headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {token}'}
)
resp3 = urllib.request.urlopen(req3)
op2 = json.loads(resp3.read().decode())
print(f'3. RETURN operation created: id={op2["id"]}, type={op2["op_type"]}')

# 4. Check operations list
req4 = urllib.request.Request(
    'http://localhost:80/api/v1/operations',
    headers={'Authorization': f'Bearer {token}'}
)
resp4 = urllib.request.urlopen(req4)
ops = json.loads(resp4.read().decode())
print(f'4. Total operations: {len(ops)}')
for o in ops:
    print(f'   - id={o["id"]}, type={o["op_type"]}')
