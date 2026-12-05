# AutoBrain AI — ekhan theke start koro

Ei pack e Muse er banano sob ongsho ache: website panel, OTP
collector, AI brain, username/DOB vars. (Repo er asol demo recorder
`app.py` + `static/` GitHub repo tei ache — github.com/Mr04Nazmul/autobrain-ai)

## Lagbe

- Ekta computer / Codespace / VPS jekhane Python 3.11+ chole
  (phone diye sorasori cholbe na — Chromium browser lage)

## Chalano (3 step)

```bash
pip install -r requirements.txt
python -m playwright install chromium

# 1) Website panel — site khola + ekbar Gmail login
python browser_panel.py
# browser e kholo: http://127.0.0.1:8001
# address bar e site er naam ba search likho, ekbar nijer
# (airdrop) Gmail diye login kore rakho — login theke jabe.

# 2) Test gula age dekhte chaile (browser lage na)
python -m unittest discover -s tests -v

# 3) Brain diye kaj repeat — ekbar dekhano kaj bar bar
python make_values.py --base '{"site": "example.com"}' --count 3 \
    --username-base nazmulairdrop --out values.json
python browser_brain.py run examples/daily-checkin.skill.json \
    --values-list values.json
```

## OTP setup (ekbar)

Gmail account e 2-Step Verification ON kore App Password banao,
tarpor otp_collector.py er pase `.env` file e rakho:

```
GMAIL_ADDRESS=tomar@gmail.com
GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx
```

Details: OTP_INTEGRATION.md · BROWSER_PANEL.md · BRAIN.md ·
IDENTITY_VARS.md
