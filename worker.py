import asyncio
import os
import random
from playwright.async_api import async_playwright

SESSION_DIR = "sessions"

async def execute_channel_action(bot_id: str, channel_url: str, action: str):
    session_file = os.path.join(SESSION_DIR, f"{bot_id}.json")
    has_session = os.path.exists(session_file)

    async with async_playwright() as p:
        # Launch Chromium with anti-detection flags and memory bounds
        browser = await p.chromium.launch(
            headless=True,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage"
            ]
        )
        
        # Load authenticated session if present; fallback to guest
        if has_session:
            context = await browser.new_context(
                storage_state=session_file,
                viewport={"width": 1280, "height": 720}
            )
        else:
            context = await browser.new_context(
                viewport={"width": 1280, "height": 720}
            )
            
        page = await context.new_page()

        try:
            print(f"[{bot_id}] Accessing target: {channel_url}")
            await page.goto(channel_url, timeout=60000)
            await asyncio.sleep(random.uniform(2, 4))

            # Auto-clear cookie consent banners if rendered
            try:
                consent = page.locator("button[aria-label*='Accept'], button:has-text('Accept all')")
                if await consent.count() > 0:
                    await consent.first.click()
                    await asyncio.sleep(1)
            except Exception:
                pass

            if action == "subscribe":
                sub_btn = page.locator("button[aria-label*='Subscribe'], ytd-subscribe-button-renderer button").first
                if await sub_btn.count() > 0:
                    btn_text = await sub_btn.inner_text()
                    if "Subscribed" not in btn_text:
                        await sub_btn.click()
                        await asyncio.sleep(1.5)
                        return {"status": "success", "bot": bot_id, "action": "subscribed"}
                    else:
                        return {"status": "skipped", "bot": bot_id, "detail": "Already subscribed"}
                return {"status": "failed", "bot": bot_id, "detail": "Subscribe button element not found"}

            elif action == "report":
                more_menu = page.locator("button[aria-label*='More actions'], ytd-menu-renderer yt-icon-button").first
                if await more_menu.count() > 0:
                    await more_menu.click()
                    await asyncio.sleep(1)

                    report_opt = page.locator("tp-yt-paper-item:has-text('Report user'), tp-yt-paper-item:has-text('Report')")
                    if await report_opt.count() > 0:
                        await report_opt.first.click()
                        await asyncio.sleep(2)
                        return {"status": "success", "bot": bot_id, "action": "opened_report_modal"}
                return {"status": "failed", "bot": bot_id, "detail": "Report action trigger not found"}

            return {"status": "invalid_action", "bot": bot_id}

        except Exception as e:
            return {"status": "error", "bot": bot_id, "detail": str(e)}
        finally:
            await context.close()
            await browser.close()
