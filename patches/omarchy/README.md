# Omarchy restart cover patch

## No-op widget registry updates (Omarchy 4.5.0)

`4.5.0-unchanged-widget-metadata.patch` prevents settings-only shell config
writes from re-registering every unchanged bar widget. Omarchy emits a registry
change for each registration; Shinigami settings updates can otherwise fan out
redundant widget/catalog work on the single Quickshell event loop and briefly
stall the Media marquee.

The patch targets the pinned Omarchy source revision
`ac2690cd7be4f47e4a255f5e2e78d904d436b068`. Apply it to a matching source tree
or reproduce it as a package patch; do not edit `/usr/share/omarchy` during
routine development. Re-evaluate applicability on other Omarchy revisions.

This patch has not been applied to an installed host.

## Restart cover patch

`4.6.0-restart-cover-opt-out.patch` adds an opt-out for the Omarchy restart
cover. The default remains enabled. Shinigami's suite update sets
`OMARCHY_RESTART_COVER=0` for its one shell restart so the desktop does not
display a frozen full-screen capture over YouTube playback.

The patch targets Omarchy 4.6.0's `bin/omarchy-restart-shell` (installed as
`/usr/bin/omarchy-restart-shell`, reached through `/usr/share/omarchy/bin`).
Apply it with administrator rights:

```sh
sudo patch --follow-symlinks -p1 -d /usr/share/omarchy \
  < patches/omarchy/4.6.0-restart-cover-opt-out.patch
```

To roll it back, run the same command with `-R`. A package upgrade can replace
the installed script; check and reapply the patch after Omarchy upgrades.
Installed-system changes are not compatibility evidence for the pinned host
baselines.
