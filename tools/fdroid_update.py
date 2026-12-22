#!/usr/bin/env python3
"""`fdroid update`, with one change: the signer of an APK that carries Android's key rotation.

Glance was first released with a key of its own and now carries the rotation to the Etesian app key: its v2 signature
is the old key's, for the phones that have an old release, and its v3 signature is the app key's with the proof of
the rotation. Android 9 and later read v3, so the app's signer there is the app key. fdroidserver refuses an APK
whose signature schemes name different certificates; here the v3 one is taken, as Android does, for an APK that
only installs on Android 9 and later. Every other APK goes through fdroidserver's own check unchanged.

tools/build.py check then compares each signer in the index with the one `apksigner` reports, so a wrong answer here
cannot be published. fdroidserver is pinned by hash in requirements.txt; look at this file again when it changes.
"""
import sys

from fdroidserver import common, update

_first_signer = common.get_first_signer_certificate


def first_signer(apkpath):
    apk = common.get_androguard_APK(apkpath)
    v3 = apk.get_certificates_der_v3()
    if v3 and common.get_min_sdk_version(apk) >= 28:
        return v3[0]
    return _first_signer(apkpath)


common.get_first_signer_certificate = first_signer

if __name__ == "__main__":
    sys.argv = ["fdroid update"] + sys.argv[1:]
    update.main()
