# CloudSync Pro — Frequently Asked Questions

*Last updated: June 2026*

---

## Account Management

### 1. How do I create a CloudSync Pro account?

Visit [cloudsyncpro.com/signup](https://cloudsyncpro.com/signup) and enter your email address, full name, and a password that meets our security requirements (minimum 12 characters, at least one uppercase letter, one number, and one special character). You will receive a verification email within 5 minutes — click the link to activate your account. If you don't receive the email, check your spam folder or request a new verification link from the login page.

### 2. Can I change the email address associated with my account?

Yes. Navigate to **Settings → Account → Personal Information** and click "Change Email." You'll need to verify both your current email and the new email address before the change takes effect. Note that changing your email will not affect any shared links or collaboration permissions already in place.

### 3. How do I enable two-factor authentication (2FA)?

Go to **Settings → Security → Two-Factor Authentication** and choose between an authenticator app (Google Authenticator, Authy, or Microsoft Authenticator) or SMS-based verification. We strongly recommend using an authenticator app, as SMS-based 2FA is vulnerable to SIM-swapping attacks. Once enabled, you'll also receive 10 one-time backup codes — store these in a safe location in case you lose access to your 2FA device.

### 4. What happens if I forget my password?

Click "Forgot Password" on the login page and enter your registered email address. You'll receive a password reset link valid for 60 minutes. If you have 2FA enabled, you'll also need to complete the second factor after setting your new password. For security reasons, we cannot reset passwords via phone or live chat support.

---

## Syncing Issues

### 5. Why are my files not syncing?

The most common causes are: insufficient local disk space, a file exceeding the 50 GB per-file size limit, an unstable internet connection, or the CloudSync Pro desktop client being paused. Check the sync status icon in your system tray — a grey pause icon means syncing is paused, while a red exclamation mark indicates an error that requires attention. Restarting the desktop client resolves most transient sync issues.

### 6. How long does the initial sync take?

Initial sync time depends on the total size of your files and your internet upload speed. As a benchmark, syncing 100 GB of data on a 50 Mbps upload connection typically takes approximately 4–5 hours. CloudSync Pro uses delta sync technology for subsequent syncs, which means only the changed portions of files are uploaded, significantly reducing sync time after the initial upload.

### 7. Does CloudSync Pro sync files while my computer is in sleep mode?

No. Syncing requires an active network connection and a running desktop client, both of which are suspended during sleep or hibernate mode. Syncing will resume automatically once your computer wakes up and reconnects to the internet. If you need uninterrupted syncing, consider adjusting your system's power settings to prevent sleep during active uploads.

### 8. Can I prioritize which files sync first?

Yes. Right-click any file or folder in the CloudSync Pro directory and select **"Prioritize Sync"** to move it to the front of the upload/download queue. You can also configure sync priorities in **Settings → Sync → Priority Rules** to always prioritize certain file types (e.g., `.docx`, `.pdf`) over others. Note that priority syncing is available on Pro and Enterprise plans only.

---

## File Sharing

### 9. How do I share a file or folder with someone outside my organization?

Right-click the file or folder in CloudSync Pro and select **"Share → Create Link."** You can set the link to "Anyone with the link" for open access, or restrict it to specific email addresses. Additional security options include password protection, link expiration (1 day to 90 days), and download limits (1 to 1,000 downloads). Shared links can be revoked at any time from **My Shares → Active Links**.

### 10. What permissions can I set for shared files?

CloudSync Pro offers four permission levels: **Viewer** (can view and download), **Commenter** (can view, download, and add comments), **Editor** (can view, download, edit, and rename), and **Owner** (full control including sharing and deletion rights). Permissions are set per user and can be changed at any time. Folder-level permissions are inherited by all files within the folder unless explicitly overridden.

### 11. Is there a limit to how many people I can share a file with?

Individual files can be shared with up to 200 named collaborators simultaneously. Shared links with "Anyone with the link" access have no collaborator limit but are subject to bandwidth throttling after 10,000 downloads per day on Free and Starter plans. Enterprise plan users can request higher collaborator and download limits by contacting their account manager.

---

## Storage Limits

### 12. How much storage do I get with each plan?

| Plan        | Storage       | Price (Monthly) | Price (Annual) |
|-------------|---------------|-----------------|----------------|
| Free        | 5 GB          | $0              | $0             |
| Starter     | 100 GB        | $9.99/mo        | $95.88/yr      |
| Pro         | 2 TB          | $19.99/mo       | $191.88/yr     |
| Business    | 5 TB (pooled) | $29.99/user/mo  | $287.88/user/yr|
| Enterprise  | Unlimited*    | Custom pricing  | Custom pricing |

*Enterprise "unlimited" storage is subject to our Fair Usage Policy (see policies.md). Accounts consistently exceeding 100 TB will be contacted by our Enterprise team to discuss dedicated infrastructure.

### 13. What happens when I reach my storage limit?

Once you hit your storage cap, existing files will remain accessible and downloadable, but you won't be able to upload new files or edit existing ones that would increase their size. Syncing for any new or modified files will pause until you free up space or upgrade your plan. You'll receive email notifications at 80%, 90%, and 100% of your storage capacity.

### 14. Do deleted files count toward my storage quota?

Yes — files in the Trash still count against your storage quota for 30 days (Free and Starter plans) or 180 days (Pro, Business, and Enterprise plans). After the retention period, trashed files are permanently deleted and the storage is reclaimed. You can manually empty your Trash at any time from **Trash → Empty Trash** to immediately free up space.

---

## Billing

### 15. What payment methods do you accept?

We accept Visa, Mastercard, American Express, and Discover credit and debit cards, as well as PayPal and bank transfers (ACH for US customers, SEPA for EU customers). Annual plans can also be paid via wire transfer or check for amounts over $500. All payments are processed securely through Stripe and are PCI DSS Level 1 compliant.

### 16. Can I switch between monthly and annual billing?

Yes. You can switch from monthly to annual billing at any time — you'll receive a prorated credit for the unused portion of your current monthly billing cycle, which will be applied toward your annual subscription. Switching from annual to monthly billing takes effect at the end of your current annual term. Contact billing@cloudsyncpro.com for assistance with mid-cycle plan changes.

### 17. Will I be charged automatically when my subscription renews?

Yes, all subscriptions auto-renew by default. You'll receive a reminder email 7 days before your renewal date. You can disable auto-renewal at any time from **Settings → Billing → Subscription Management**, and your plan will remain active until the end of the current billing period. No refunds are issued for partial billing periods after cancellation.

---

## Compatibility

### 18. What operating systems does CloudSync Pro support?

CloudSync Pro's desktop client is available for **Windows 10/11** (64-bit), **macOS 12 (Monterey) and later**, and **Ubuntu 20.04 LTS and later** (including Debian-based distributions). Our mobile apps support **iOS 15+** and **Android 10+**. Older operating systems may work but are not officially supported, and we cannot guarantee full functionality or provide technical support for them.

### 19. Can I access CloudSync Pro from a web browser?

Yes. The CloudSync Pro web app is accessible at [app.cloudsyncpro.com](https://app.cloudsyncpro.com) and supports the latest two major versions of Chrome, Firefox, Safari, and Microsoft Edge. The web app offers full functionality including file upload/download, sharing, commenting, and file preview for over 120 file formats. Internet Explorer is not supported.

### 20. Does CloudSync Pro integrate with other apps?

CloudSync Pro integrates natively with **Microsoft 365**, **Google Workspace**, **Slack**, **Zoom**, **Jira**, **Notion**, and **Salesforce**. We also offer a public REST API and webhooks for custom integrations — see our [API documentation](https://developers.cloudsyncpro.com) for details. Third-party integrations via Zapier and Make (formerly Integromat) are also available on Pro plans and above.

---

*Can't find your answer? Contact our support team at support@cloudsyncpro.com or visit our [Help Center](https://help.cloudsyncpro.com).*
