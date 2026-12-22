# Etesian app repository

The apps of [Etesian](https://github.com/Etesian-design), in one repository that the Etesian Store and any
F-Droid client can read. Each app also installs on Android phones that don't run Etesian.

| App | What it is |
|---|---|
| [Etesian Glance](https://github.com/Etesian-design/glance) | Search everything on the phone, with the news under it |

More apps are listed here as they are released.

## Add it to your phone

Repository address:

```
https://etesian-design.github.io/apps/repo
```

Fingerprint of the repository's key (SHA-256):

```
(published here with the repository's first release)
```

**Etesian Store**: Settings, Repositories, *Add a repository*. Enter the address and the fingerprint.

**F-Droid, or another F-Droid client**: Settings, Repositories, the add button. Enter the address; the client shows
the fingerprint for you to compare with the one above.

The fingerprint is what tells your phone that the list of apps really comes from Etesian. A client remembers it and
refuses the repository if it ever changes.

## What you get from it

- Every app here is the APK from that app's own GitHub release, unchanged, and signed with the Etesian app key.
  An APK signed by anything else is never published.
- The three newest releases of each app are kept.
- New releases appear within about an hour.

Glance's releases up to v0.8.2 were signed with an earlier key and are not listed. A phone that has one of them
updates to a later release normally: Android accepts the change of key because the new releases carry its proof.

## Licence

Etesian, founded by Kyriakos Bompotis. This repository's own files are licensed under the GNU Affero General Public
License, version 3 only (AGPL-3.0-only, [LICENSE](LICENSE)), with additional terms under its section 7
([ADDITIONAL-TERMS.md](ADDITIONAL-TERMS.md)): the attribution "Etesian, founded by Kyriakos Bompotis" must be kept,
also where a work based on it shows legal notices; no rights are granted to the Etesian names and logos
([TRADEMARKS.md](TRADEMARKS.md)). Each app has its own licence, in its own repository.
