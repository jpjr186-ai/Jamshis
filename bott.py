import asyncio
import json
from playwright.async_api import async_playwright
from telegram import Bot

# ==============================
# تنظیمات
# ==============================
TOKEN = "7917012139:AAFyIs4pkkq7kbXpG4YE1sJs-2ImZT9EYA8"
CHANNEL_ID = "@AfghanistanForexUpdates"
TARGET_URL = "https://sarafi.af/fa/exchange-rates/sarai-shahzada"
CHECK_INTERVAL = 60
CHROME_PATH = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe"

bot = Bot(token=TOKEN)

CURRENCY_KEYWORDS = {
    "دالر امریکا": ["دالر", "دلار", "USD"],
    "تومان": ["تومان"],
    "پوند انگلیس": ["پوند"],
    "روپیه پاکستان": ["پاکستان"],
    "درهم امارات": ["درهم"],
    "دالر استرالیا": ["استرالیا"],
    "لیره ترکیه": ["لیره"],
    "روپیه هند": ["هند"]
}

ORDER = list(CURRENCY_KEYWORDS.keys())

last_rates = None


# ==============================
# گرفتن نرخ‌ها
# ==============================
async def get_rates():
    rates = {}

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                executable_path=CHROME_PATH,
                headless=True
            )

            page = await browser.new_page()
            await page.goto(TARGET_URL, timeout=60000)
            await page.wait_for_selector("table")

            rows = await page.query_selector_all("table tr")

            for row in rows:
                cells = await row.query_selector_all("td")

                if len(cells) >= 3:
                    try:
                        name = (await cells[0].inner_text()).strip()
                        sell = (await cells[1].inner_text()).strip()
                        buy = (await cells[2].inner_text()).strip()

                        for currency, keywords in CURRENCY_KEYWORDS.items():
                            if currency not in rates:
                                for key in keywords:
                                    if key in name:
                                        rates[currency] = {
                                            "buy": buy,
                                            "sell": sell
                                        }
                                        break
                    except:
                        continue

            await browser.close()

    except Exception as e:
        print("Fetch error:", e)

    return rates


# ==============================
# ارسال هنگام تغییر
# ==============================
async def monitor_rates():
    global last_rates

    print("Bot is monitoring changes...")

    while True:
        current_rates = await get_rates()

        if not current_rates:
            print("No data found.")
            await asyncio.sleep(CHECK_INTERVAL)
            continue

        # تبدیل به رشته برای مقایسه دقیق
        current_json = json.dumps(current_rates, sort_keys=True)

        if last_rates != current_json:
            message = "💱 #نرخ_ارز #سرای_شهزاده #کابل\n\n"

            for currency in ORDER:
                if currency in current_rates:
                    buy = current_rates[currency]["buy"]
                    sell = current_rates[currency]["sell"]
                    hashtag = currency.replace(" ", "_")

                    message += (
                        f"#{hashtag}\n"
                        f"خرید : {buy} AFN\n"
                        f"فروش : {sell} AFN\n"
                        f"━━━━━━━━━━━━━━\n"
                    )

            try:
                await bot.send_message(
                    chat_id=CHANNEL_ID,
                    text=message
                )
                print("Change detected — message sent ✅")
                last_rates = current_json
            except Exception as e:
                print("Send error:", e)
        else:
            print("No change.")

        await asyncio.sleep(CHECK_INTERVAL)


# ==============================
# اجرا
# ==============================
async def main():
    await monitor_rates()


if __name__ == "__main__":
    asyncio.run(main())
