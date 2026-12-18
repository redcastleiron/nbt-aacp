# F07 test #89 - local USB repack

Base: valinet/nbt-aacp commit `27e20329fc8a6df6715825f22ce5800f06d94bf4`
(Build #89, 2026-12-16). Noncommercial personal testing only, experimental.
This does not implement 6WB HUD itself; that feature is already in the upstream
build. This patch fixes an optional-payload packaging error and adds local
payload verification and a read-only precheck for a known existing custom
installation. The vehicle binaries and upstream installer are unchanged.

## Reproduce the payload locally (Windows PowerShell)

Keep downloads, TLS identity files and generated payload outside Git history.
Use the exact build #89 artifact and the official .48 Python release.

- Build: https://github.com/valinet/nbt-aacp/actions/runs/49882959994
- Source: https://github.com/valinet/nbt-aacp/tree/27e20329fc8a6df6715825f22ce5800f06d94bf4
- Release .48: https://github.com/valinet/nbt-aacp/releases/tag/v2026.12.14.48-be19f03d

The artifact ZIP SHA-256 is
`c454a9e8c2c88093739f79ffc7968c448aa506cfcacd5004f2b4738a428407f9`.
Extract it and the release into separate local folders. Copy the
`qnx-build-20261216T192100` directory to a separate USB-only build directory
and remove **only from that copy** the optional `programs/nbt_wifi` and
`programs/nbt_iapgate` programs. This avoids fetching the local wireless
firmware. Do not modify the original artifact. The packaging fix in this
patch sets the optional Wi-Fi path to None when the file is absent.

In the pinned repository root, define the two real paths and run:

```powershell
$built = 'PATH-TO-COPIED-USB-ONLY-BUILD'
$pem = 'PATH-TO-OFFICIAL-48-PYTHON-RELEASE\payload\slot'
py installer/make_payload.py 2026.12.16.89-27e20329+USB-REPACK --built "$built" --pem-dir "$pem"
py installer/check_test89.py
py installer/test_installer_guard.py
py installer/test_precheck.py
```

`installer/payload/` is generated and ignored by Git. Do not commit it or
any PEMs, diagnostic logs, vehicle identifiers, passwords, activation codes,
personal configuration, or downloaded binaries. Preserve upstream notices
and licensing. The USB-only repack includes the standard upstream CarPlay
and Android Auto USB paths but not the optional local Wi-Fi stick firmware.
No actual vehicle compatibility is guaranteed.

## Read-only test on the vehicle

After safely parking, establishing stable power and confirming ENET/SSH
access, run `py installer/check_test89.py --vehicle`. The script prompts for
the password; it does not store it, write vehicle files or reboot. The
expected old version is `2026.12.16-f795063f+CLEAN`; the script refuses to
proceed if the expected version, selected/running slots, stability marker,
empty alternative slot or shared loader/manifest do not match.
Review the output before using the upstream installer separately. Do not
uninstall, overwrite an existing slot, or reboot before planning recovery.

If a separately reviewed installation is later successful, the new HUD
option is Settings > Features > Show navigation in the 6WB Head-Up Display.
A reboot is required. F11/CarPlay success was reported upstream; F07/TMAP
has not been verified. The original Korean custom speed camera and diagnostic
modifications are not merged by this patch.

## Validation status

The source changes were exercised against the prepared payload: SHA-256 and
size of 27 files, upstream installer guard tests, and seven fake-head-unit
precheck tests passed. No real head-unit connection or install was performed.
