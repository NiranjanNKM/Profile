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

## Apply or skip

Choose **Apply** for a specific listing, review the destination and select your submission method. **Skip** hides the listing. **Skip 7**, for example, hides all seven matching IDs. Use the Skipped status filter and change a listing to Saved to restore it.

### Direct Greenhouse jobs on desktop Chrome

1. [Download the helper](https://niranjannkm.github.io/Profile/jobs/scout-helper.zip), extract the ZIP, open `chrome://extensions`, enable Developer mode and choose **Load unpacked**. Select the folder containing manifest.json. Only install if you trust the [code](helper/) and your browser permits it. Reload the dashboard.
2. In **Application profile**, enter contact details and attach a PDF up to 5 MB. Text fields use session storage for this tab. The PDF remains in memory until reload. Close the tab to end the session. This is separate from Gmail.
3. Choose **Apply** on a role labeled Greenhouse helper available. Check the employer, job description, answers, résumé and terms, then choose **Approve & auto-submit** to authorize a single attempt. The employer may receive data during form filling. Keep both tabs open.
4. The extension checks the exact URL, employer and title, fills recognized contact, LinkedIn, website, current CTC and notice period fields, and attaches the PDF. It clicks Submit application only for a supported form. Extra questions, consent, required phone fields or verification can require manual completion. The helper does not retry a submission. **Needs input** means check the employer tab. **Check portal** means the outcome is uncertain. Confirm manually before changing status. A confirmation page can trigger **Applied**. Verify your receipt with the employer.

The helper only handles direct job-boards.greenhouse.io listings using the supported form layout. For other portals, including LinkedIn and Naukri, choose Continue on site, complete the application yourself and update its status. The extension does not access those accounts. Email sending still requires approval of each recipient.
