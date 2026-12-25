// Renders evals/live/images/bills.json into photo-like JPEGs (real Bangla shaping, tilt, shadow, blur).
//   uv run python evals/live/synthetic_generator.py && node evals/live/render_bills.mjs
import { createRequire } from "node:module";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, "../..");
const { chromium } = createRequire(join(root, "apps/dashboard/package.json"))("playwright");
const font = readFileSync(join(root, "apps/borrower/public/fonts/HindSiliguri-Regular.ttf")).toString("base64");
const specs = JSON.parse(readFileSync(join(here, "images/bills.json"), "utf8"));

const bn = (s) => String(s).replace(/\d/g, (d) => "০১২৩৪৫৬৭৮৯"[d]);
const money = (v) => v.toLocaleString("en-IN", { minimumFractionDigits: 2 });
const names = {
  DESCO: "Dhaka Electric Supply Company Ltd. (DESCO)|ঢাকা ইলেকট্রিক সাপ্লাই কোম্পানি লিমিটেড (ডেসকো)|বিদ্যুৎ",
  DPDC: "Dhaka Power Distribution Company Ltd. (DPDC)|ঢাকা পাওয়ার ডিস্ট্রিবিউশন কোম্পানি লিমিটেড (ডিপিডিসি)|বিদ্যুৎ",
  BREB: "Bangladesh Rural Electrification Board (BREB)|বাংলাদেশ পল্লী বিদ্যুতায়ন বোর্ড (BREB)|বিদ্যুৎ",
  NESCO: "Northern Electricity Supply Company (NESCO)|নর্দান ইলেকট্রিসিটি সাপ্লাই কোম্পানি (নেসকো)|বিদ্যুৎ",
  TITAS: "Titas Gas Transmission & Distribution (TITAS)|তিতাস গ্যাস ট্রান্সমিশন অ্যান্ড ডিস্ট্রিবিউশন (TITAS)|গ্যাস",
  WASA: "Dhaka WASA|ঢাকা পানি সরবরাহ ও পয়ঃনিষ্কাশন কর্তৃপক্ষ (ঢাকা ওয়াসা)|পানি",
};

function rows(b) {
  const [y, m, d] = b.due_date.split("-");
  const vat = Math.round((b.amount_bdt * 0.05) * 100) / 100;
  const late = Math.round(b.amount_bdt * 1.05);
  if (b.layout === 0) // English
    return [["Customer Name", b.customer], ["Account No.", b.account], ["Bill Month", b.bill_month],
      ["Net Bill", money(b.amount_bdt - vat)], ["VAT (5%)", money(vat)], ["*Total Payable (Tk)", money(b.amount_bdt)],
      ["Due Date", `${d}/${m}/${y}`], ["Payable after due date", money(late)]];
  if (b.layout === 1) // Bangla words and digits
    return [["গ্রাহকের নাম", b.customer], ["হিসাব নম্বর", bn(b.account)], ["বিলের মাস", "সেপ্টেম্বর ২০২৬"],
      ["নিট বিল", bn(money(b.amount_bdt - vat))], ["ভ্যাট (৫%)", bn(money(vat))], ["*সর্বমোট প্রদেয় (টাকা)", bn(money(b.amount_bdt))],
      ["পরিশোধের শেষ তারিখ", bn(`${d}/${m}/${y}`)], ["বিলম্ব মাশুলসহ", bn(money(late))]];
  return [["গ্রাহক / Customer", b.customer], ["Account", b.account], ["বিল মাস / Month", b.bill_month],
    ["Net", money(b.amount_bdt - vat)], ["ভ্যাট / VAT", money(vat)], ["*মোট / Total Tk", money(b.amount_bdt)],
    ["শেষ তারিখ / Last date", `${d} Oct ${y}`], ["Late total", money(late)]];
}

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 900, height: 1150 } });
for (const [i, b] of specs.entries()) {
  const [en, bangla, kind] = names[b.provider].split("|");
  const title = b.layout === 0 ? `${en}<small>ELECTRONIC UTILITY BILL</small>`
    : b.layout === 1 ? `${bangla}<small>${kind} বিল</small>` : `${bangla}<small>${en}</small>`;
  const stamp = b.paid ? `<div class="stamp">${b.layout === 1 ? "পরিশোধিত" : "PAID"}</div>` : "";
  const tilt = [-3, 2, -1.5, 4][i % 4];
  await page.setContent(`<style>
    @font-face{font-family:HS;src:url(data:font/ttf;base64,${font})}
    body{margin:0;background:linear-gradient(120deg,#6b5a48,#a08a70);font-family:HS;height:1150px;overflow:hidden}
    .p{position:absolute;left:85px;top:70px;width:640px;padding:45px;background:#f6f3e9;box-shadow:0 14px 40px #0009;
       transform:rotate(${tilt}deg) perspective(1400px) rotateX(5deg);filter:blur(.45px) contrast(.92)}
    h1{font-size:25px;text-align:center;border-bottom:3px solid #345;margin:0 0 20px;padding-bottom:14px}
    small{display:block;font-size:19px;font-weight:400} td{border:1px solid #778;padding:12px;font-size:21px}
    table{border-collapse:collapse;width:100%} .t td{font-weight:700;background:#e6e2d2}
    .stamp{position:absolute;right:60px;bottom:130px;font-size:52px;color:#a11d;border:6px solid #a11d;padding:2px 20px;transform:rotate(-16deg)}
    .f{margin-top:100px;font-size:15px;color:#555}
    .s{position:absolute;inset:0;background:linear-gradient(75deg,#0000 55%,#0004)}
  </style><div class="p"><h1>${title}</h1><table>${rows(b).map(([k, v]) =>
    `<tr class="${k[0] === "*" ? "t" : ""}"><td>${k.replace("*", "")}</td><td>${v}</td></tr>`).join("")}</table>${stamp}
    <div class="f">SPECIMEN - synthetic evaluation data, not a real bill</div></div><div class="s"></div>`);
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: join(here, "images", `${b.id}.jpg`), type: "jpeg", quality: 72 });
}
await browser.close();
console.log(`Rendered ${specs.length} bills`);
