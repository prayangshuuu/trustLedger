#!/usr/bin/env node
/**
 * Playwright web app smoke test for TrustLedger.
 * Opens web app → logs in as Moon → submits data → verifies score reveal.
 */
import { resolve } from 'path';

const BASE_URL = process.env.BASE_URL || 'http://127.0.0.1:8000/app';

async function main() {
  const { chromium } = await import('../apps/dashboard/node_modules/playwright/index.mjs');
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({
    viewport: { width: 393, height: 785 },
    deviceScaleFactor: 2,
  });

  try {
    // 1. Open Borrower Web App
    await page.goto(`${BASE_URL}/`, { waitUntil: 'networkidle', timeout: 30000 });
    await page.waitForTimeout(2000);

    // 2. Demo personas are behind a switch
    const tid = (id) => page.getByTestId(id);
    await tid('try_demo_switch').click({ timeout: 15000 });
    await tid('persona_moon').click({ timeout: 15000 });

    // 3. Consent Screen
    await page.waitForURL(url => url.pathname.includes('/consent'), { timeout: 10000 });
    for (const source of ['sms', 'bills']) {
      const box = tid(`consent_${source}`);
      if ((await box.getAttribute('aria-checked')) !== 'true') await box.click();
    }
    await tid('consent_continue').click();

    // 4. Connect Data Screen
    await page.waitForURL(url => url.pathname.includes('/connect'), { timeout: 10000 });
    await tid('import_sms').click();
    await page.getByText('টি এসএমএস প্রস্তুত').waitFor({ timeout: 15000 });
    await tid('upload_bill').click();
    await page.getByText('বিল পড়া হয়েছে').waitFor({ timeout: 30000 });
    await tid('get_score').click();

    // 5. Verify Score Reveal
    await page.waitForURL(url => url.pathname.includes('/score'), { timeout: 35000 });
    await page.waitForTimeout(2000);

    console.log('✓ Web smoke test passed: Moon flow completed and reached /score');
    await browser.close();
    process.exit(0);
  } catch (err) {
    console.error('✗ Web smoke test failed:', err);
    await browser.close();
    process.exit(1);
  }
}

main();
