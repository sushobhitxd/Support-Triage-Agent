# CloudSync Pro — Troubleshooting Guide

*Last updated: June 2026*

> If you cannot resolve your issue using the guides below, please contact CloudSync Pro Support at **support@cloudsyncpro.com** or call **1-888-CLOUDSYNC** (1-888-256-8379), available Monday–Friday 6:00 AM – 9:00 PM PT and Saturday–Sunday 8:00 AM – 5:00 PM PT.

---

## Table of Contents

- [1. Files Not Syncing](#1-files-not-syncing)
- [2. Upload Failures and Errors](#2-upload-failures-and-errors)
- [3. File Conflicts (Duplicate Versions)](#3-file-conflicts-duplicate-versions)
- [4. Desktop App Crashes on Startup](#4-desktop-app-crashes-on-startup)
- [5. Slow Sync and Transfer Speeds](#5-slow-sync-and-transfer-speeds)
- [6. Cannot Connect to CloudSync Pro Servers](#6-cannot-connect-to-cloudsync-pro-servers)
- [7. Missing or Deleted Files](#7-missing-or-deleted-files)
- [8. Shared Link Not Working](#8-shared-link-not-working)
- [9. Mobile App Not Syncing Photos](#9-mobile-app-not-syncing-photos)
- [10. High CPU or Memory Usage](#10-high-cpu-or-memory-usage)

---

## 1. Files Not Syncing

**Symptoms:** The sync icon shows a pause or error state. New files added to the CloudSync Pro folder do not appear on other devices or the web app.

**Steps to resolve:**

1. Check the **sync status icon** in your system tray (Windows) or menu bar (macOS). If it shows a pause icon (⏸), click it and select **"Resume Syncing."**
2. Verify you have an active internet connection by opening any website in your browser.
3. Confirm your account has not exceeded its storage quota — open the desktop client and check **Settings → Account → Storage Usage**.
4. Ensure the files you're trying to sync do not violate naming restrictions. CloudSync Pro does not support file names containing `\ / : * ? " < > |` or names longer than 255 characters.
5. Check that the affected files are not locked by another application. Close any programs that may have the files open, then retry.
6. Restart the CloudSync Pro desktop client by right-clicking the tray icon and selecting **"Quit,"** then relaunch the application.
7. If the issue persists, go to **Settings → Advanced → Reset Sync Index** and click **"Rebuild."** This forces the client to re-scan all files. Note: this may take several minutes depending on the number of files.
8. Check the CloudSync Pro [System Status page](https://status.cloudsyncpro.com) for any ongoing service disruptions.

---

## 2. Upload Failures and Errors

**Symptoms:** Files show a red error badge. Error messages such as "Upload failed," "Request timeout," or "Error code 507" appear in the activity log.

**Steps to resolve:**

1. Open the CloudSync Pro activity log at **Settings → Activity → Error Log** and note the specific error code.
2. If the error is **507 (Insufficient Storage)**, you've reached your plan's storage limit. Delete unnecessary files or upgrade your plan at **Settings → Billing → Change Plan**.
3. If the error is **413 (File Too Large)**, the file exceeds the 50 GB single-file size limit. Split the file into smaller parts using a file archiver like 7-Zip or WinRAR.
4. If the error is **408 (Request Timeout)**, your connection may be unstable. Switch to a more reliable network or connect via Ethernet instead of Wi-Fi.
5. Check that the file type is not on the restricted list. CloudSync Pro blocks `.exe`, `.bat`, `.cmd`, `.scr`, and `.msi` files on Free and Starter plans for security reasons. Upgrade to Pro or above to upload executable files.
6. Verify that your firewall or antivirus is not blocking CloudSync Pro. Add `cloudsyncpro.exe` (Windows) or `CloudSync Pro.app` (macOS) to your firewall's allowlist, and whitelist the domains `*.cloudsyncpro.com` and `*.csync-cdn.net`.
7. Try uploading the file via the **web app** at [app.cloudsyncpro.com](https://app.cloudsyncpro.com) to rule out desktop client issues.
8. If all else fails, uninstall and reinstall the CloudSync Pro desktop client. Your synced files will not be deleted during reinstallation.

---

## 3. File Conflicts (Duplicate Versions)

**Symptoms:** Files appear with names like `Report (John's conflicted copy 2026-06-15).docx`. Multiple versions of the same file exist in the same folder.

**Steps to resolve:**

1. Understand what happened: a conflict occurs when two or more devices modify the same file before syncing completes. CloudSync Pro preserves both versions to prevent data loss.
2. Open both the original file and the conflicted copy to compare the contents. On Windows, you can use a tool like WinMerge; on macOS, use FileMerge (included with Xcode).
3. Decide which version to keep, or manually merge the changes from both files into one.
4. Delete the conflicted copy once you've resolved the differences. The conflicted copy counts against your storage quota.
5. To prevent future conflicts, enable **real-time collaboration** for frequently co-edited files by right-clicking the file and selecting **"Enable Live Editing"** (requires Pro plan or above and a supported file format: `.docx`, `.xlsx`, `.pptx`, `.txt`, `.md`).
6. If conflicts happen frequently on a shared folder, consider establishing a team workflow where only one person edits a file at a time, or use CloudSync Pro's **file locking** feature (**Right-click → Lock File**) to prevent simultaneous edits.
7. Review all existing conflicts at once by going to **Settings → Sync → View Conflicts**, which displays a centralized list of all conflicted files across your account.

---

## 4. Desktop App Crashes on Startup

**Symptoms:** The CloudSync Pro desktop client closes immediately after opening, displays a crash dialog, or becomes unresponsive during startup.

**Steps to resolve:**

1. Restart your computer to clear any temporary system issues.
2. Ensure you are running the latest version of CloudSync Pro. Download the latest installer from [cloudsyncpro.com/download](https://cloudsyncpro.com/download) and install it over the existing version.
3. Check that your system meets the minimum requirements:
   - **Windows:** Windows 10 (64-bit), 4 GB RAM, 500 MB free disk space
   - **macOS:** macOS 12 (Monterey), 4 GB RAM, 500 MB free disk space
   - **Linux:** Ubuntu 20.04 LTS, 4 GB RAM, 500 MB free disk space
4. Clear the application cache:
   - **Windows:** Delete the contents of `%APPDATA%\CloudSyncPro\Cache\`
   - **macOS:** Delete `~/Library/Caches/com.cloudsyncpro.desktop/`
   - **Linux:** Delete `~/.config/cloudsyncpro/cache/`
5. Disable any overlays or plugins that might interfere (e.g., antivirus real-time scanning overlays, shell extensions from other cloud storage providers).
6. Run the application in **diagnostic mode** by launching from the command line with the `--diagnostics` flag: `cloudsyncpro --diagnostics`. This generates a detailed log file at `~/CloudSyncPro_diagnostic.log`.
7. If the crash persists, perform a clean reinstall: uninstall CloudSync Pro, delete the configuration directory (see paths in step 4), restart your computer, and reinstall from the latest installer.
8. Submit the diagnostic log to our support team at **support@cloudsyncpro.com** with the subject line "Desktop App Crash — [Your OS]" for further investigation.

---

## 5. Slow Sync and Transfer Speeds

**Symptoms:** File uploads and downloads are significantly slower than expected. Progress bars appear stuck or barely moving. Sync estimated time shows hours for small files.

**Steps to resolve:**

1. Run an internet speed test at [speedtest.net](https://speedtest.net) to confirm your baseline upload and download speeds. CloudSync Pro requires at least 1 Mbps upload speed for reasonable performance.
2. Check if bandwidth throttling is enabled in the CloudSync Pro client. Go to **Settings → Network → Bandwidth** and ensure "Limit upload rate" and "Limit download rate" are either disabled or set to appropriate values.
3. Close other applications and browser tabs that may be consuming bandwidth (streaming video, large downloads, video calls, etc.).
4. If you're on Wi-Fi, try switching to a wired Ethernet connection for more stable and faster transfer speeds.
5. Check how many files are in the sync queue. Syncing thousands of small files is significantly slower than syncing a few large files due to per-file overhead. If possible, archive small files into a `.zip` before uploading.
6. Verify that your ISP or corporate network is not throttling CloudSync Pro traffic. Some networks block or throttle traffic on ports 443 and 8443, which CloudSync Pro uses. Contact your network administrator if you suspect throttling.
7. Enable **LAN Sync** in **Settings → Network → LAN Sync** to sync files directly between devices on the same local network, bypassing the cloud entirely for significantly faster transfers.
8. If you're syncing a very large initial dataset (500 GB+), consider using our **Bulk Upload Service** — ship a hard drive to our data center for direct ingestion. Contact enterprise@cloudsyncpro.com for details (available for Business and Enterprise plans only).

---

## 6. Cannot Connect to CloudSync Pro Servers

**Symptoms:** Error messages such as "Unable to connect," "No internet connection" (despite the internet working in browsers), or "Server unreachable." The sync icon shows a red "X" or cloud with a slash.

**Steps to resolve:**

1. Verify your internet connection is working by visiting any website in a browser.
2. Check the CloudSync Pro [System Status page](https://status.cloudsyncpro.com) for any ongoing outages or maintenance windows. Subscribe to status updates via email or SMS for future notifications.
3. Flush your DNS cache:
   - **Windows:** Open Command Prompt as Administrator and run `ipconfig /flushdns`
   - **macOS:** Open Terminal and run `sudo dscacheutil -flushcache; sudo killall -HUP mDNSResponder`
   - **Linux:** Run `sudo systemd-resolve --flush-caches` or `sudo resolvectl flush-caches`
4. Try connecting through a different network (e.g., switch from office Wi-Fi to a mobile hotspot) to rule out network-specific blocks.
5. If you're behind a corporate firewall or proxy, ensure the following domains and ports are whitelisted:
   - `*.cloudsyncpro.com` — Port 443 (HTTPS)
   - `*.csync-cdn.net` — Port 443 (HTTPS)
   - `*.csync-upload.net` — Port 8443 (Upload endpoint)
6. Disable any VPN connections temporarily, as some VPN configurations interfere with CloudSync Pro's certificate pinning.
7. Test connectivity directly by opening a terminal and running:
   ```
   curl -I https://api.cloudsyncpro.com/v1/health
   ```
   A successful response returns `HTTP/2 200`. Any other response indicates a connectivity issue.
8. If using a proxy, configure it in **Settings → Network → Proxy Settings**. CloudSync Pro supports HTTP, HTTPS, and SOCKS5 proxies. Enter the proxy address, port, and credentials as provided by your network administrator.

---

## 7. Missing or Deleted Files

**Symptoms:** Files that were previously in your CloudSync Pro folder are no longer visible. Files appear to have been deleted without your knowledge.

**Steps to resolve:**

1. Check the **Trash** folder within CloudSync Pro. Deleted files are retained in Trash for 30 days (Free/Starter plans) or 180 days (Pro/Business/Enterprise plans).
2. If the file was deleted from Trash or the retention period has passed, check if you have **Version History** available. Go to the parent folder, click **"Version History"** in the toolbar, and look for the file in previous folder snapshots. Version History retains up to 180 days of changes on Pro plans and above.
3. Verify the file wasn't moved rather than deleted. Use the **Search** function (Ctrl+F / Cmd+F) in the CloudSync Pro client or web app to search for the file name across your entire account.
4. Check if another collaborator on a shared folder may have deleted or moved the file. Go to **Settings → Activity → Audit Log** (Business and Enterprise plans) to see who performed the action and when.
5. If the file was part of a shared folder and the folder owner removed your access, the files will disappear from your CloudSync Pro folder. Contact the folder owner to restore access.
6. Review your **Selective Sync** settings at **Settings → Sync → Selective Sync**. The file may still exist on the server but might have been excluded from syncing to your current device.
7. If you believe the file was deleted due to a bug or unauthorized access, contact our support team immediately at **support@cloudsyncpro.com** with the subject line "Urgent: Missing Files" and include your account email, the approximate file name, and the last time you remember seeing the file. Our engineering team can attempt recovery from backend snapshots within 72 hours of deletion.

---

## 8. Shared Link Not Working

**Symptoms:** Recipients report that a shared link returns a "404 Not Found," "Link expired," or "Access denied" error when they try to open it.

**Steps to resolve:**

1. Open **My Shares → Active Links** in the CloudSync Pro client or web app and confirm the link is still active (not revoked or expired).
2. Check the link's **expiration date**. If it has expired, create a new link or extend the expiration by clicking **"Edit Link Settings."**
3. If the link is password-protected, confirm the recipient is entering the correct password. Passwords are case-sensitive.
4. If the link is restricted to specific email addresses, ensure the recipient is signed in with the exact email address you specified. Typos in the allowed email list are a common cause of access denial.
5. Verify that the original file or folder has not been moved, renamed, or deleted. Moving or renaming a file does not break existing shared links, but deleting the file will invalidate all associated links.
6. If the recipient's organization blocks access to external cloud storage services, suggest they try accessing the link from a personal device or network.
7. Check if the download limit on the link has been reached. Links with download limits will stop working once the threshold is hit. Increase or remove the limit from **Edit Link Settings**.
8. For persistent issues, generate a **new share link** and send it to the recipient. The old link can be safely revoked from **My Shares → Active Links → Revoke**.

---

## 9. Mobile App Not Syncing Photos

**Symptoms:** Photos taken on your mobile device are not uploading to CloudSync Pro. The camera upload feature appears to be stuck or not working.

**Steps to resolve:**

1. Open the CloudSync Pro mobile app and go to **Settings → Camera Upload** and verify that the feature is toggled **ON**.
2. Check that the app has permission to access your photos:
   - **iOS:** Go to **Settings → Privacy → Photos → CloudSync Pro** and select "All Photos."
   - **Android:** Go to **Settings → Apps → CloudSync Pro → Permissions** and grant "Files and media" access.
3. Verify that the upload condition settings match your preferences. By default, camera upload only works on **Wi-Fi**. If you want uploads over cellular data, toggle on **"Upload on cellular"** (note: this will consume mobile data).
4. Check if your device's **battery saver** or **low power mode** is active. Both iOS and Android aggressively restrict background activity in power-saving modes, which can pause photo uploads. Disable battery saver temporarily to test.
5. Ensure you have sufficient storage remaining in your CloudSync Pro account. The app will not upload new photos if your storage is full.
6. Force-close the CloudSync Pro app and reopen it. On iOS, swipe up from the app switcher to close. On Android, go to **Settings → Apps → CloudSync Pro → Force Stop**.
7. If photos are uploading but are very slow, check the **upload queue** in the app at **Settings → Camera Upload → Upload Queue**. Large videos mixed in with photos can bottleneck the queue.
8. As a last resort, toggle **Camera Upload** off, wait 10 seconds, and toggle it back on. This resets the upload tracker and the app will re-scan your camera roll (already-uploaded photos will not be duplicated).

---

## 10. High CPU or Memory Usage

**Symptoms:** The CloudSync Pro desktop client is consuming excessive CPU (consistently above 25%) or RAM (above 1 GB), causing your system to slow down or fans to spin up.

**Steps to resolve:**

1. Check how many files are currently in your CloudSync Pro folder. The desktop client uses more resources when indexing and monitoring large numbers of files. Accounts with over 300,000 files may experience elevated resource usage during indexing.
2. Open **Settings → Activity → Current Operations** to see if a large sync operation is in progress. CPU and memory usage are naturally higher during active sync. Wait for the operation to complete before investigating further.
3. Disable **Smart Sync Prefetching** if enabled (**Settings → Sync → Smart Sync → Prefetch**). This feature proactively downloads file metadata and thumbnails, which can be resource-intensive on systems with limited RAM.
4. Exclude large or frequently changing files and folders from sync. Databases, virtual machines, and development build directories (e.g., `node_modules`, `.git`, `__pycache__`) generate excessive file-change events. Add them to the ignore list at **Settings → Sync → Ignored Files and Folders**.
5. Reduce the file watcher polling interval from the default 5 seconds to 30 seconds in **Settings → Advanced → File Watcher Interval**. This reduces CPU usage but slightly delays the detection of new or modified files.
6. Update to the latest version of CloudSync Pro. Performance improvements and memory leak fixes are included in regular updates.
7. Restart the desktop client. If memory usage has crept up over time, a restart will reclaim leaked memory.
8. If the issue persists after all steps, enable **lightweight mode** in **Settings → Advanced → Lightweight Mode**. This disables thumbnail generation, file preview, and overlay icons, significantly reducing resource consumption at the cost of some convenience features.

---

*Still need help? Open a support ticket at [help.cloudsyncpro.com/ticket](https://help.cloudsyncpro.com/ticket) or email us at support@cloudsyncpro.com. Please include your CloudSync Pro version number (found in Settings → About), operating system, and a detailed description of the issue.*
