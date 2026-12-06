# Put Vaanvali online: step by step (no coding needed)

You need: a free GitHub account, and the files from this folder on your computer.

## Part 1: Make a GitHub account and an empty repository
1. Go to github.com and sign up (free). Verify your email.
2. Click the "+" at the top right, then "New repository".
3. Repository name: `vaanvali`. Choose **Public**. Do NOT tick "Add a README". Click "Create repository".

## Part 2: Upload the files
1. On the new empty repository page, click "uploading an existing file".
2. Unzip `vaanvali-live.zip` on your computer. Open the folder.
3. Select ALL files inside (app.html, build.py, refresh.py, cyclones.py, cyclones.json, places.json, data_snapshot.json, sats2.json, i18n_data.json, README.md, DEPLOY_STEPS.md, LAUNCH_CHECKLIST.md). Do not upload the `.github` folder here; Part 3 does that by hand and drag them into the GitHub page. Wait until the upload finishes.
4. Click "Commit changes".

## Part 3: Add the refresh program (a hidden folder, so do it by hand)
1. On the repository page click "Add file", then "Create new file".
2. In the name box type exactly: `.github/workflows/refresh.yml` (typing the slashes makes the folders).
3. Open `refresh.yml` from the unzipped folder, copy everything and paste it into the big box.
4. Click "Commit changes", then "Commit changes" again.

## Part 4: Turn on the website
1. Click "Settings" (top of the repository), then "Pages" in the left list.
2. Under "Build and deployment", set Source to **GitHub Actions**.

## Part 5: Start it
1. Click "Actions" (top of the repository). If asked, click the green button to enable workflows.
2. Click "Refresh Vaanvali data" on the left, then "Run workflow", then the green "Run workflow" button.
3. Wait 10 to 20 minutes (it downloads weather for 169 points). A green tick means done. A red cross means open it and send me the error text.
4. Your website address is shown under Settings > Pages. It looks like `https://YOURNAME.github.io/vaanvali/`.
5. Open the address. The 3D Vaanvali intro plays once, then the map appears. After this the workflow runs every hour: cyclones are checked every hour and forecasts are downloaded again about every 6 hours.

## Later: your own domain (optional)
Settings > Pages > Custom domain. Type your domain, then add the DNS record GitHub shows at your domain provider. HTTPS turns on by itself.

## Before telling the public
Open `LAUNCH_CHECKLIST.md` first. The official Survey of India boundary, Open-Meteo's OK for company use, and a lawyer's approval of the terms come first.
