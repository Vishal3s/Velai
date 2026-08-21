import sys
import asyncio
import os
from services.email_service import EmailService
from models import JobPost

async def test_email_delivery(to_email: str):
    print("=" * 60)
    print(f"🧪 Testing JobAgent Email Delivery to: {to_email}")
    print("=" * 60)

    # Sample job post for testing
    sample_jobs = [
        JobPost(
            id="test-job-1",
            title="Senior Python & AI Engineer",
            company="Tech Corp International",
            location="Bengaluru, India (Hybrid)",
            is_remote=False,
            is_hybrid=True,
            description="We are seeking an experienced AI & Python Developer to build scalable agentic solutions.",
            salary="₹18 - ₹28 LPA",
            experience_required="3-6 Yrs",
            job_url="https://www.naukri.com",
            source="Naukri",
            skills=["Python", "FastAPI", "AI Agents", "Playwright"],
            posted_date="Just Now",
            apply_type="Easy Apply"
        ),
        JobPost(
            id="test-job-2",
            title="Full Stack Software Engineer",
            company="Global Innovation Labs",
            location="Remote",
            is_remote=True,
            description="Join our global remote team working on modern web application architectures.",
            salary="$110,000 - $145,000 USD",
            experience_required="2-5 Yrs",
            job_url="https://remoteok.com",
            source="RemoteOK",
            skills=["React", "Node.js", "Python", "Cloud"],
            posted_date="1 hr ago",
            apply_type="Direct Portal"
        )
    ]

    # Trigger test email send
    success = await EmailService.send_job_notification(
        to_email=to_email,
        role="Python & Full Stack Developer",
        jobs=sample_jobs,
        unsubscribe_token="test-unsubscribe-token-12345"
    )

    if success:
        print("\n✅ TEST COMPLETED SUCCESSFULLY!")
        print("Check your terminal logs above or your inbox if SMTP credentials are configured.")
    else:
        print("\n❌ EMAIL TEST FAILED. Check credentials and error logs.")

if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "test@example.com"
    asyncio.run(test_email_delivery(target))
