import urllib.request
import json

# Test login
url = "http://localhost:80/api/v1/auth"
data = json.dumps({"login": "admin", "password": "admin123"}).encode()
req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
resp = urllib.request.urlopen(req)
token = json.loads(resp.read())["access_token"]

# Test create RECEIPT operation
url = "http://localhost:80/api/v1/operations"
body = {
    "op_type": "RECEIPT",
    "items": [{"product_id": 1, "quantity": 5}],
    "warehouse_id": 1,
    "comment": "Test receipt"
}
data = json.dumps(body).encode()
req = urllib.request.Request(url, data=data, headers={
    "Content-Type": "application/json",
    "Authorization": f"Bearer {token}"
}, method="POST")
resp = urllib.request.urlopen(req)
result = json.loads(resp.read())
print(f"RECEIPT OK!")
print(json.dumps(result, indent=2, ensure_ascii=False))
