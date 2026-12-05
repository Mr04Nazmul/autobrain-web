# Website Panel — AutoBrain er vitore real browser

Main kaj: AutoBrain er vitore ekta **website kholar option** — sekhane
jেকোনো site khola jay, search kora jay, ar **ekbar Gmail login kore
rakhle login theke jay** (airdrop Gmail shoho).

## Ki ki ache

- **Address bar** — `facebook.com` likhle site khulbe, `best airdrop 2026`
  likhle Google search khulbe (`browser_core.resolve_target`).
- **Persistent profile** — Chromium profile `data/browser_profile/`
  folder e thake. Ekbar panel theke click/type kore Gmail login korlei
  cookie save hoye jay; app bondho kore abar chalu korleo login thake.
- **Full interaction** — screenshot stream, click, type, Enter, scroll,
  back / forward / reload.
- **OTP shoho** — login er somoy code lagle `otp_collector.py` nijer
  inbox theke code ber kore dey (OTP_INTEGRATION.md dekho).

## Chalano

```bash
pip install -r requirements.txt
python -m playwright install chromium
python browser_panel.py
# kholo: http://127.0.0.1:8001
```

Demo recorder (`app.py`, port 8000) er pashe eta alada port e chole —
demo er network-block demo tei thake, panel tai real browser.

## Ekbar login (owner nije)

1. Panel khule address bar e `gmail.com` ba je site e login lagbe seta de.
2. Page ashle click/type kore **nije** login kor (airdrop Gmail diye).
3. Hoye gelo — profile save. Erpor theke Muse/brain oi logged-in
   session diyei site khulte, search korte, dhukte parbe.

## Honest limit

- Google majhe majhe automated/headless browser theke sign-in block
  kore ("this browser or app may not be secure"). Tokhon display ache
  emon machine e `AUTOBRAIN_HEADED=1 python browser_panel.py` diye
  ekbar login kore nile, sei profile diye pore headless eo cholbe.
- Panel ta **public e dio na** — je panel khulte parbe, se logged-in
  browser ta control korte parbe. Sudhu nijer machine/localhost e rakho.

## Test

`tests/test_browser_core.py` — address bar logic er offline test
(URL passthrough, bare domain, search, blank), browser charai chole.
