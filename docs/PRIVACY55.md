# Proposed private release procedure · no execution authorized

**Superseded by release 56.** Preserve the original history. The procedure below assumes an earlier tip and a single identity. Its inventory predates the no-reply commits. Do not use it for the current release.

[Scope and provenance](RELEASE53.md). Keep the original private and unchanged. Verify the supplied address 179332552+Yogesh07garg@users.noreply.github.com in the participant's GitHub email settings. Review evidence/private/redactions54.json privately, including all 17 blob IDs and counts. Confirm the event permits privacy-only rewriting. Get explicit permission for this exact rewrite and the original main SHA first. A later approval covers publication and verification Actions. No deployment or submission.

## Only after rewrite permission

Use PowerShell 7 at the private root with Git, git-filter-repo and Python 3.12 installed. Stop on any unexpected output or error. Do not use a hosted workspace or synced folder for the copy. Use a fresh local private directory. Do not run in a shell with Git directory or alternate object overrides.

~~~powershell
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$root=(Get-Location).Path
$python=Join-Path $root '.venv/Scripts/python.exe'
$env:WL_PLAN=(Resolve-Path evidence/private/redactions54.json).Path
$work=Join-Path $env:LOCALAPPDATA ("WL-review-"+[guid]::NewGuid())
$copy=Join-Path $work 'candidate'
git status --short
git rev-parse main
git tag --list
git log main --format='%G? %an <%ae>%x09%cn <%ce>' | Sort-Object -Unique
~~~

Require clean status, approved SHA, no tags and only the listed unsigned identity. Run `& $python scripts/public_scan.py` separately. Its expected nonzero exit on the private original must be reviewed before continuing. Stop on new findings. Both callbacks below use the private source inventory outside the candidate.

~~~powershell
$email=@'
import json, os, re
plan=json.load(open(os.environ["WL_PLAN"],encoding="utf-8-sig"))
old,other=re.findall(rb"<([^>]+)>",plan["identities"][0].encode())
assert old==other==email
return b"179332552+Yogesh07garg@users.noreply.github.com"
'@
$blob=@'
import json, os
plan=json.load(open(os.environ["WL_PLAN"],encoding="utf-8-sig"))
for oid,path,prefix,count in plan["blobs"]:
    if blob.original_id==oid.encode():
        assert blob.data.count(prefix.encode())==count
        blob.data=blob.data.replace(prefix.encode(),b"%USERPROFILE%")
'@
git clone --no-local --single-branch --branch main --no-tags $root $copy
git -C $copy filter-repo --preserve-commit-hashes --preserve-commit-encoding --prune-empty never --prune-degenerate never --email-callback $email --blob-callback $blob
if (git -C $copy remote) {throw 'Unexpected remaining remote'}
& $python scripts/verify_privacy.py $copy | Set-Content (Join-Path $work 'private-map.json')
git -C $copy fsck --full --no-reflogs --unreachable
git -C $copy status --short
Push-Location $copy
try { & $python scripts/public_scan.py } finally { Pop-Location }
~~~

The fresh clone initially points only to the local original. Default full filter-repo removes origin. Require a complete map, no unreachable objects, clean status and zero findings. The read-only verifier compares all names, both raw dates with offsets, messages, ordered parents, file modes, paths and allowed bytes. Inspect binaries and licence inventory separately. Keep mappings, callbacks, scan details and private evidence out of the public tree. Hash references in old messages still refer to the private source history.

After review, add a new truthful disclosure commit in the candidate only. Use the participant's existing author name and actual current time. Recheck the candidate before approval.

~~~powershell
$mail='179332552+Yogesh07garg@users.noreply.github.com'
git -C $copy config --local user.email $mail
Add-Content -LiteralPath (Join-Path $copy README.md) -Value "`nPublic history replaces the participant email and historical Windows home prefixes for privacy. Commit hashes changed. Original dates, authorship, messages and ancestry are preserved."
git -C $copy diff -- README.md
git -C $copy commit -m 'Disclose privacy replacements and changed history hashes' -- README.md
git -C $copy log -1 --format=fuller
Push-Location $copy
try { & $python scripts/public_scan.py } finally { Pop-Location }
git -C $copy rev-parse HEAD
~~~

## Separate publication and Actions authorization

Approve the exact candidate SHA, owner, public visibility and push-triggered verification first. The owner must supply the approved empty destination. Check rules and Actions settings. Stop on any existing remote refs. No force push, tags, mirrors, AWS secrets or deployment environments.

~~~powershell
$repo='Yogesh07garg/WarningLoop'
$url="https://github.com/$repo.git"
gh repo view $repo --json nameWithOwner,visibility
if (git ls-remote $url) {throw 'Destination contains refs'}
$sha=git -C $copy rev-parse main
git -C $copy push $url refs/heads/main:refs/heads/main
gh run list -R $repo --workflow checks.yml --commit $sha
gh run watch (Read-Host 'Matching run ID') -R $repo --exit-status
~~~

Only if a manual verification run is authorized and needed, use `gh workflow run checks.yml -R $repo --ref main` after confirming main still matches the reviewed SHA. Save run URL, SHA and individual step outcomes. The read-only check job exercises lint, typing, tests, build, audit and Chromium. Verify an anonymous clone on another machine and inspect README, attribution and SAM startup. Hosted execution remains unverified.
