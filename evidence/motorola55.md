# Motorola55 · participant report received 18 Dec 2026

Physical Motorola Chrome → wireless Android debugging → reverse TCP 8091 → SQLite PhoneTrial. Synthetic Lucknow cold wave. USB trust prompt did not appear. No device identifiers, addresses, personal locations or tokens retained here. Exact build and elapsed times unverified.

- Desktop began at 56 of 100 receipts and zero households needing help. Airplane mode with Wi-Fi off interrupted connectivity. Two Blankets and two receipt actions queued and survived reload. After closing and reopening Chrome the shell returned to role selection with “TypeError: Failed to fetch”. Resume also failed on the phone. Removing forwarding alone initially left the UI online.
- After reconnecting wireless ADB, restoring forwarding and selecting Household, all four actions synchronized. Phone showed saved, receipt confirmed and Blankets outstanding. Desktop showed 57 receipts, one household needing help, H-001 Received with one Blankets request and priority 110. No visible duplication.
- Warm clothing queued offline. Coordinator advanced the clock. Reconnect showed a conflict that survived refresh. Desktop still showed only Blankets.

## Local corroboration

Read-only inspection of the single evidence/private/phone-*.db present before retest. At revision 6, drill.body contained 100 rows, 57 truthy ack values, one nonempty help list and row 0 acknowledged with only Blankets. operations contained household help, ack, help, ack at revisions 2–5 and coordinator advance at 6. Four distinct accepted operations produced the observed final state. This does not count network attempts or establish exact intermediate transitions. Priority and retained conflict are participant observations.

No captured PHONE DRILL console lines found in available local trial logs. scripts/phone_trial.py would replace the first successful help response with 503 and print a second line on same-key success. The committed results cannot prove either event. Desktop injection tests are separate. Service-worker control, GPS, complete audio, phone latency and fixes on hardware remain unverified. Storage eviction can lose pending work. No change to original acceptance counts.
