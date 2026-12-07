# Omarchy restart cover patch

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
