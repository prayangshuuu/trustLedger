// Real upload flow with live AI: register, upload an SMS backup and a Bangla bill photo, correct
// the bill, get a decision. Needs a running non-demo server:
//   make start PORT=8002    then    BASE=http://localhost:8002 node apps/borrower/tests/live_upload.mjs
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import { mkdtempSync, readdirSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "../../..");
const { chromium } = createRequire(join(root, "apps/dashboard/package.json"))("playwright");
const BASE = process.env.BASE ?? "http://localhost:8000";
const SHOTS = process.env.SHOTS;
const user = process.env.EVAL_USER ?? "live_user_05"; // Bangla messages, all-Bangla bill
const dir = mkdtempSync(join(tmpdir(), "tl-upload-"));
execFileSync("uv", ["run", "python", "-c", `
import sys, pathlib
sys.path[:0] = [".", "backend"]
from evals.live.synthetic_generator import generate_synthetic_cohort
u = next(u for u in generate_synthetic_cohort() if u["user_id"] == sys.argv[1])
pathlib.Path(sys.argv[2], u["export_name"]).write_text(u["export"], encoding="utf-8")
`, user, dir], { cwd: root, env: { ...process.env, LLM_MODE: "mock" } });
const sms = join(dir, readdirSync(dir)[0]);

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 420, height: 900 } });
page.setDefaultTimeout(120_000);
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
const id = (x) => page.getByTestId(x);
const started = Date.now();
const ok = (m) => console.log(`  ok ${((Date.now() - started) / 1000).toFixed(0)}s ${m}`);
async function upload(button, file, path) {
  const chooser = page.waitForEvent("filechooser");
  await id(button).click();
  const reply = page.waitForResponse((r) => r.url().includes(path) && r.request().method() === "POST");
  await (await chooser).setFiles(file);
  const res = await reply;
  if (!res.ok()) throw new Error(`${path}: ${res.status()} ${await res.text()}`);
}
const shot = async (name) => SHOTS && page.screenshot({ path: join(SHOTS, `${name}.png`), fullPage: true });
try {
  await page.goto(`${BASE}/app/register`);
  await page.locator("[name=username]").fill(`up${Date.now()}`);
  await page.locator("[name=password]").fill("upload-test-passphrase");
  for (const [i, v] of ["F", "urban", "Dhaka"].entries()) await page.locator("select").nth(i).selectOption(v);
  await page.locator("form button.btn-filled, form button[type=submit]").first().click();
  await page.waitForURL("**/dashboard");
  await page.locator("[name=amount]").fill("9000");
  await page.locator("form button.btn-filled, form button[type=submit]").first().click();
  await page.waitForURL("**/consent");
  for (const s of ["sms", "bills", "recharge", "ocr"]) {
    if ((await id(`consent_${s}`).getAttribute("aria-checked")) !== "true") await id(`consent_${s}`).click();
  }
  await id("consent_continue").click();
  await page.waitForURL("**/connect");
  ok("registered, consent given");
  await upload("sms_txt", sms, "/upload/sms");
  ok("SMS export read");
  await upload("pick_photo", join(root, `evals/live/images/${user}.jpg`), "/documents");
  ok("bill photo read");
  await shot("upload_connect");
  await id("get_score").click();
  await page.waitForURL("**/review");
  await shot("upload_review");
  await id("edit_bill_0").click();
  await id("bill_amount").fill("1405");
  await shot("upload_edit_bill");
  await id("save_bill").click();
  const sent = page.waitForRequest((r) => r.url().includes("/upload/confirm"));
  await id("confirm_review").click();
  const body = (await sent).postDataJSON();
  if (body.bill_records[0].amount_bdt !== 1405) throw new Error("the corrected amount was not sent");
  ok(`corrected bill sent with ${body.transactions.length} transactions`);
  await page.waitForURL("**/score");
  await id("band_chip").waitFor();
  await page.waitForTimeout(2500);
  await shot("upload_score");
  ok(`decision shown: ${(await page.locator("main, body").first().innerText()).match(/[0-9০-৯]{3}/)?.[0]}`);
  await id("see_reasons").click();
  await page.waitForTimeout(800);
  await shot("upload_reasons");
  if (errors.length) throw new Error(errors.join("; "));
  ok("no browser errors");
} catch (e) {
  await shot("upload_fail");
  console.error("FAIL", e.message, errors);
  process.exitCode = 1;
} finally {
  await browser.close();
}
