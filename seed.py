import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime, timedelta
from app import create_app
from models import db, User, Category, Ticket, TicketReply, KnowledgeArticle

def seed_database():
    app = create_app()
    with app.app_context():
        db.drop_all()
        db.create_all()
        print("Database schema initialized.")

        # 1. Create Default Categories
        categories = [
            Category(name="Technical Issue", description="Server bugs, UI errors, integration issues, crash reports", icon="Wrench", color="red"),
            Category(name="Billing & Invoicing", description="Payments, receipts, plan upgrades, refund requests", icon="CreditCard", color="emerald"),
            Category(name="Account & Security", description="Passwords, 2FA, SSO, permission settings, user access", icon="ShieldCheck", color="amber"),
            Category(name="Feature Request", description="Product improvements, new feature suggestions, feedback", icon="Sparkles", color="blue"),
            Category(name="General Inquiry", description="Questions about products, documentation, pricing", icon="HelpCircle", color="purple")
        ]
        db.session.add_all(categories)
        db.session.commit()
        print("Categories created.")

        # 2. Create Users
        admin = User(name="Administrator", email="admin@helpdesk.com", role="admin")
        admin.set_password("admin123")

        agent1 = User(name="Sarah Connor (Tech Lead)", email="agent1@helpdesk.com", role="agent")
        agent1.set_password("agent123")

        agent2 = User(name="Alex Rivera (Billing Spec)", email="agent2@helpdesk.com", role="agent")
        agent2.set_password("agent123")

        customer1 = User(name="John Doe", email="customer@helpdesk.com", role="customer")
        customer1.set_password("customer123")

        customer2 = User(name="Emily Watson", email="emily@example.com", role="customer")
        customer2.set_password("customer123")

        db.session.add_all([admin, agent1, agent2, customer1, customer2])
        db.session.commit()
        print("Users created.")

        # 3. Create Knowledge Base Articles
        articles = [
            KnowledgeArticle(
                title="How to Reset Your Account Password",
                category_id=categories[2].id,
                excerpt="Step-by-step instructions to securely reset your forgotten password or change credentials.",
                content="""# Resetting Your Password

If you are unable to log into your account, follow these simple steps:

1. Navigate to the **Sign In** page.
2. Click on the **Forgot Password?** link located below the login input fields.
3. Enter your registered email address and click **Send Verification Link**.
4. Check your email inbox for an automated reset code (check Spam/Junk folders if not seen within 2 minutes).
5. Open the link in your email and enter a new strong password (at least 8 characters long).

If you do not receive the email, please open a support ticket with our Account & Security team.""",
                status="published",
                views=142,
                helpful_count=38,
                author_id=admin.id
            ),
            KnowledgeArticle(
                title="Understanding Refund & Subscription Policies",
                category_id=categories[1].id,
                excerpt="Learn about our 14-day money-back guarantee, invoice downloads, and billing cycles.",
                content="""# Subscription & Refund Policy

We offer transparent billing terms for all our software plans:

### 14-Day Money-Back Guarantee
All new tier subscriptions are eligible for a 100% full refund within 14 days of initial purchase if you are unsatisfied with our service.

### Downloading Invoices
You can view and export PDF receipts for all transactions under **Account Settings -> Billing & Invoices**.

### Plan Cancellations
You can cancel your subscription at any time. Your access will remain active until the conclusion of your current billing cycle.""",
                status="published",
                views=89,
                helpful_count=24,
                author_id=agent2.id
            ),
            KnowledgeArticle(
                title="API Rate Limits and Webhook Configuration",
                category_id=categories[0].id,
                excerpt="Technical documentation covering REST API authentication, rate limits (100 req/min), and webhooks.",
                content="""# REST API & Webhooks

Developers using our REST APIs should adhere to rate limiting standards:

- **Standard Plan Limit**: 100 requests per minute per IP.
- **Enterprise Plan Limit**: 1,000 requests per minute per API Token.

### Authentication
Pass your Bearer token in the request header:
`Authorization: Bearer <your_jwt_token>`

If you encounter HTTP 429 Too Many Requests, implement exponential backoff retry logic.""",
                status="published",
                views=210,
                helpful_count=52,
                author_id=agent1.id
            )
        ]
        db.session.add_all(articles)
        db.session.commit()
        print("Knowledge base articles created.")

        # 4. Create Sample Realistic Tickets
        ticket1 = Ticket(
            ticket_number="TICK-849201",
            customer_id=customer1.id,
            agent_id=agent1.id,
            category_id=categories[0].id,
            subject="Cannot connect to REST API endpoint - HTTP 500 error",
            description="Since this morning, our integration server has been receiving HTTP 500 Internal Server Errors when sending POST payloads to /api/v1/sync. Please check server logs as this is impacting our live workflow.",
            priority="urgent",
            status="in_progress",
            sentiment="negative",
            tags="api,server,bug,urgent",
            created_at=datetime.utcnow() - timedelta(hours=5),
            updated_at=datetime.utcnow() - timedelta(minutes=15)
        )

        ticket2 = Ticket(
            ticket_number="TICK-391024",
            customer_id=customer1.id,
            agent_id=agent2.id,
            category_id=categories[1].id,
            subject="Duplicate charge on monthly subscription invoice #INV-902",
            description="I noticed two identical charges of $49.00 on my credit card statement for invoice #INV-902 on August 15th. Kindly refund the duplicate charge at your earliest convenience.",
            priority="high",
            status="pending_customer",
            sentiment="negative",
            tags="billing,refund,invoice",
            created_at=datetime.utcnow() - timedelta(days=1),
            updated_at=datetime.utcnow() - timedelta(hours=2)
        )

        ticket3 = Ticket(
            ticket_number="TICK-102938",
            customer_id=customer2.id,
            agent_id=agent1.id,
            category_id=categories[3].id,
            subject="Feature Request: Dark mode toggle in user dashboard",
            description="It would be fantastic if the platform supported a native Dark Mode for late night workflow monitoring. The current white background is quite bright when working at night.",
            priority="low",
            status="resolved",
            sentiment="positive",
            tags="feature,ui,suggestion",
            created_at=datetime.utcnow() - timedelta(days=3),
            updated_at=datetime.utcnow() - timedelta(days=1),
            resolved_at=datetime.utcnow() - timedelta(days=1)
        )

        ticket4 = Ticket(
            ticket_number="TICK-554109",
            customer_id=customer2.id,
            agent_id=None,
            category_id=categories[2].id,
            subject="Unable to enable Two-Factor Authentication (2FA)",
            description="When I scan the QR code with Google Authenticator, the verification code generated is rejected as invalid. Need help resetting my 2FA setup.",
            priority="medium",
            status="open",
            sentiment="neutral",
            tags="security,2fa,login",
            created_at=datetime.utcnow() - timedelta(hours=1),
            updated_at=datetime.utcnow() - timedelta(hours=1)
        )

        db.session.add_all([ticket1, ticket2, ticket3, ticket4])
        db.session.commit()

        # Add replies
        reply1 = TicketReply(
            ticket_id=ticket1.id,
            user_id=agent1.id,
            message="Hello John,\n\nOur engineering team is actively investigating the HTTP 500 error on /api/v1/sync. We identified a temporary database lock during peak sync times. A fix is being deployed in 20 minutes.",
            is_internal=False,
            created_at=datetime.utcnow() - timedelta(hours=2)
        )
        reply1_internal = TicketReply(
            ticket_id=ticket1.id,
            user_id=agent1.id,
            message="Internal Note: Escalated to DevOps team. DB connection pool exhausted.",
            is_internal=True,
            created_at=datetime.utcnow() - timedelta(hours=2, minutes=5)
        )
        reply2 = TicketReply(
            ticket_id=ticket2.id,
            user_id=agent2.id,
            message="Hello John,\n\nThank you for reaching out! We have processed a refund of $49.00 back to your card. Please allow 3 to 5 business days for your bank to post the credit.",
            is_internal=False,
            created_at=datetime.utcnow() - timedelta(hours=2)
        )

        db.session.add_all([reply1, reply1_internal, reply2])
        db.session.commit()
        print("Sample tickets and replies created successfully.")

if __name__ == '__main__':
    seed_database()
