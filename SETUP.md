# Deploying Your 16-Bit Pixel Profile to GitHub

This folder contains everything for your special GitHub Profile repository (`MeghrajDhakal/MeghrajDhakal`).

## 1. Push to `https://github.com/MeghrajDhakal/MeghrajDhakal`

```bash
cd /home/meghraj-dhakal/Portfolio/MeghrajDhakal
git init -b main
git remote add origin https://github.com/MeghrajDhakal/MeghrajDhakal.git
git fetch origin
git add .
git commit -m "feat: launch 16-bit pixel developer profile README"
git push -u origin main --force-with-lease
```

> **Note:** If you prefer not to force-push over the initial `Hi there 👋` commit, run `git pull origin main --allow-unrelated-histories --strategy-option=ours` before `git push -u origin main`.

## 2. Enable Workflow Write Permissions (One-Time)

1. Open **Settings → Actions → General** on `https://github.com/MeghrajDhakal/MeghrajDhakal`.
2. Under **Workflow permissions**, select **Read and write permissions** and click **Save**.

## 3. Activate the Pixel Snake & Live Telemetry Workflows

1. Open the **Actions** tab in your `MeghrajDhakal/MeghrajDhakal` repository.
2. **Generate Pixel Contribution Snake** triggers automatically on push to `main` (and daily at 00:00 UTC) — this creates the `output` branch with your dark/light pixel snake SVGs.
3. Click **Update Pixel Telemetry HUD → Run workflow** whenever you want an immediate refresh (it also runs automatically every day at 00:30 UTC).

## 4. Regenerating or Customizing Pixel SVGs Locally

Edit `scripts/generate_assets.py` (skills, text, colors, sprites) and run:

```bash
python3 scripts/generate_assets.py
```
