# UAE Tools Desk

Free English-language calculators for life in the UAE, built to be published as a static site on GitHub Pages and submitted to Google AdSense.

Live URL once deployed: **https://uae-desk.github.io/uae-tools/**

## Pages

| File | Purpose |
| --- | --- |
| `index.html` | Home: the three tools, what changed recently, how the site works, FAQ |
| `gratuity-calculator.html` | UAE end-of-service gratuity (Federal Decree-Law No. 33 of 2021, Art. 51) |
| `golden-visa-checker.html` | 10-year Golden Visa: skilled professional + property routes, with government fees |
| `toll-calculator.html` | Dubai Salik and Abu Dhabi Darb commute cost |
| `about.html` | Publisher, editorial rules, sources |
| `privacy.html` | Privacy policy, including AdSense/cookie disclosure |
| `terms.html` | Terms of use |
| `contact.html` | Contact via the public issue tracker (no address published) |
| `404.html` | Not-found page |
| `robots.txt`, `sitemap.xml` | Crawling and indexing |
| `assets/style.css`, `assets/site.js` | Shared styling and navigation |
| `assets/fonts/inter-*-var.woff2` | Self-hosted Inter (SIL OFL 1.1, licence in the same folder) — no third-party font requests |
| `assets/gratuity.js`, `assets/golden-visa.js`, `assets/tolls.js`, `assets/contact.js` | Calculator logic, one file per tool |

No build step, no dependencies, no external fonts or CDNs. Everything is plain HTML, CSS and JavaScript.

`test-calculators.py` runs the three calculator scripts headlessly (needs `pip install quickjs`) and checks the arithmetic against hand-computed values: `python3 test-calculators.py`.

## Run locally

```bash
cd work/uae-tools
python3 -m http.server 8765
# open http://localhost:8765/
```

## Deploy to GitHub Pages

The remote is expected at `https://github.com/uae-desk/uae-tools` (public).

```bash
cd work/uae-tools
git remote add origin https://github.com/uae-desk/uae-tools.git   # once the repo exists
git push -u origin main
```

Then in the repository: **Settings → Pages → Build and deployment → Source: Deploy from a branch → Branch: `main`, folder `/ (root)` → Save.** The site appears at `https://uae-desk.github.io/uae-tools/` within a minute or two. The `.nojekyll` file keeps GitHub from running the files through Jekyll.

## AdSense checklist

1. Site live and indexable. Note that on a GitHub Pages *project* path, `/uae-tools/robots.txt` is not the domain's root robots.txt, so crawlers will not read it — submit the sitemap in Search Console instead, and add a root `robots.txt` only if the site moves to a custom domain.
2. Submit `https://uae-desk.github.io/uae-tools/sitemap.xml` in Google Search Console and verify the URL-prefix property.
3. Apply at AdSense with the site URL; add the AdSense verification snippet to `<head>` of `index.html` when issued. A `*.github.io` subdomain can be approved, but a custom domain (with the same pages) is reviewed more reliably and gives a root `robots.txt` and `ads.txt`.
4. After approval, create `ads.txt` at the site root with the line AdSense provides (`google.com, pub-XXXXXXXXXXXXXXXX, DIRECT, f08c47fec0942fa0`) — without it, revenue is at risk.
5. Insert ad units between the calculator and the article body on each tool page, and after the FAQ. Do not place ads inside the calculator panels, and keep the layout stable so the CLS score does not drop.
6. Add a consent message (AdSense's own GDPR/EEA message is enough) before ads are served in the EEA/UK.

## Content rules for future edits

- Name the instrument behind every figure, and update the "last checked" date on the page when a rate changes.
- Keep the calculators client-side only: no form posts, no analytics on the inputs.
- Never publish a personal name, email address, phone number or address for the publisher. Contact runs through the issue tracker.
- The published privacy policy must match what the site actually does. If analytics or a newsletter is added, update `privacy.html` first.

## Sources used for the current figures

- Gratuity: Federal Decree-Law No. 33 of 2021, Articles 51 and 67; u.ae end-of-service guidance; DMCC EOSB calculation notes.
- Golden Visa: ICP Golden Residency guidance; GDRFA Dubai golden residence service (fees); Dubai Land Department Golden Visa – investor (fees and conditions); Abu Dhabi Residents Office skilled-professional criteria.
- Tolls: RTA/Salik variable pricing (Executive Council Resolution No. 1 of 2025, effective 31 January 2025); Integrated Transport Centre Darb amendments of 15 August 2025 (effective 1 September 2025); Q Mobility Darb policy.
