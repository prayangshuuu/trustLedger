// Draws the printed khata pages and the Bangla words used by handwriting.py.
//   node evals/khata/render.mjs <folder for word images>
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const { chromium } = createRequire(join(here, "../../apps/dashboard/package.json"))("playwright");
const FONT = "'Kohinoor Bangla','Noto Sans Bengali',sans-serif";
const pages = {
  "khata/images/printed_0.jpg": [0.6, "ভাই ভাই জেনারেল স্টোর", ["নাম", "তারিখ", "বাকি", "জমা"],
    [["রহিম", "০৩/১০/২০২৬", "৮৫০", ""], ["করিম", "০৫/১০/২০২৬", "১২০০", ""], ["রহিম", "১২/১০/২০২৬", "", "৫০০"], ["সালমা", "১৫/১০/২০২৬", "৬৪০", ""], ["করিম", "২০/১০/২০২৬", "", "১২০০"]]],
  "khata/images/printed_1.jpg": [-1, "মা বাবার দোয়া স্টোর", ["নাম", "তারিখ", "বাকি দিলাম", "পেলাম"],
    [["জসিম", "০১/১১/২০২৬", "৩০০", ""], ["আলেয়া", "০২/১১/২০২৬", "", "৭৫০"], ["জসিম", "০৯/১১/২০২৬", "", "৩০০"], ["মিজান", "১৪/১১/২০২৬", "২১০০", ""]]],
  "khata/images/printed_2.jpg": [1.2, "নিউ ঢাকা টি স্টল", ["নাম", "তারিখ", "জমা", "বাকি"],
    [["সুমন", "০৪/১১/২০২৬", "", "১২০"], ["রাজু", "০৪/১১/২০২৬", "", "৯০"], ["সুমন", "১১/১১/২০২৬", "১২০", ""], ["হাসান", "১৮/১১/২০২৬", "", "২৬০"], ["রাজু", "২৫/১১/২০২৬", "৫০", ""], ["হাসান", "২৮/১১/২০২৬", "২০০", ""]]],
  "ocr/images/khata_01_grocery.jpg": [0.4, "Bhai Bhai General Store / ভাই ভাই জেনারেল স্টোর", ["নাম", "তারিখ", "বাকি", "জমা"],
    [["রহিম", "০১/১১/২০২৬", "২৪০০", ""], ["করিম", "০৩/১১/২০২৬", "১০০০", ""], ["মোট BDT", "", "৩৪০০.০০", ""]]],
  "ocr/images/khata_02_tea_stall.jpg": [-0.5, "Ma Babar Doa Store / মা বাবার দোয়া স্টোর", ["নাম", "তারিখ", "বাকি", "জমা"],
    [["চা ও নাস্তা", "০৫/১১/২০২৬", "১৮৫০", ""], ["মোট BDT", "", "১৮৫০.০০", ""]]],
};
export const words = ["নাম", "তারিখ", "বাকি", "জমা", "রহিম", "করিম", "সালমা", "জসিম"];

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 900, height: 900 } });
for (const [file, [tilt, shop, head, rows]] of Object.entries(pages)) {
  const cells = [head, ...rows].map((r) => `<tr>${r.map((c) => `<td>${c}</td>`).join("")}</tr>`).join("");
  await page.setContent(`<style>body{margin:0;background:#f3ead2;font-family:${FONT};color:#1b2a6b;padding:40px;transform:rotate(${tilt}deg)}
    h1{text-align:center;font-size:28px}table{width:100%;font-size:30px;border-collapse:collapse}td{border:1px solid #b9a;padding:14px}</style><h1>${shop}</h1><table>${cells}</table>`);
  await page.screenshot({ path: join(here, "..", file), type: "jpeg", quality: 80 });
}
for (const [i, w] of words.entries()) {
  await page.setContent(`<span id=x style="font:30px ${FONT};padding:2px 4px;display:inline-block;background:#fff">${w}</span>`);
  await page.locator("#x").screenshot({ path: join(process.argv[2], `w${i}.png`) });
}
await browser.close();
