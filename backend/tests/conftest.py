import os
import tempfile
from collections.abc import Generator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy import text

BACKEND_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_DIR / ".env")

test_database_url = os.getenv("TEST_DATABASE_URL")
if not test_database_url:
    raise RuntimeError("TEST_DATABASE_URL must be set for isolated backend tests.")

# Point the application at the isolated test database before importing the app.
os.environ["DATABASE_URL"] = test_database_url
os.environ.setdefault("CORS_ORIGINS", "http://localhost:3000")
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret-key-with-sufficient-length")
# Keep automated tests independent of live Google and Brevo credentials in backend/.env.
os.environ["GOOGLE_CLIENT_ID"] = ""
os.environ["GOOGLE_CLIENT_SECRET"] = ""
os.environ["BREVO_API_KEY"] = ""
os.environ["BREVO_SENDER_EMAIL"] = ""
os.environ["BREVO_SENDER_NAME"] = "UrbanCart"
# Keep automated tests independent of live Razorpay credentials in backend/.env.
os.environ["RAZORPAY_KEY_ID"] = ""
os.environ["RAZORPAY_KEY_SECRET"] = ""
os.environ["RAZORPAY_WEBHOOK_SECRET"] = ""
os.environ["RAZORPAY_MODE"] = "test"
os.environ["MEDIA_BACKEND"] = "local"
os.environ["MEDIA_ROOT"] = tempfile.mkdtemp(prefix="urbancart-test-media-")
os.environ["LOW_STOCK_THRESHOLD"] = "5"

from app.common.rate_limit import reset_rate_limiter  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.core.database import Base, engine  # noqa: E402
from app.core.email import MemoryEmailSender, set_email_sender  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.addresses import models as address_models  # noqa: F401,E402
from app.modules.auth import models as auth_models  # noqa: F401,E402
from app.modules.cart import models as cart_models  # noqa: F401,E402
from app.modules.catalog import models as catalog_models  # noqa: F401,E402
from app.modules.coupons import models as coupon_models  # noqa: F401,E402
from app.modules.inventory import models as inventory_models  # noqa: F401,E402
from app.modules.notifications import models as notification_models  # noqa: F401,E402
from app.modules.orders import models as order_models  # noqa: F401,E402
from app.modules.payments import models as payment_models  # noqa: F401,E402
from app.modules.returns import models as return_models  # noqa: F401,E402
from app.modules.reviews import models as review_models  # noqa: F401,E402
from app.modules.users import models as user_models  # noqa: F401,E402
from app.modules.wishlist import models as wishlist_models  # noqa: F401,E402

get_settings.cache_clear()


def _upgrade_test_database() -> None:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", test_database_url)
    command.upgrade(config, "head")


@pytest.fixture(scope="session", autouse=True)
def prepare_test_database() -> Generator[None, None, None]:
    _upgrade_test_database()
    yield


@pytest.fixture
def mailbox() -> Generator[MemoryEmailSender, None, None]:
    sender = MemoryEmailSender()
    set_email_sender(sender)
    yield sender
    set_email_sender(None)


@pytest.fixture(autouse=True)
def clean_test_database(mailbox: MemoryEmailSender) -> Generator[None, None, None]:
    reset_rate_limiter()
    mailbox.messages.clear()
    with engine.begin() as connection:
        connection.execute(
            text(
                "TRUNCATE TABLE notification_events, return_audit_events, return_items, return_requests, reviews, "
                "payment_audit_events, payment_refunds, payment_webhook_events, coupon_redemptions, payments, order_status_events, inventory_reservations, "
                "order_items, orders, addresses, cart_items, carts, wishlist_items, wishlists, coupons, "
                "inventory_movements, store_settings, product_images, product_variants, products, categories, "
                "password_reset_tokens, email_otps, pending_google_links, "
                "oauth_states, oauth_accounts, refresh_tokens, users RESTART IDENTITY CASCADE"
            )
        )
        connection.execute(text("INSERT INTO store_settings (id, low_stock_threshold) VALUES (1, 5)"))
    yield
    reset_rate_limiter()


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def csrf_headers(client: TestClient) -> dict[str, str]:
    response = client.get("/api/v1/auth/csrf")
    assert response.status_code == 200
    token = response.json()["csrf_token"]
    return {"X-CSRF-Token": token}
