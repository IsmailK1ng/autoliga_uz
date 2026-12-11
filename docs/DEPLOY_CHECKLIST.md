# Deploy checklist — internal SEO TZ (tasks 1–16)

## Before you start (both stages)

Do all four before typing any deploy command.

**(a) Take the DB dump and the site archive.** In cPanel → Terminal, paste the block below as it is.
- The DB credentials are read from `/home/autolig1/site/.env` into a subshell. They are never printed, never typed on the command line and never kept in the shell history, and they disappear when the block ends.
- Both files go to `~/backups/`, i.e. `/home/autolig1/backups`, which is outside `public_html` so it isn't reachable from the web.
- They are readable only by you, which matters because the archive contains `.env`.

```bash
mkdir -p ~/backups && chmod 700 ~/backups
STAMP=$(date +%F_%H%M)
(
  # read DB_* from .env literally (no shell expansion), strip CR and surrounding quotes
  while IFS='=' read -r key value; do
    value="${value%$'\r'}"; value="${value#[\"\']}"; value="${value%[\"\']}"
    export "$key=$value"
  done < <(grep -E '^DB_(NAME|USER|PASSWORD|HOST|PORT)=' /home/autolig1/site/.env)
  PGPASSWORD="$DB_PASSWORD" pg_dump -h "${DB_HOST:-localhost}" -p "${DB_PORT:-5432}" -U "$DB_USER" \
      --format=custom --no-owner --file="$HOME/backups/autoliga_db_$STAMP.dump" "$DB_NAME" \
    && echo "dump OK" || echo "DUMP FAILED - stop here"
)
tar -czf ~/backups/autoliga_site_$STAMP.tar.gz -C /home/autolig1 site \
    public_html/.htaccess public_html/static/.htaccess public_html/media/.htaccess 2>/dev/null; echo "archive exit code: $? (0 or 1 is fine; 1 = a .htaccess that does not exist yet)"
chmod 600 ~/backups/autoliga_*_$STAMP.*
```
Check the size, and that the dump is readable:
```bash
ls -lh ~/backups/autoliga_*_$STAMP.*                       # neither file may be 0 bytes; the dump is usually several MB
pg_restore --list ~/backups/autoliga_db_$STAMP.dump | grep -c "TABLE DATA"   # a number > 0 (one line per table); an error = bad dump
tar -tzf ~/backups/autoliga_site_$STAMP.tar.gz | grep -c "site/manage.py"   # 1
df -h ~ | tail -1                                           # enough free space left for the deploy
```
The media files (`public_html/media`) are not in the archive. The deploy never changes or deletes them: the WebP copies are new files in `media/_resp/`. cPanel's own backup covers them.

**(b) Write down the commit that is live now.**
```bash
cd /home/autolig1/site && git log -1 --format="%h %ad %s" --date=iso | tee ~/backups/live_commit_$STAMP.txt
git status --short | head                                   # must be empty; if not, someone edited files on the server: stop and find out why
```
Copy that line into the deploy notes as well; the rollback steps go back to this commit.
Before Stage 1 it should be `c5bff24`; before Stage 2, `b6e1342`.

**(c) Deploy window: a quiet time.**
- Pick the lowest-traffic hour from cPanel → Metrics → *Awstats* / *Visitors*. Google Tag Manager is off at the moment, so there is no GA data.
- Use a working day (Monday–Thursday) and **not** before a weekend, a holiday or a marketing campaign.
- The developer should be free for **2 hours afterwards** to watch `logs/errors.log` and to roll back if needed.
- The deploy itself takes about 15 minutes. The site is down only for the Passenger restart (a few seconds).
- Deploy Stage 2 on a different day from Stage 1, after Stage 1 has run cleanly for at least a day.

**(d) Who to call if something fails.** Fill this in before the deploy:

| Role | Name | Phone / Telegram | When |
|---|---|---|---|
| Developer (deploys, rolls back) |  |  | anything in the checks fails |
| Ahost support (server, nginx/Engintron, Passenger) |  | ticket in the Ahost client area | the site doesn't start after a restart; the cache problem in the Stage 2 check |
| Marketing / site owner (decides on a rollback, informs sales) |  |  | the site was down or a rollback was done |
| Sales (amoCRM leads) |  |  | leads stop arriving after the deploy |

If any check fails and the cause isn't obvious within 15 minutes, **roll back first and investigate afterwards** (each stage has its own Rollback section).

---

Two stages, deployed separately, each with its own rollback.

| Stage | Git | Contains | DB migrations | New packages |
|---|---|---|---|---|
| 1 | tag `deploy-stage1` (`b6e1342`) | tasks 1–13, plus four early TZ 14/15 commits (hreflang URL fixes, custom 404, 404 for unknown news) | `main` 0016–0022, `thumbnail` 0001 | pytz, sorl-thumbnail, Unidecode |
| 2 | last Task 14/15 commit (suggested tag `deploy-stage2`) | task 14 (languages), task 15 fixes | none | none |

Production today is `origin/main` (`c5bff24`, migrations up to `main.0015`).
`origin/main` is an ancestor of `deploy-stage1`, so `git pull` is a fast-forward.

Where the commands run:
- **Server**: cPanel → Terminal (bash), in the app folder `/home/autolig1/site`.
- **Checks**: Windows CMD on your own computer. `curl.exe` is built into Windows 10/11.
  - Paste the commands at the prompt as they are.
  - Inside a `.bat` file, write `%%{http_code}` instead of `%{http_code}`.

Activate the app's virtualenv before any `python`/`pip` command on the server.
cPanel → *Setup Python App* → the autoliga.uz app shows the exact command at the top:
`source /home/autolig1/virtualenv/<app>/<version>/bin/activate && cd /home/autolig1/site`.

---

## Stage 1 — `deploy-stage1` (tasks 1–13)

### 0. Before you start (on your computer)
- Merge the work into `main` so that `main` == `deploy-stage1`, then push the branch and the tag:
  `git push origin main` and `git push origin deploy-stage1`.
- Pick a quiet hour. Users won't notice anything; the only downtime is the Passenger restart.

### 1. Backup (server)
Run **"Before you start" (a) and (b)** at the top of this file: the DB dump, the site archive, the size checks and the live commit. Then:
```bash
cd /home/autolig1/site
git rev-parse HEAD > ~/backups/before_stage1_commit.txt   # code version to roll back to (c5bff24)
cp /home/autolig1/public_html/.htaccess ~/backups/public_html.htaccess.before_stage1
```
Media files are not changed by the deploy: originals are never touched, and new WebP copies go to `media/_resp/`.

### 2. Code (server)
```bash
cd /home/autolig1/site
git status                          # must be clean; if not, stop and check what was edited on the server
git pull --ff-only origin main
git log -1 --format=%h              # must print b6e1342
```

### 3. Packages (server, virtualenv active)
```bash
pip install "pytz>=2024.1" "sorl-thumbnail==13.1.0" "Unidecode>=1.3,<2.0"
```
The same pins are in both `requirements/django.txt` and `requirements.txt`.
`pip install -r <the file production uses>` gives the same result.

### 4. Migrations (server)
```bash
python manage.py showmigrations main thumbnail      # expect [ ] for 0016–0022 and thumbnail 0001
python manage.py migrate
python manage.py showmigrations main thumbnail      # all [X]
```
Every migration only adds columns or tables. There are no data migrations, and no existing row is changed.

| Migration | What it does |
|---|---|
| `main.0016_news_seo_description_…` | `seo_title` (max 65) and `seo_description` (max 160), uz/ru/en, on **News**, **Product** and **ProductCategory** (brand). Empty means automatic text. |
| `main.0017_dealer_seo_description_…` | Same `seo_title` / `seo_description` fields on **Dealer**. |
| `main.0018_producttrim` | New table **ProductTrim**: trims of a model (name, price UZS, engine, power, transmission, consumption, dimensions, order, active). Feeds the trim table and the Offer prices in JSON-LD. |
| `main.0019_brand_page` | On **ProductCategory**: `brand_text` (rich text, uz/ru/en) for `/brand/<slug>/`, plus `updated_at` for the sitemap `lastmod`. New table **BrandFAQ** (question/answer, uz/ru/en, per brand). |
| `main.0020_news_related_products` | On **News**: `preview_image_alt` (uz/ru/en) and `related_products` (many-to-many to Product), which feeds the model cards under a news item. |
| `main.0021_image_alt_text` | `alt_text` (uz/ru/en) on **Product**, **ProductGallery** and **NewsBlock** (image blocks). Empty means automatic alt text. |
| `main.0022_redirect` | New table **Redirect**: old path → model / brand / news / URL. 301s for old URLs, and slug changes are recorded automatically. |
| `thumbnail.0001_initial` | sorl-thumbnail's key-value table (`thumbnail_kvstore`) that remembers generated thumbnails. |

### 5. Static files (server)
```bash
python manage.py collectstatic --noinput     # never use --clear: it would delete static/.htaccess (post-deploy step B)
```

### 6. Restart (server)
cPanel → *Setup Python App* → **Restart**. From the terminal, this does the same:
```bash
mkdir -p /home/autolig1/site/tmp && touch /home/autolig1/site/tmp/restart.txt
```
Then:
```bash
python manage.py check --deploy 2>&1 | tail -3
tail -n 30 /home/autolig1/site/logs/errors.log       # no new tracebacks after the restart
```

### 7. Checks (Windows CMD)
Each line states its expected result. Replace `<model>` with a real model slug (e.g. `soueast`) and `<brand>` with a brand slug from the admin.
```bat
curl -s -o NUL -w "%{http_code}\n" https://autoliga.uz/
:: 200
curl -s -o NUL -w "%{http_code}\n" https://autoliga.uz/ru/products/
:: 200
curl -s -o NUL -w "%{http_code}\n" https://autoliga.uz/en/products/<model>/
:: 200
curl -s -o NUL -w "%{http_code}\n" https://autoliga.uz/brand/<brand>/
:: 200 (task 8 brand page)
curl -sI "https://autoliga.uz/products/?category=<brand>" | findstr /i "HTTP/ Location:"
:: 301, Location: /brand/<brand>/
curl -sI https://autoliga.uz/products | findstr /i "HTTP/ Location:"
:: 301, Location: /products/
curl -s -o NUL -w "%{http_code}\n" https://autoliga.uz/no-such-page/
:: 404 (custom page)
curl -s -o NUL -w "%{http_code} hops=%{num_redirects} %{url_effective}\n" -L http://www.autoliga.uz/
:: 200 hops=1 https://autoliga.uz/  (hops=2 means Ahost request item 4 is still open)
curl -s https://autoliga.uz/products/<model>/ | findstr /c:"application/ld+json" /c:"rel=\"canonical\"" /c:"<h1"
:: JSON-LD, canonical and one h1 are printed
curl -s https://autoliga.uz/sitemap.xml | findstr /c:"/brand/"
:: brand URLs are listed
curl -s https://autoliga.uz/robots.txt | findstr /i "Sitemap Disallow"
:: Sitemap: https://autoliga.uz/sitemap.xml and the Disallow lines
```
In a browser, at desktop and phone width:
- the menu and the brands dropdown open;
- a model page shows the gallery and the trims;
- the dealers page shows the map;
- the forms show no errors. Do **not** send a test lead unless sales knows about it: it goes to amoCRM.

### 8. Rollback (Stage 1)
Use this only if something is broken and can't be fixed quickly.
```bash
cd /home/autolig1/site
# 1) with the NEW code still in place, take the migrations back (drops the new columns/tables; data typed into them since the deploy is lost)
python manage.py migrate main 0015_remove_telegramuser_status
# 2) old code
git checkout --detach $(cat ~/backups/before_stage1_commit.txt)
# 3) restart (cPanel Restart, or:)
touch /home/autolig1/site/tmp/restart.txt
```
- **Step 1 is required before step 2.** Several new columns are NOT NULL, so the old code can't save News, Product or brand rows while they exist.
- If step 1 fails, restore the dump instead. Use the same `.env` reading loop as in "Before you start" (a), with this command in place of `pg_dump`:
  `PGPASSWORD="$DB_PASSWORD" pg_restore -h "${DB_HOST:-localhost}" -p "${DB_PORT:-5432}" -U "$DB_USER" -d "$DB_NAME" --clean --if-exists --no-owner ~/backups/autoliga_db_<STAMP>.dump`.
- The `thumbnail_kvstore` table and the packages can stay; the old code ignores them.
- Later, return `main` to the old commit on your computer, so the next `git pull` doesn't redeploy by accident.

---

## Stage 2 — Task 14 (languages) and Task 15 fixes

Deploy Stage 2 only once Stage 1 has run cleanly for a while (at least a day of normal traffic).
It has no migrations and no new packages.

What changes for visitors:
- The language comes only from the URL: no prefix is O'zbek, `/ru/` and `/en/` are the others.
- `/uz/...` → one 301 to the unprefixed URL.
- The language switcher is plain links.
- Pages that aren't translated stay open with `noindex,follow`.
- The sitemap lists each language with hreflang.
- Until **2027-01-31**, a visitor with the old `django_language=ru|en` cookie gets one uncacheable 302 from an unprefixed page to `/ru/...` or `/en/...`. Bots never get it, and neither do `/api/`, `/admin/`, `/static/`, `/media/`, the sitemap or robots.

### 1. Backup (server)
Run **"Before you start" (a) and (b)** again: a fresh dump and archive. Then:
```bash
cd /home/autolig1/site
git rev-parse HEAD > ~/backups/before_stage2_commit.txt      # should be b6e1342
```

### 2–6. Code, packages, migrations, static, restart
```bash
git status && git pull --ff-only origin main && git log -1 --format=%h      # the Stage 2 commit
python manage.py migrate --plan                                            # "No planned migration operations."
python manage.py collectstatic --noinput                                   # the switcher CSS changed
touch /home/autolig1/site/tmp/restart.txt                                  # or cPanel Restart
tail -n 30 /home/autolig1/site/logs/errors.log
```

### 7. Checks (Windows CMD)
Language URLs:
```bat
curl -sI https://autoliga.uz/products/ | findstr /i "HTTP/ Location: Vary: Content-Language:"
:: 200, Content-Language: uz, Vary contains Cookie, no Location
curl -sI https://autoliga.uz/uz/products/ | findstr /i "HTTP/ Location:"
:: 301, Location: /products/
curl -sI https://autoliga.uz/ru/products | findstr /i "HTTP/ Location:"
:: 301, Location: /ru/products/
curl -s -o NUL -w "%{http_code}\n" https://autoliga.uz/de/
:: 404
curl -s -o NUL -w "%{http_code}\n" https://autoliga.uz/test-utm/
:: 404 (was 500 before Task 15)
curl -s -o NUL -w "%{http_code}\n" "https://autoliga.uz/products/?brand=no-such-brand"
:: 404 (no redirect to a 404)
curl -s https://autoliga.uz/ru/products/ | findstr /c:"hreflang="
:: uz, ru, en and x-default links
curl -s https://autoliga.uz/sitemap.xml | findstr /c:"x-default"
:: hreflang alternates in the sitemap
curl -sI "https://autoliga.uz/set-language/?language=ru&next=/products/" | findstr /i "HTTP/ Location: Set-Cookie:"
:: 302, Location: /ru/products/, Set-Cookie: django_language=ru
```
Cookie redirect (transition until 2027-01-31):
```bat
curl -sI -H "Cookie: django_language=ru" https://autoliga.uz/products/ | findstr /i "HTTP/ Location: Cache-Control: Vary:"
:: 302, Location: /ru/products/, Cache-Control: private, no-store, max-age=0, Vary contains Cookie
curl -sI -H "Cookie: django_language=en" "https://autoliga.uz/news/?utm_source=test" | findstr /i "HTTP/ Location:"
:: 302, Location: /en/news/?utm_source=test  (query kept)
curl -sI -H "Cookie: django_language=ru" https://autoliga.uz/products | findstr /i "HTTP/ Location:"
:: one 302 straight to /ru/products/  (not 301 to /products/ first)
curl -sI -H "Cookie: django_language=ru" -A "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)" https://autoliga.uz/products/ | findstr /i "HTTP/ Location:"
:: 200, no Location (bots never get the cookie redirect)
curl -sI -H "Cookie: django_language=ru" https://autoliga.uz/sitemap.xml | findstr /i "HTTP/ Location:"
:: 200, no Location
curl -sI -H "Cookie: django_language=uz" https://autoliga.uz/products/ | findstr /i "HTTP/ Location:"
:: 200, no Location
```
The response also carries `X-Accel-Expires: 0`. nginx consumes that header, so it isn't visible from outside; the behavioural check below is what proves the 302 isn't cached.

**Engintron cache check.** Run these four in this order, against the same URL, within a minute:
```bat
curl -s -o NUL -w "%{http_code}\n" https://autoliga.uz/team/
:: 1) 200
curl -s -o NUL -w "%{http_code}\n" -H "Cookie: django_language=ru" https://autoliga.uz/team/
:: 2) 302   (a cached 200 from request 1 must NOT be served to a cookie visitor)
curl -s -o NUL -w "%{http_code}\n" https://autoliga.uz/team/
:: 3) 200   (the 302 from request 2 must NOT be served to a visitor without the cookie)
curl -s -o NUL -w "%{http_code}\n" -H "Cookie: django_language=ru" https://autoliga.uz/team/
:: 4) 302
```
Interpreting the results:
- **A 302 in step 3 is a real problem: roll back.** Engintron is caching the 302 and showing it to everybody. Ask Ahost to exclude responses with `Cache-Control: private` / `no-store` from the cache.
- **A 200 in step 2 or 4 is not harmful.** Engintron serves its cached uz page to cookie visitors, so those visitors see O'zbek and can use the switcher. Ask Ahost to bypass the cache when the `django_language` cookie is present.

In a browser:
- on `/ru/products/`, the switcher goes to English and then O'zbek, landing on the same page each time and staying there after a reload;
- an untranslated model in `/en/` opens with `noindex` (view source).

### 8. Rollback (Stage 2)
No database changes are involved, so code only. Roll back Task 14 as a whole, never a single group (see `docs/TASK14_CLEANUP.md`).
```bash
cd /home/autolig1/site
git checkout --detach $(cat ~/backups/before_stage2_commit.txt)     # b6e1342
touch /home/autolig1/site/tmp/restart.txt
```
Then point `main` back on your computer; locally use `git revert --no-commit deploy-stage1..<last Stage 2 commit>`.

---

## Hero slider desktop

Two commits: `feat(home): data for the desktop hero slider` and `feat(home): redesigned hero slider for screens >= 1200px`.
- **No migrations, no new packages.**
- **`collectstatic` IS required:** there are new files `css/hero_xl.css` and `js/hero_xl.js`, and `js/main-setting.js` changed.
- **What visitors see.**
  - At 1200px and wider, the home page shows the new model slider instead of the old FAW slider.
  - Below 1200px nothing changes.
  - The slider lists the models ticked "Показывать на главной" (at most 12). With none ticked, the old slider stays at all widths.

### 1. Backup (server)
```bash
cd /home/autolig1/site
git rev-parse HEAD > ~/backups/before_hero_commit.txt
```

### 2. Code, static, restart (server)
```bash
git status && git pull --ff-only origin main && git log -2 --oneline      # the two commits above
python manage.py migrate --plan                                          # "No planned migration operations."
python manage.py collectstatic --noinput                                 # required; never --clear (it would delete static/.htaccess)
touch /home/autolig1/site/tmp/restart.txt                                # or cPanel Restart
tail -n 30 /home/autolig1/site/logs/errors.log
```

### 3. Checks (Windows CMD)
```bat
curl -s https://autoliga.uz/ | findstr /c:"class=\"hero-xl\"" /c:"css/hero_xl.css" /c:"js/hero_xl.js" /c:"family=Unbounded"
:: 4 lines: the slider section, its stylesheet (media="(min-width: 1200px)"), its script (defer), the font link
curl -s https://autoliga.uz/ | find /c "<h1"
:: 1  (still exactly one H1; slide titles are h2)
curl -s https://autoliga.uz/ | findstr /c:"id=\"slider-data\""
:: 1 line: the old slider is still there for screens below 1200px
curl -s https://autoliga.uz/en/ | findstr /c:"Get the price"
:: the English button texts are there
curl -s -o NUL -w "%{http_code} %{content_type}\n" https://autoliga.uz/static/css/hero_xl.css
:: 200 text/css  (404 = collectstatic was not run)
curl -s -o NUL -w "%{http_code} %{content_type}\n" https://autoliga.uz/static/js/hero_xl.js
:: 200 and a javascript content type
curl -s https://autoliga.uz/static/js/main-setting.js | find /c "hxOn"
:: 1  (the new main-setting.js was collected; 0 = old file still served)
```
In a browser (private window):
- at 1440px wide, the new slider appears below the news block, and autoplay moves every 6s while it is on screen;
- at phone width, the old slider looks exactly as before;
- the console shows no errors.

Static files are cached for a day (`max-age=86400`), so a returning visitor can get the new page with yesterday's `main-setting.js`. The page still works, but on wide screens the hidden old slider also downloads its images until the cache expires. If the Engintron cache serves the old home page HTML, wait a few minutes or purge it.

### 4. Rollback
No database changes are involved, so code and static only:
```bash
cd /home/autolig1/site
git checkout --detach $(cat ~/backups/before_hero_commit.txt)
python manage.py collectstatic --noinput     # puts the previous main-setting.js back; the unused hero_xl.* files can stay
touch /home/autolig1/site/tmp/restart.txt
```
Then point `main` back on your computer. Locally, revert both commits with `git revert <design commit> <data commit>` (design first).

---

## SEO admin

Three commits: `feat(seo): SEO admin section with page meta-data and FAQ models`, `feat(seo): static pages take title/description/og:image from the SEO admin` and `feat(seo): FAQ block and FAQPage JSON-LD on static and model pages`.
- **One migration, `seo.0001_initial`:** two new tables, `seo_pageseo` and `seo_faqitem`. No existing table or row is changed.
- **`collectstatic` IS required:** there is a new file, `css/faq.css`.
- **Migrate BEFORE the restart.** The new code reads `seo_pageseo` on the 7 static pages and `seo_faqitem` on model pages. Run `git pull` and `migrate` in one command line: Passenger can start a process on the new code at any time.
- **Safety net, not a reason to skip the order.** If the tables are missing, these pages still render with their template defaults and no FAQ (`seo/fallback.py`). Each such request logs one warning, `seo tables not readable (is migrate seo applied?)`. It goes to the app's stderr log (cPanel *Setup Python App* → stderr log), not to `logs/errors.log`, which keeps only ERROR. Any other database error is still raised. Until `migrate` runs, the admin's SEO section and the FAQ inline on models do not work either.
- **What visitors see.** Nothing changes until values are entered in the admin (*SEO → SEO — мета-данные страниц / FAQ — вопросы и ответы*). Without rows, every page renders byte-identical.

### 1. Backup (server)
Run **"Before you start" (a)** at the top of this file (the DB dump). Then:
```bash
cd /home/autolig1/site
git rev-parse HEAD > ~/backups/before_seo_admin_commit.txt
```

### 2. Code, migration, static, restart (server)
```bash
git status                                                        # must be clean
git pull --ff-only origin main && python manage.py migrate --plan # the plan must list ONLY seo.0001_initial (Create model PageSEO,
                                                                  # Create model FAQItem, Create constraint seo_faqitem_exactly_one_target)
python manage.py migrate                                          # right away; only if the plan above was exactly that
python manage.py showmigrations seo                               # [X] 0001_initial
python manage.py collectstatic --noinput                          # required; never --clear (it would delete static/.htaccess)
touch /home/autolig1/site/tmp/restart.txt                         # or cPanel Restart, AFTER migrate
python manage.py check --deploy 2>&1 | tail -3
tail -n 30 /home/autolig1/site/logs/errors.log                    # no "seo_pageseo" / "seo_faqitem" errors
```
If the plan lists anything besides `seo.0001_initial`, stop and check before migrating.

### 3. Checks (Windows CMD)
```bat
for %u in (/ /ru/products/ /en/dealers/ /news/ /ru/contact/ /team/ /test-drive/ /products/<model>/ /brand/<brand>/) do @curl -s -o NUL -w "%{http_code} %u\n" https://autoliga.uz%u
:: 200 on every line (a 500 here is not the seo tables: the fallback covers them; check logs/errors.log)
curl -s https://autoliga.uz/ru/ | findstr /c:"<title>"
:: the automatic title "Официальный дилер … в Ташкенте | Autoliga" (no admin value yet)
curl -s -o NUL -w "%{http_code} %{content_type}\n" https://autoliga.uz/static/css/faq.css
:: 200 text/css  (404 = collectstatic was not run)
curl -s -o NUL -w "%{http_code}\n" https://autoliga.uz/admin/seo/pageseo/
:: 302 (to the admin login)
```
In the admin (superuser): the sidebar has a new **SEO** section. Optionally test with a real value:
- add a page "Контакты" with a uz title of 30–65 characters;
- run `curl -s https://autoliga.uz/contact/ | findstr /c:"<title>" /c:"og:title"`: both show the new title;
- add one FAQ to it, then run `curl -s https://autoliga.uz/contact/ | findstr /c:"faq-section" /c:"FAQPage"`: 2 lines;
- untick "Активна" and the page is back to its default title, with no FAQ.

Restricted editors need these permissions, ticked under *Users and groups*: `seo | view/add/change pageseo`, `seo | view/add/change faqitem`; for the FAQ inline on a model also `main | view/change product`. The delete permissions are optional.

### 4. Rollback
Code and static only:
```bash
cd /home/autolig1/site
git checkout --detach $(cat ~/backups/before_seo_admin_commit.txt)
python manage.py collectstatic --noinput     # the unused css/faq.css can stay
touch /home/autolig1/site/tmp/restart.txt
```
The `seo_pageseo` and `seo_faqitem` tables stay. The old code never reads them, and a later redeploy finds its data again.
- **One exception.** `seo_faqitem.product_id` is a database foreign key to `main_product`. While the old code runs, deleting a **model that has FAQ items** fails with an IntegrityError. Before deleting such a model, remove its FAQ rows with `DELETE FROM seo_faqitem WHERE product_id = <id>;`.
- To remove the tables completely instead, run `python manage.py migrate seo zero` **before** the `git checkout` above, while the new code is still in place. That deletes all SEO admin data.

Then point `main` back on your computer.

---

## Large screens

Three commits on top of `7574a46`:
- `feat(layout): one centered content width above 1920px`
- `fix(model page): "O'xshash modellar" padding and uniform image boxes`
- `fix(layout): footer column title stays on one line above 1920px`

What the deploy involves:
- **No migrations, no new packages.**
- **`collectstatic` IS required.** There is a new file, `css/large_screens.css`, linked last in `<head>` of every page.
- **What visitors see.**
  - Wider than 1920px: the content (header, titles, cards, forms, footer columns) sits in one centered column, at most 1760px wide. Backgrounds, hero photos and marquees still span the screen.
  - 1920px and narrower: nothing changes, except on model pages, where "O'xshash modellar" gets side padding and its images show whole, no longer cropped.

### 1. Backup (server)
```bash
cd /home/autolig1/site
git rev-parse HEAD > ~/backups/before_large_screens_commit.txt   # should be 7574a46...
```

### 2. Code, static, restart (server)
```bash
git status && git pull --ff-only origin main && git log -4 --oneline   # the three commits above, then 7574a46
python manage.py migrate --plan                                       # "No planned migration operations."
python manage.py collectstatic --noinput                              # required; never --clear (it would delete static/.htaccess)
touch /home/autolig1/site/tmp/restart.txt                             # or cPanel Restart
tail -n 30 /home/autolig1/site/logs/errors.log
```

### 3. Checks (Windows CMD)
```bat
curl -s -o NUL -w "%{http_code} %{content_type}\n" https://autoliga.uz/static/css/large_screens.css
:: 200 text/css  (404 = collectstatic was not run)
curl -s https://autoliga.uz/static/css/large_screens.css | find /c "footer-blocks__title-l"
:: 1  (the latest file was collected; 0 = an older copy is still served)
for %u in (/ /ru/products/ /en/dealers/ /news/ /contact/ /team/ /test-drive/ /privacy/ /products/<model>/ /brand/<brand>/) do @curl -s https://autoliga.uz%u | find /c "css/large_screens.css"
:: 1 on every line (the stylesheet is linked once on each page, the model page included)
curl -s https://autoliga.uz/products/<model>/ | find /c "related-models"
:: 5 or more  (the class on the section, the model page's own rules and one per card image)
```
In a browser (private window):
- **Wide screen.** On a screen wider than 1920px, or with the browser zoom at 67–75% on a 1920 monitor:
  - the header, the titles, the hero_xl slider and the footer columns start at the same left edge;
  - there is no horizontal scrollbar;
  - "Ijtimoiy tarmoqlar" in the footer is on one line;
  - once scrolled, the header pill stays inside the content.
- **At 100% zoom on 1920 and on a phone:** the pages look exactly as before.
- **A model page:** "O'xshash modellar" no longer touches the screen edge, and the card images are not cropped.

Static files are cached for a day (`max-age=86400`). Until then, a returning visitor may get the new HTML without the stylesheet: wide screens then show the old layout, and nothing breaks. The model page's related-models change is in the HTML itself, so it shows at once. If the Engintron cache serves old HTML, wait a few minutes or purge it.

### 4. Rollback
No database changes are involved, so code and static only:
```bash
cd /home/autolig1/site
git checkout --detach 7574a46        # = $(cat ~/backups/before_large_screens_commit.txt)
python manage.py collectstatic --noinput     # nothing links the leftover css/large_screens.css any more; it can stay
touch /home/autolig1/site/tmp/restart.txt
```
Then point `main` back on your computer. Locally, revert the three commits in reverse order with `git revert <footer commit> <related models commit> <layout commit>`.

---

## Dealer slugs

Two commits: `feat(dealers): slug URLs /dealers/<slug>/ with 301 from the id URL` and `feat(sitemap): lastmod from real data only`.
- **One migration, `main.0023_dealer_slug_updated_at`:** two nullable columns on `main_dealer`, `slug` and `updated_at`. No data migration; existing dealers keep both NULL.
- **No new packages, no static files**, so no `collectstatic`.
- **Migrate BEFORE the restart.** The new code reads `main_dealer.slug` on every dealer, contact, team and test-drive page and in the sitemap. Without the column those pages fail with 500. Run `git pull` and `migrate` in one command line: Passenger can start a process on the new code at any time.
- **What visitors see.** Nothing changes until slugs are entered: every dealer stays on `/dealers/<id>/`. Once a dealer has a slug, its page moves to `/dealers/<slug>/` and the id URL answers 301 there, in the same language and with the query string.

### 1. Backup (server)
Run **"Before you start" (a)** at the top of this file (the DB dump). Then:
```bash
cd /home/autolig1/site
git rev-parse HEAD > ~/backups/before_dealer_slugs_commit.txt
```

### 2. Code, migration, restart (server)
```bash
git status                                                        # must be clean
git pull --ff-only origin main && python manage.py migrate --plan # the plan must list ONLY main.0023_dealer_slug_updated_at
                                                                  # (Add field slug, Add field updated_at, Alter field updated_at)
python manage.py migrate                                          # right away; only if the plan above was exactly that
python manage.py showmigrations main | tail -2                    # [X] 0023_dealer_slug_updated_at
touch /home/autolig1/site/tmp/restart.txt                         # or cPanel Restart, AFTER migrate
python manage.py check --deploy 2>&1 | tail -3
tail -n 30 /home/autolig1/site/logs/errors.log                    # no "main_dealer.slug" / "updated_at" errors
```
If the plan lists anything besides `main.0023`, stop and check before migrating.

### 3. Enter the slugs (admin)
Admin → *Dilerlar - Diler markazlari* → a dealer → section **SEO** → field **Slug (URL)** → Save.
- Lowercase Latin letters, digits and hyphens only, with at least one letter, e.g. `jetour-yunusobod`. Spaces, capitals and Cyrillic are refused with a message. Each slug must be unique.
- Pick the final slug the first time. A later change keeps working, because the old slug URL is redirected automatically (a row under *Redirects*), but Google has to relearn the URL.
- An empty field means the dealer stays on `/dealers/<id>/`.
- "Yangilangan" (section *Sozlamalar*, read-only) shows the last save. It is the dealer's `<lastmod>` in the sitemap; a dealer not saved since the deploy has none.

### 4. Checks (Windows CMD)
Right after the deploy (no slugs yet; `<id>` = an active dealer's id from the admin URL):
```bat
for %u in (/dealers/ /ru/dealers/ /dealers/<id>/ /en/dealers/<id>/ /contact/ /team/ /test-drive/ /sitemap.xml) do @curl -s -o NUL -w "%{http_code} %u\n" https://autoliga.uz%u
:: 200 on every line
```
After entering a slug for that dealer:
```bat
curl -s -o NUL -w "%{http_code} %{redirect_url}\n" "https://autoliga.uz/ru/dealers/<id>/?utm_source=test"
:: 301 https://autoliga.uz/ru/dealers/<slug>/?utm_source=test   (one hop, language and query kept)
for %u in (/dealers/<slug>/ /ru/dealers/<slug>/ /en/dealers/<slug>/) do @curl -s -o NUL -w "%{http_code} %u\n" https://autoliga.uz%u
:: 200 on every line
curl -s https://autoliga.uz/ru/dealers/<slug>/ | findstr /c:"rel=\"canonical\"" /c:"hreflang"
:: every dealer URL in these lines is .../dealers/<slug>/, none is .../dealers/<id>/
curl -s https://autoliga.uz/sitemap.xml | find /c "/dealers/<slug>/"
:: 3 or more  (the uz, ru and en entries, plus their alternates)
```
If the Engintron cache serves an old copy that still shows `/dealers/<id>/`, wait a few minutes or purge it.

### 5. Rollback
**Before any slug is entered**, this is a plain code reset:
```bash
cd /home/autolig1/site
git checkout --detach $(cat ~/backups/before_dealer_slugs_commit.txt)
touch /home/autolig1/site/tmp/restart.txt
```
The two columns stay. The old code never reads them, and a later redeploy finds the data again. To remove them as well, run `python manage.py migrate main 0022` **before** the `git checkout` above, while the new code is still in place.

**After slugs are entered**, the old code has no slug route: every `/dealers/<slug>/` URL answers 404, including those that Google already took from the sitemap and the canonical tags. To avoid that:
1. While the new code is still live, clear the **Slug (URL)** field of every dealer that has one, and save. Each save writes a redirect row `/dealers/<slug>/` → `/dealers/<id>/`.
2. Then run the code reset above.

The old code follows those rows (checked on the old code): `/ru/dealers/<slug>/?x` answers 301 to `/ru/dealers/<id>/?x`. Do not run `migrate main 0022` in this case if the slugs should come back later; it deletes them.

Then point `main` back on your computer.

## Keep-alive cron, Yandex CSP, brand logos

One commit: `CSP for Yandex.Metrika/Webvisor, 240px brand logos`. No migrations, no packages, no static files.
- **CSP:** `connect-src` and `frame-src` now allow `mc.yandex.ru`, `mc.yandex.uz`, `mc.yandex.com` and `*.webvisor.com` (Metrika hits and the Webvisor player).
- **Brand logos on the home page** go through sorl-thumbnail at 240px wide (PNG, never upscaled); SVG logos stay as they are. The Jetour logo was 3840x2160 for a 120x80 box. The first visit after the restart writes the small copies into `media/cache/` (needs write access, see the Ahost request).

### 1. Code, restart (server)
```bash
cd /home/autolig1/site
git rev-parse HEAD > ~/backups/before_keepalive_commit.txt
git status                                   # must be clean
git pull --ff-only origin main
touch /home/autolig1/site/tmp/restart.txt
```

### 2. Keep-alive cron (cPanel → Cron Jobs)
Passenger stops an idle app; the first visitor then waits 2–4.5 s for it to start again. A request every 5 minutes keeps one process running (until Ahost sets `PassengerMinInstances`, see `deploy/AHOST_REQUEST.md`).
- Common Settings: **Once Per Five Minutes** (`*/5 * * * *`)
- Command:
```bash
curl -s -o /dev/null -m 20 -A "autoliga-keepalive" https://autoliga.uz/ >/dev/null 2>&1
```
GA4/GTM and Metrika run in the browser, so these requests are not counted as visits. To stop it, delete the cron row.

### 3. Checks (Windows CMD)
```bat
curl -sI https://autoliga.uz/ | findstr /i "content-security-policy" | findstr /c:"webvisor.com" /c:"mc.yandex.uz"
:: one line (the CSP header contains both)
curl -s https://autoliga.uz/ | findstr /c:"media/cache/"
:: the brand logo <img> lines point to media/cache/... (SVG logos keep their own URL)
for /l %i in (1,1,3) do @curl -s -o NUL -w "%{time_starttransfer}\n" https://autoliga.uz/
:: after the cron has run for 10+ minutes: well under 1 s on every line
```
In the browser, open the site with the Yandex.Metrika tag active: DevTools → Console shows no `Content-Security-Policy` errors for `mc.yandex.*` or `webvisor.com`.

### 4. Rollback
```bash
git checkout --detach $(cat ~/backups/before_keepalive_commit.txt)
touch /home/autolig1/site/tmp/restart.txt
```
The cron is independent of the code; keep it.

---

## After the deploy (manual steps)

### A. Soueast slug (after Stage 1 is live)
In admin → Products → **SOUEAST S09**, change the slug `soueast` to `soueast-s09` and save.
The old address gets a 301 automatically (slug history, task 13); nothing else needs to be added.
```bat
curl -sI https://autoliga.uz/products/soueast/ | findstr /i "HTTP/ Location:"
:: 301, Location: /products/soueast-s09/
curl -sI https://autoliga.uz/ru/products/soueast/ | findstr /i "HTTP/ Location:"
:: 301, Location: /ru/products/soueast-s09/
curl -s -o NUL -w "%{http_code}\n" https://autoliga.uz/products/soueast-s09/
:: 200
curl -s https://autoliga.uz/sitemap.xml | findstr /c:"/products/soueast"
:: only /products/soueast-s09/ URLs (a brand page /brand/soueast/, if the brand has that slug, is a different URL and does not change)
```
In admin → Redirects, an automatic row `/products/soueast/` → SOUEAST S09 now exists. Leave it there for good.

### B. `.htaccess` files (task 11)
Back up first: `cp /home/autolig1/public_html/.htaccess ~/backups/public_html.htaccess.$(date +%F)`.

| File in the repo | Copy to |
|---|---|
| `deploy/htaccess/static.htaccess` | `/home/autolig1/public_html/static/.htaccess` |
| `deploy/htaccess/media.htaccess` | `/home/autolig1/public_html/media/.htaccess` |
| `deploy/htaccess/public_html-root.snippet.htaccess` (optional) | paste into `/home/autolig1/public_html/.htaccess`, **outside** the `CLOUDLINUX PASSENGER CONFIGURATION` block |

```bat
curl -sI https://autoliga.uz/static/fonts/Phosphor/Phosphor.woff2 | findstr /i "Cache-Control"
:: max-age=31536000
curl -sI -H "Accept-Encoding: gzip" https://autoliga.uz/static/css/main_site.css | findstr /i "Content-Encoding Cache-Control"
:: gzip (or br), max-age=86400
curl -s -o NUL -w "%{http_code}\n" https://autoliga.uz/
:: 200: the site still works after the root .htaccess change; if not, put the backup back
```

### C. Ahost request
Send the text in `deploy/AHOST_REQUEST.md` from the autolig1 cPanel account. It asks for:
- Brotli/gzip;
- mod_deflate, mod_expires and mod_headers;
- HTTP/2;
- a one-hop http/www → https redirect;
- write access to `media/_resp/` and `media/cache/`.

When they answer, run the checks at the end of that file.

### D. Image conversion (task 11), after C item 5 is confirmed
The command writes WebP copies to `media/_resp/` and never changes or deletes originals.
```bash
python manage.py make_responsive_images --dry-run      # lists what it would do, writes nothing
python manage.py make_responsive_images --limit 20     # first 20 images; check a model page and the gallery in the browser
python manage.py make_responsive_images                # the rest; it can be stopped and run again (skips done images)
du -sh /home/autolig1/public_html/media/_resp/
```
```bat
curl -s https://autoliga.uz/products/<model>/ | findstr /c:"image/webp"
:: <source type="image/webp" ...> lines
```
For new uploads, run the command again (or schedule it as a cPanel cron, e.g. nightly).

### E. Google Search Console and Yandex.Webmaster
- Search Console (property `https://autoliga.uz/` or the domain property):
  - Sitemaps → submit `https://autoliga.uz/sitemap.xml`;
  - URL inspection → request indexing for `/`, `/products/`, the brand pages and the top models, in uz, `/ru/` and `/en/`;
  - after 1–2 weeks, look at Pages → "Duplicate without user-selected canonical", "Alternate page with proper canonical" and the 404 list.
- Yandex.Webmaster:
  - Indexing → Sitemap files → add the same sitemap;
  - Tools → robots.txt analysis (it shows the `Clean-param` line);
  - Reindex pages → the same key URLs;
  - check Site structure after a few days.

### F. PageSpeed
Test https://pagespeed.web.dev for `/`, `/products/`, `/brand/<brand>/`, `/products/<model>/` and `/dealers/`, on mobile and desktop.
- Record LCP, CLS and INP before image conversion (D) and after it.
- The footer Yandex map was left as it is on purpose. Decide about it from these numbers. (Google reCAPTCHA was removed; keep `RECAPTCHA_SECRET_KEY` empty in `.env`, or every review fails.)

### G. Translation report (after Stage 2)
It is read-only: only SELECTs, inside a transaction that PostgreSQL marks READ ONLY.
```bash
python manage.py i18n_report          # first 30 untranslated items per list
python manage.py i18n_report --all    # everything; send the output to marketing (docs/MARKETING_LIST.md, item 12)
```
Its "Sitemap URLs per language" numbers must match the number of `<loc>` entries per language in `/sitemap.xml`.

### H. 2027-01-31
The cookie transition ends by itself. Do the tidy-up in `docs/TASK14_CLEANUP.md`.
