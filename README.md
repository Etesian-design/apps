# Etesian app repository

The apps of [Etesian](https://github.com/Etesian-design) for F-Droid and Obtainium. They install on any Android phone,
not only one that runs Etesian. If you use the [Etesian Store](https://github.com/Etesian-design/store), you need
nothing from here: it has the apps from the start.

**On your phone, open [etesian-design.github.io/apps](https://etesian-design.github.io/apps/)** and tap *Add to F-Droid*
or *Add all to Obtainium*.

| App | What it is |
|---|---|
| [Launcher](https://github.com/Etesian-design/launcher) | A home screen of swipes: Events, applications and your open apps |
| [Glance](https://github.com/Etesian-design/glance) | Search everything on the phone, with the news under it |
| [Messaging](https://github.com/Etesian-design/messaging) | Texts, chats and your own AI agents in one list |
| [Contacts](https://github.com/Etesian-design/contacts) | Your contacts, with search and a fast scroll by letter |
| [Calendar](https://github.com/Etesian-design/calendar) | Month, week, day and agenda, with reminders and widgets |
| [Feeds](https://github.com/Etesian-design/feeds) | A reader for RSS and Atom feeds, with sync |
| [Store](https://github.com/Etesian-design/store) | Apps from F-Droid repositories and GitHub releases |
| [Browser](https://github.com/Etesian-design/browser) | A web browser based on Firefox for Android. Obtainium only: its files are too large for this repository |
| [Cloud Companion](https://github.com/Phorepoc/cloud-companion) | The app for your own Cloud Companion server, by Phorepoc |

## F-Droid

In F-Droid, or another F-Droid client: Settings, Repositories, the add button. The address is

```
https://etesian-design.github.io/apps/repo
```

The client shows the fingerprint of the repository's key. Compare it with the one on
[the page above](https://etesian-design.github.io/apps/). A client remembers it and refuses the repository if it ever
changes.

- Every app is the APK from its own GitHub release, unchanged, and signed with the Etesian app key (Cloud Companion
  with its own). An APK signed by anything else is never published.
- The three newest releases of each app are kept, and new ones appear within about an hour.

## Obtainium

*Add all to Obtainium* adds every app at once, and you choose which to install. You can also save
[obtainium.json](https://etesian-design.github.io/apps/obtainium.json) and import it in Obtainium, under Import/Export.
Updates come straight from each app's GitHub releases.

## Licence

Etesian, founded by Kyriakos Bompotis. This repository's own files are licensed under the GNU Affero General Public
License, version 3 only (AGPL-3.0-only, [LICENSE](LICENSE)), with additional terms under its section 7
([ADDITIONAL-TERMS.md](ADDITIONAL-TERMS.md)): the attribution "Etesian, founded by Kyriakos Bompotis" must be kept,
also where a work based on it shows legal notices; no rights are granted to the Etesian names and logos
([TRADEMARKS.md](TRADEMARKS.md)). Each app has its own licence, in its own repository.
