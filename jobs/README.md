# Scout

[Open the dashboard](https://niranjannkm.github.io/Profile/jobs/). Public job listings come from Greenhouse and SmartRecruiters. The scheduled workflow runs every six hours at minute 17 UTC. It reads up to 500 Indian listings per SmartRecruiters board and filters by title and Bengaluru or Bangalore. Job IDs remain separate. The site reads the repository feed with a Pages fallback and refreshes every 15 minutes. Check the scan timestamp for delays. GitHub can disable scheduled workflows on inactive public repositories after 60 days.

## Using the tracker

- Select a title to open the original listing, save notes or record a status. For grouped titles, select the listing ID first.
- Use the role selector to search LinkedIn, Naukri, Indeed or Google. Paste linked titles or direct job URLs into Import job alerts. Tracking redirects may require opening the job and copying its direct URL. Use Add job for other sources. Complete portal forms on their own sites.
- The tracker cannot read platform accounts, inbox replies or recruiter decisions. Record interviews, offers and rejections manually.
- History and settings are browser-local and accessible to scripts on the same origin. Use a personal browser profile and keep exports private. Restore merges missing URLs without overwriting current records. Never commit personal backups, PDFs or credentials.

## Optional Gmail sending

1. Create or select a project in [Google Cloud](https://console.cloud.google.com/). Enable the [Gmail API](https://console.cloud.google.com/apis/library/gmail.googleapis.com).
2. Configure Google Auth Platform branding and audience. For personal testing, choose External, keep Testing status and add your own email to Test users. Add the gmail.send scope in Data Access.
3. Under Clients create a Web application OAuth client. Add the authorized JavaScript origin `https://niranjannkm.github.io` without a path. Only do this if you trust all scripts hosted on this origin. No redirect URI is needed for the popup.
4. Paste only the client ID into Scout Settings. Never share a client secret or password. Open a job, select Apply by email, enter the employer's published application address, select your PDF and review the complete email. Check approval, click Approve & send, then choose your Google account and authorize Gmail. Each submission requires approval.
5. Sent means Gmail accepted the request. Check Gmail means delivery is uncertain. Check Sent before any manual retry. Revoke access in your Google Account if desired. No token is stored by Scout. Gmail authorization and the actual send request run in the browser.

## Local testing

From the repository root, run `python3 jobs/scan.py` to refresh the public JSON and `python3 -m http.server 8765 --bind 127.0.0.1` to serve the site at http://127.0.0.1:8765/jobs/. The published feed takes precedence when reachable.
