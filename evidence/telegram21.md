# telegram21 · 17 Dec 2026 · Windows · baseline 2280c3b

Participant reported private phone receipt and supplied a terminal transcript with SEND ONE DRILL consent, SENT_TO_PROVIDER, three recorded, two duplicate and one ignored across polls. The transcript supplies authorization and receipt evidence. It cannot establish which actions were taken or why the update was ignored.

Read-only python -m scripts.verify_trial before retention cleanup returned

    One Telegram acceptance, 900s window, matching recipient and epoch.
    Three consumed actions: Blankets, Welfare check, ack. Revision 4.
    Full drill matches seed plus those changes. Pending contact, no fulfillment.

One outbox record with hashed provider reference. All three consumed bindings match recipient digest, expiry and current warning epoch. No other persisted drill changes or application operations. Button timestamps and duplicate identities are unavailable. The extra welfare request was recorded via a distinct binding. Intent beyond button use is unknown. No physical safety conclusion. Never publish the database or hashes.

python -m pytest -p no:cacheprovider -q tests/test_delivery.py tests/test_providers.py tests/test_controls.py
17 passed in 14.82 s, one Starlette deprecation warning. Synthetic negative controls include invalid secret, wrong recipient, duplicate redemption, three connection timeouts, one ambiguous read timeout and worker death. Actual delivery used local polling. Webhook and failure cases used fixtures. No AWS or hosted Telegram claim.
