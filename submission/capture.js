// Capture real UI screenshots by driving the live app (frontend :8081 + backend :8000).
// Reuses the Playwright install from the npx cache.
const PW = "/home/ritesh/.npm/_npx/31e32ef8478fbf80/node_modules/playwright";
const { chromium } = require(PW);

const BASE = "http://localhost:8081";
const OUT = "/home/ritesh/Downloads/Cold-to-Closed-26/submission/screenshots";

async function main() {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({
    viewport: { width: 440, height: 900 },
    deviceScaleFactor: 2,
  });
  const page = await ctx.newPage();
  const shots = [];

  async function shot(name) {
    await page.waitForTimeout(900);
    await page.screenshot({ path: `${OUT}/${name}.png` });
    shots.push(name);
    console.log("captured", name);
  }

  async function home() {
    await page.goto(`${BASE}/`, { waitUntil: "networkidle" });
    await page.waitForTimeout(1000);
  }

  async function reorderBy(re) {
    await home();
    const card = page
      .locator("article,div")
      .filter({ hasText: re })
      .filter({ has: page.getByRole("button", { name: /Reorder/i }) })
      .last();
    await card.getByRole("button", { name: /Reorder/i }).first().click();
    await page.waitForURL("**/review", { timeout: 8000 });
  }

  try {
    // 1. Home — "Your usuals"
    await home();
    await shot("01-home-usuals");

    // 2. Happy-path review (top usual = Annapurna o_100)
    await page.getByRole("button", { name: /Reorder/i }).first().click();
    await page.waitForURL("**/review", { timeout: 8000 });
    await shot("02-review-happy-path");

    // 3. Confirmation
    await page.getByRole("button", { name: /Place order/i }).click();
    await page.waitForURL("**/confirmation", { timeout: 8000 });
    await shot("03-confirmation");

    // 4. Edge case — address unserviceable (Green Bowl o_104)
    try {
      await reorderBy("Green Bowl");
      await shot("04-edge-address-unserviceable");
    } catch (e) { console.log("skip 04:", e.message); }

    // 5. Edge case — payment expired (Tandoor House o_105)
    try {
      await reorderBy("Tandoor House");
      await shot("05-edge-payment-expired");
    } catch (e) { console.log("skip 05:", e.message); }

    // 6. Edge case — item unavailable w/ substitute (Spice Route closed -> schedule)
    try {
      await reorderBy("Spice Route");
      await shot("06-edge-restaurant-closed");
    } catch (e) { console.log("skip 06:", e.message); }

    // 7. Stats / dashboard
    await page.goto(`${BASE}/dashboard`, { waitUntil: "networkidle" });
    await shot("07-stats");

    // 8. Orders / history
    await page.goto(`${BASE}/history`, { waitUntil: "networkidle" });
    await shot("08-orders-history");
  } catch (e) {
    console.error("ERROR:", e.message);
  } finally {
    await browser.close();
    console.log("DONE:", shots.length, "screenshots");
  }
}

main();
