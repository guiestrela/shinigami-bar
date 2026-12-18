# Omarchy host patches

## No-op widget registry updates

`4.5.0-unchanged-widget-metadata.patch` targets the pinned Omarchy 4.5.0
source revision `ac2690cd7be4f47e4a255f5e2e78d904d436b068`.
`4.6.1-unchanged-widget-metadata.patch` targets Omarchy 4.6.1-1's source
revision `9cf54d3968224fa84cb3e8e8c326b62a0f6f4a6c`. Both patches prevent
settings-only shell config writes from re-registering unchanged bar widgets.
Omarchy emits a registry change for each registration; on the single
Quickshell event loop this fans out redundant widget/catalog work and can
briefly stall the Media marquee.

Apply only to a source/package tree matching the exact target revision, or
reproduce it as a package patch. Do not apply to a different installed version
or treat patch preparation as evidence of a live fix. The 4.6.1-1 patch has not
been applied to the installed host.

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
