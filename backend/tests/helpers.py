"""Small helpers for API tests."""

PRIYA = "9876543210"
RAHUL = "9123456780"
ADMIN_EMAIL = "admin@demo.store"
ADMIN_PASSWORD = "test-admin-password"  # set by the `seeded` fixture


def sign_in(api, phone: str = PRIYA) -> dict[str, str]:
    """OTP sign-in in demo mode; returns the Authorization header."""
    code = api.post("/api/v1/auth/otp/request", json={"phone": phone}).json()["demo_code"]
    token = api.post("/api/v1/auth/otp/verify", json={"phone": phone, "code": code}).json()
    return {"Authorization": f"Bearer {token['access_token']}"}


def admin(api) -> dict[str, str]:
    body = {"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    token = api.post("/api/v1/admin/auth/login", json=body).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
