import os
import random
import time
from playwright.sync_api import sync_playwright

def execute_channel_action(bot_id: str, channel_url: str, action: str):
    with sync_playwright() as p:
        # Crucial low-memory flags for Render 512MB free tier
        browser = p.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--single-process",
                "--no-zygote",
                "--mute-audio"
            ]
        )
        context = browser.new_context(viewport={"width": 1280, "height": 720})
        page = context.new_page()

        try:
            print(f"[{bot_id}] Opening {channel_url}")
            page.goto(channel_url, timeout=45000)
            time.sleep(random.uniform(2, 4))

            # Auto-clear cookie consent dialog
            try:
                consent = page.locator("button[aria-label*='Accept'], button:has-text('Accept all')").first
                if consent.count() > 0:
                    consent.click()
                    time.sleep(1)
            except Exception:
                pass

            if action == "subscribe":
                sub_btn = page.locator("button[aria-label*='Subscribe'], ytd-subscribe-button-renderer button").first
                if sub_btn.count() > 0:
                    btn_text = sub_btn.inner_text()
                    if "Subscribed" not in btn_text:
                        sub_btn.click()
                        time.sleep(1.5)
                        return {"status": "success", "bot": bot_id, "action": "subscribed"}
                    return {"status": "skipped", "bot": bot_id, "detail": "Already subscribed"}
                return {"status": "failed", "bot": bot_id, "detail": "Subscribe button not found"}

            elif action == "report":
                more_menu = page.locator("button[aria-label*='More actions'], ytd-menu-renderer yt-icon-button").first
                if more_menu.count() > 0:
                    more_menu.click()
                    time.sleep(1)
                    report_opt = page.locator("tp-yt-paper-item:has-text('Report user'), tp-yt-paper-item:has-text('Report')").first
                    if report_opt.count() > 0:
                        report_opt.click()
                        time.sleep(1.5)
                        return {"status": "success", "bot": bot_id, "action": "opened_report_modal"}
                return {"status": "failed", "bot": bot_id, "detail": "Report menu trigger not resolved"}

            return {"status": "invalid_action", "bot": bot_id}

        except Exception as e:
            return {"status": "error", "bot": bot_id, "detail": str(e)}
        finally:
            context.close()
            browser.close()
