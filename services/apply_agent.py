import asyncio
import logging
import os
import sys
import webbrowser
from typing import Dict, Any
import httpx
from models import ApplyRequest

logger = logging.getLogger(__name__)

class ApplyAgent:
    def __init__(self):
        self.active_applications: Dict[str, Dict[str, Any]] = {}

    async def apply_to_job(self, request: ApplyRequest) -> Dict[str, Any]:
        """
        Fast responsive Apply Agent that triggers n8n Webhook workflows and launches Playwright
        browser automation without hanging or blocking the frontend UI modal.
        """
        app_id = f"app-{request.job_id}"
        logs = [
            "🤖 Initializing AI Apply Agent...",
            f"📍 Target Platform: {request.source or 'Direct'}",
            f"🔗 Target Job URL: {request.job_url}",
            f"👤 Applicant: {request.applicant_name} ({request.applicant_email})"
        ]

        # Step 1: Fast n8n Webhook Dispatch (Option 2 Integration)
        n8n_webhook_url = os.getenv("N8N_WEBHOOK_URL", "http://localhost:5678/webhook-test/fc70cd9e-4855-4314-84a9-43328114a702")
        n8n_success = False

        if n8n_webhook_url:
            logs.append(f"📡 Triggering n8n Webhook: {n8n_webhook_url}")
            try:
                payload = {
                    "event": "JOB_APPLICATION_REQUEST",
                    "candidate": {
                        "full_name": request.applicant_name,
                        "email": request.applicant_email,
                        "phone": request.applicant_phone
                    },
                    "job": {
                        "id": request.job_id,
                        "url": request.job_url,
                        "source": request.source
                    },
                    "auto_submit": request.auto_submit
                }
                # Fast 2.5s connection timeout so frontend UI never hangs
                async with httpx.AsyncClient(timeout=2.5) as client:
                    response = await client.post(n8n_webhook_url, json=payload)
                    if response.status_code in (200, 201):
                        logs.append("✅ n8n Webhook workflow triggered successfully!")
                        n8n_success = True
                    else:
                        logs.append(f"⚠️ n8n Webhook responded with HTTP {response.status_code}")
            except Exception as n8n_err:
                logs.append(f"ℹ️ n8n Webhook status: n8n server offline or starting ({str(n8n_err)[:60]})")

        # Step 2: Playwright Execution / Direct Link Launch
        logs.append("⚡ Checking Playwright browser engine...")
        
        playwright_installed = False
        try:
            import playwright.async_api
            playwright_installed = True
        except ImportError:
            playwright_installed = False

        if playwright_installed:
            logs.append("🌐 Playwright engine active. Launching background application task...")
            # Schedule Playwright in background so response returns instantly to UI
            asyncio.create_task(self._run_playwright_background(request, app_id))
            status_text = "n8n Webhook & Agent Active" if n8n_success else "Agent Running"
        else:
            logs.append("⚠️ Playwright Chromium browser binaries not installed on this system.")
            logs.append("💡 Fix: Run 'playwright install chromium' in terminal.")
            logs.append("🔗 Opening direct job application URL in browser...")
            try:
                webbrowser.open(request.job_url)
            except Exception:
                pass
            status_text = "n8n Webhook Triggered" if n8n_success else "Direct Link Opened"

        self.active_applications[app_id] = {
            "status": status_text,
            "job_id": request.job_id,
            "job_url": request.job_url,
            "source": request.source,
            "applicant": request.applicant_name,
            "logs": logs
        }

        return self.active_applications[app_id]

    async def _run_playwright_background(self, request: ApplyRequest, app_id: str):
        """Runs Playwright browser navigation asynchronously in background."""
        try:
            import playwright.async_api as p_api
            async with p_api.async_playwright() as p:
                browser = await p.chromium.launch(
                    headless=True,
                    args=["--disable-gpu", "--no-sandbox", "--disable-setuid-sandbox"]
                )
                context = await browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
                )
                page = await context.new_page()
                await page.goto(request.job_url, timeout=15000, wait_until="domcontentloaded")
                
                # Check for Apply buttons
                apply_selectors = ["button:has-text('Apply')", "a:has-text('Apply')", ".jobs-apply-button"]
                for sel in apply_selectors:
                    try:
                        elem = page.locator(sel).first
                        if await elem.is_visible(timeout=1000):
                            await elem.click(timeout=2000)
                            break
                    except Exception:
                        continue

                await browser.close()
        except Exception as e:
            logger.info(f"Background Playwright note: {e}")

    def get_status(self, app_id: str) -> Dict[str, Any]:
        return self.active_applications.get(app_id, {"status": "Not Found", "logs": []})


apply_agent = ApplyAgent()
