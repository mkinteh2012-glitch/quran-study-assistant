# Deployment guide

## 1. Push to GitHub

Create an empty repository on GitHub (no README), then from the project folder:

```powershell
git remote add origin https://github.com/<your-username>/quran-study-assistant.git
git branch -M main
git push -u origin main
```

GitHub Actions (`.github/workflows/tests.yml`) runs the test suite on every push.

## 2. (Recommended) Set up Supabase for persistent progress

Streamlit Community Cloud's disk is temporary: a local SQLite file is wiped whenever the app
restarts. To keep progress across restarts:

1. Create a free project at <https://supabase.com>.
2. Open **SQL Editor → New query**, paste `docs/supabase_schema.sql`, and run it.
3. Go to **Project Settings → API** and copy the **Project URL** and the **service_role** key.
   The key is only used server-side by Streamlit and is never sent to the browser — but never
   commit it to Git.

## 3. Deploy on Streamlit Community Cloud

1. Sign in at <https://share.streamlit.io> with GitHub.
2. **Create app → Deploy a public app from GitHub**, pick your repo, branch `main`,
   main file `Dashboard.py`.
3. Under **Advanced settings → Secrets**, paste:

   ```toml
   SUPABASE_URL = "https://YOUR-PROJECT.supabase.co"
   SUPABASE_KEY = "YOUR-SERVICE-ROLE-KEY"
   ```

4. Click **Deploy**. The sidebar should show *Storage backend: Supabase*.

> The deployed app is single-user: anyone who opens the URL shares the same progress.
> Keep the URL private, or set the app to private in Streamlit Cloud's sharing settings.

## Alternative: GitHub Pages

Free GitHub accounts can only use Pages from a **public** repository.

1. **Settings → General → Danger Zone → Change visibility → Public** (skip with GitHub Pro).
2. **Settings → Pages → Build and deployment → Source:** either **Deploy from a branch**
   (`main`, `/ (root)`) or **GitHub Actions**. Both serve the app, and every push updates it.

The workflow skips itself while the repository is private; with GitHub Pro, remove the `if:` line
in `.github/workflows/pages.yml`. See the README for how this version stores progress.

## Alternative: any Docker/VM host

```bash
pip install -r requirements.txt
streamlit run Dashboard.py --server.port 8080 --server.address 0.0.0.0
```

Set `SUPABASE_URL` / `SUPABASE_KEY` as environment variables, or mount a persistent volume
on `data/` to keep the SQLite database.
