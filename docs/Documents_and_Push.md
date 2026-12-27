# Claim evidence and push notifications

## Local claim storage

Install backend/requirements.txt and run Flutter pub get. Restart the backend to apply migrations 007 and 008. Rebuild the Flutter client. Existing placeholder entries remain labelled and may be replaced while the claim is editable.

The local install uses a random Fernet key in backend/.env.evidence. Keep it private and back it up separately from SQLite. SAATHI_EVIDENCE_KEY set by the environment or backend/.env takes precedence. For a different deployment, generate a Fernet key once using cryptography.fernet.Fernet.generate_key() and provision it through the host's secret store. Never rotate by overwriting a live key. Losing the key makes existing attachments unreadable.

All paths below use the authenticated API prefix and current owner. The claims endpoint and /cases/claim/{id} include uploads metadata. No original filenames are stored.

| Method | Path | Behaviour |
|---|---|---|
| PUT | /claims/{id}/files/{slot}?revision=N | Raw application/octet-stream body, add or replace |
| GET | /claims/{id}/files/{slot} | Download attachment with no-store |
| DELETE | /claims/{id}/files/{slot}?revision=N | Remove file and checklist entry |
| PUT | /me/push/devices | Register token, language and optional previous token |
| POST | /me/push/unsubscribe | Remove token and queued deliveries |

Slots come from the selected policy. Editable states are draft and needs_info. The final required upload in needs_info advances the existing simulated workflow. Concurrent edits require refreshing. The cap is 5 MiB per file and 50 MiB per demo owner. JPEG and PNG images are limited to 16 megapixels. PDFs must be unencrypted and contain 1 to 20 pages. Parsing is not malware scanning. Use redacted samples only. Demo reset removes associated files and device registrations. Switching demo identities does not erase the old owner's data.

## Device delivery

Use a Firebase project with Cloud Messaging. There is no paid model dependency. No account or service credentials are bundled.

1. Keep the Firebase Admin service account JSON outside the repository. Set SAATHI_FCM_CREDENTIALS in backend/.env to its absolute path using forward slashes. Restart the backend. Without this setting the worker stays off.
2. Register each target app in the same project. For Android the current application ID is com.bitlogger.saathi.saathi. Use its public client configuration in frontend/firebase.android.json. For web use frontend/firebase.web.json. The JSON shape is below. Never pass Admin credentials to Flutter.
3. Web requires the public Web Push VAPID key. From the repository root run the commands below. Serve the build at the origin root on HTTPS or localhost, allowing firebase-messaging-sw.js, saathi-firebase.js and the Firebase JS worker imports. Regenerate the public worker config after changing projects.
4. Open Profile → Settings → Case notifications and grant permission. Device registration is opt-in. Changing language updates the registration. Turning the switch off removes it. The client supports en, hi, mr and hinglish.
5. For Android run `backend\.venv\Scripts\python.exe frontend\configure_android_push.py` once to create default app resources for background delivery. Then use --dart-define-from-file=firebase.android.json with the Flutter wrapper. Omit FCM_VAPID for native clients. iOS additionally requires Apple signing, push entitlement, APNs configuration in Firebase and a matching app ID. Native desktop has no push registration. Use the web build there.

```json
{"FCM_API_KEY":"public-client-key","FCM_APP_ID":"application-id","FCM_PROJECT_ID":"project-id","FCM_SENDER_ID":"sender-number","FCM_VAPID":"public-web-push-key"}
```

```powershell
backend\.venv\Scripts\python.exe frontend\configure_web_push.py
.\saathi-flutter.cmd build web --dart-define-from-file=firebase.web.json
```

Only persisted status transitions for insurance, fraud and loan cases enqueue notifications. Edits that leave the state unchanged do not. Devices receive fixed localized copy with the case category, never amounts, names, file contents or case identifiers. Taps open Saved Cases. OS lock-screen settings control visibility. Delivery is best effort. The backend must stay running and connected. The outbox leases work, retries up to six times and discards jobs older than one day. An interrupted acknowledgement may result in duplicate delivery.
