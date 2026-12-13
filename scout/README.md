# Scout membership server

[Read-only screens](https://niranjannkm.github.io/Profile/membership/) · [Deployment blueprint](../render.yaml)

This is a separate server application. The existing personal GitHub Pages dashboard and public employer feed remain public. This server gates its own member data and jobs endpoints. GitHub Pages cannot host Django or deliver authentication codes.

## Deploy

Use a Linux host with HTTPS and persistent disk. The included Render Blueprint is one option. It requests a paid Starter service and persistent disk only if you choose to provision it. Review hosting and SMS costs first. Set the secret values through your host’s secret manager. Never put them in the repository or chat.

1. From the repository root install Python 3.12 and run `pip install -r scout/requirements.txt`.
2. Set `SCOUT_HOST` to the hostname without a scheme (automatic for the default Render domain). Set `SCOUT_DB` to an absolute path on a private durable volume outside the web root. Generate a long random `SCOUT_SECRET` with `openssl rand -hex 48`. Back up this key separately from the database. Loss or unplanned rotation makes encrypted résumés unreadable and invalidates trial fingerprints.
3. Set `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD` and `SMTP_FROM` for an authorized STARTTLS sender on port 587. Set `TWILIO_SID`, `TWILIO_TOKEN` and `TWILIO_FROM` for a sender permitted to deliver the verification template to Indian mobiles. Confirm applicable carrier registration and template rules with your provider. Configure provider spending limits before enabling traffic. No OTP is printed or returned by the app.
4. Use `TRUST_PROXY=1` only behind a controlled proxy that overwrites forwarded headers. Limit request bodies to 6 MB there. For loopback development only use `LOCAL_HTTP=1`. Do not expose that mode publicly.
5. From scout run `python manage.py migrate`, then `gunicorn core.wsgi:application --workers 2 --bind 0.0.0.0:8000` behind the proxy. Schedule `python manage.py clearsessions` daily. Keep a single server instance with SQLite. Schedule backups and test restores. The built-in employer feed comes from the deployed checkout of jobs/jobs.json. Redeploy the latest feed to refresh it.
6. Test email and phone delivery to your own devices and a full profile upload before opening registrations. Define a privacy notice, retention and deletion process, and a review contact before public use. HTTPS is required by default. Enable HSTS preload and subdomain coverage only after reviewing the whole domain.

## Rules

Both six-digit codes are required at every sign-in. Codes last ten minutes and allow five attempts. Sends are rate-limited per address, IP and channel. Email plus Indian mobile is a permanent pair. No password or payment information is stored. The 48-hour trial begins on first eligible profile save. ₹49/month is display pricing only. There is no checkout, renewal or charge.

A unique claim protects each normalized email, mobile, optional LinkedIn handle, PDF and normalized résumé text. A fresh email and phone with matching evidence triggers a hold. A fingerprint is a keyed hash. Extracted text is discarded. Historical claims remain when updating the résumé. Identical documents or shared details can cause false matches. A person changing all identifiers and substantially rewriting the résumé can escape detection. Do not treat a match as proof of fraud.

For authorized operators only, run `python manage.py review_trial` on the private server to list holds. Investigate a possible false match before running `python manage.py review_trial --release MEMBER_ID`. Release starts one trial and cannot reset a used trial.

The member workspace opens employer forms and tracks each member’s choices. It does not send email applications, run the personal browser helper or synchronize the personal dashboard. Only Bengaluru has an embedded job feed. Searches for other cities use external sites.

## Verification

Run `SCOUT_DB=:memory: SCOUT_SECRET=$(openssl rand -hex 48) python manage.py test` with a disposable test database. Tests mock delivery. `python walkthrough.py` regenerates the public read-only screens with fictional data.
