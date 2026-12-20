# F07 USB branch CI

The F07 workflow runs on pushes to `f07/test89-usb`; the inherited
upstream workflow is excluded for this branch to avoid duplicate runs.
No vehicle connection, reboot, installation, release publication, or
automatic push to upstream takes place. Public fork artifacts are public
to authenticated GitHub users; do not include personal data, car logs,
vehicle credentials, activation codes, or privately licensed resources
in artifacts or repo history.

## Default: pinned #89 USB repack (not native compilation)

Before pushing, enable Actions on the fork. Create a pre-release on the
fork with tag `f07-test89-inputs`, target the F07 branch, and attach only
the original upstream public `nbt-android-auto-89-27e20329.zip` from
https://github.com/valinet/nbt-aacp/actions/runs/49882959994 .
Retain the upstream source and licensing credits, noncommercial use only:
https://github.com/valinet/nbt-aacp/tree/27e20329fc8a6df6715825f22ce5800f06d94bf4 .
Alternatively, set repository secret `F07_BUILD89_URL` to a private
read-only HTTPS download URL for the same unmodified archive.
Do not put signed URLs, passwords, modified private builds or PEMs in Git.

The workflow pulls this exact artifact and the upstream .48 release and
verifies their SHA-256 digests before packaging. Changes to native code or
native-build scripts since the pinned commit cause a failure rather than
accidentally releasing stale binaries; installer/docs/CI edits are allowed.
The generated inner ZIP and SHA256SUMS.txt are uploaded as an Actions
artifact, not published as a release. Its package version remains
`2026.12.16.89-27e20329+USB-REPACK`; BUILD_INFO.txt records the packaging
commit separately. It includes the official public NBT-AAD identity already
in upstream .48, not the user's SSH password. The pinned precheck tests
run locally, not on the vehicle. Do not install before reviewing slot safety.

A workflow only on a non-default branch may not show the Run workflow
button; a push to this branch triggers it, and a prior run may be rerun.

## Optional: actual QNX compilation

Set Actions variable `F07_ENABLE_NATIVE_BUILD` to `true` only when ready.
Configure:
- `VM_ARCHIVE_URL` (secret): HTTPS URL of authorized encrypted local.7z.
- `RES_7Z_PASSWORD` (secret): archive encryption password, not car password.
- `F07_QNX_ARCHIVE_SHA256` (variable): archive SHA-256.

The archive needs QNX650 (QNX SDP 6.5.0 Windows SDK), qnxconfig (valid
license), and hmi-libs (authorized BMW HMI libraries). These are not
included in the public repository. Use only licensed resources permitted
on the hosted runner. No password.txt, personal PEMs, vehicle credentials
or unrelated materials should be included. The workflow copies only the
three folders above, uses the public .48 identity, and generates a dummy
password.txt to satisfy the upstream checklist. It never runs --install.
It compiles actual checked-out sources via scripts/build_all.py and packs
a USB-only ZIP with a fresh build version. The pinned-only checker is
intentionally not shipped for fresh native output. Reassess vehicle
compatibility and slot safety before installing.

The pinned repack and local offline tests were run with the provided files.
No hosted GitHub run, new QNX compilation or real vehicle test was done
during workflow creation.
