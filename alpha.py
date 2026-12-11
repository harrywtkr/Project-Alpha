name: Project Alpha scan

on:
  schedule:
    - cron: '7,22,37,52 * * * *'
  workflow_dispatch:

permissions:
  contents: write
  issues: write

concurrency:
  group: alpha-state
  cancel-in-progress: false

jobs:
  scan:
    runs-on: ubuntu-latest
    timeout-minutes: 15

    env:
      SEC_CONTACT: ${{ secrets.SEC_CONTACT }}
      ENABLE_PRICE: 'true'
      GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
      GEMINI_MODEL: ${{ vars.GEMINI_MODEL }}
      TELEGRAM_BOT_TOKEN: ${{ secrets.TELEGRAM_BOT_TOKEN }}
      TELEGRAM_CHAT_ID: ${{ secrets.TELEGRAM_CHAT_ID }}
      GH_TOKEN: ${{ github.token }}

    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: Apply privacy improvement
        run: |
          python - <<'PY'
          from pathlib import Path
          p = Path('alpha.py')
          s = p.read_text()
          old = "    ua=os.environ.get('SEC_CONTACT','')"
          new = "    from urllib.parse import urlsplit\n    host=urlsplit(url).hostname or ''\n    ua=os.environ.get('SEC_CONTACT','') if host == 'sec.gov' or host.endswith('.sec.gov') else ''"
          if new not in s:
              if old not in s:
                  raise SystemExit('Expected privacy patch location not found')
              p.write_text(s.replace(old,new,1))
          PY

      - name: Tests
        run: python -m unittest discover -s tests -v

      - name: Scan
        id: scan
        run: python alpha.py scan

      - name: Persist state
        if: always()
        run: |
          git config user.name 'project-alpha[bot]'
          git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
          git add alpha.py state DASHBOARD.md ALERTS.md
          if ! git diff --cached --quiet; then
            git commit -m 'Update Project Alpha research ledger'
            git push
          fi

      - name: Create research issue
        if: steps.scan.outcome == 'success'
        run: |
          if [ -s ALERTS.md ]; then
            gh issue create --title "Alpha research leads $(date -u +%Y-%m-%dT%H:%MZ)" --body-file ALERTS.md
          fi 
