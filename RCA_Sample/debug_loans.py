import requests

API_URL = "http://localhost:8000"

def debug_loans():
    # 1. Login to get token
    # Assuming we have a user linked to customer_id=1. 
    # I don't know the password for that user. 
    # But I can use the admin to list all loans and check statuses.
    
    # Login as admin
    admin_login = requests.post(f"{API_URL}/auth/login", json={
        "username": "admin", "password": "adminpassword"
    })
    
    if admin_login.status_code != 200:
        print("Failed to login as admin")
        return

    token = admin_login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Get all loans
    res = requests.get(f"{API_URL}/loans/all", headers=headers)
    if res.status_code != 200:
        print(f"Failed to get loans: {res.text}")
        return

    loans = res.json()
    print(f"Found {len(loans)} total loans.")
    
    for l in loans:
        print(f"Loan ID: {l['id']}, Customer ID: {l['customer_id']}, Status: {l['status']}, Amount: {l['loan_amount']}")

if __name__ == "__main__":
    debug_loans()
