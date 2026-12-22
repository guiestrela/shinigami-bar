<div align="center">

# Shinigami Shell

<h3>A native bar and plugin suite for Omarchy Quattro</h3>

<p>27 plugins for Omarchy's existing Quickshell process, with V1 and V2 bar
styles and independently configurable widgets.</p>

<img src="docs/assets/shinigami-cocktail-bar-logo.png"
     alt="Shinigami Cocktail Bar logo artwork"
     width="72%">

[Get started](docs/getting-started.md) ·
[Plugin catalog](docs/plugins/README.md) ·
[Documentation](docs/README.md)

</div>

## What’s in Shinigami

- **Bar styles** include V1 and the V2 Full, Fit, Dock, and Notch layouts. In **Control Center → Configure → Bars**, use **Edit slots** (V1) or **Edit layout** (V2) to drag widgets between slots. Wallpaper Manager, OneDrive, and Indicators can be moved once they have a slot in the active layout.
- **AI usage** brings Claude, Codex, and OpenCode usage into one provider-aware widget and panel. Optional Codex spend totals for today, 5 hours, and 7 days appear only when the host usage record supplies valid amounts; missing data is not estimated.
- **Launcher:** the bar's high-resolution wordmark is 20 px tall. Open **Control Center → Configure → Logo** to select **Icon** and choose **Shinigami**; the transparent mark follows the launcher's icon size, alignment, and foreground color.
- **Display Manager** combines monitor configuration, scaling, and text size. Resolution, scale, rotation, and text-size menus scroll within a bounded panel. When brightness control is available, scroll over the bar widget to adjust it.
- **Shinigami Wallpapers** opens a folder-backed wallpaper panel with per-display settings. Middle-click advances wallpapers across displays. Video posters in Single mode are prepared one at a time.
- **Center** shows the clock, date, and weather. Click the clock to switch between 12- and 24-hour formats. Click the date for the calendar and its local Caldir agenda.
- Weather uses wttr.in first and falls back to Open-Meteo if that request fails and the saved location includes coordinates. The fallback sends those coordinates to Open-Meteo.
- **Indicators** show recording, Do Not Disturb, Stay Awake, night light, remote sessions, reminders, passwordless sudo, and Voxtype beside the clock.
- **OneDrive** has its own sync-status widget and account panel. Sync verification reports the client's overall result, while recent file rows describe local modifications. Quick Access provides themes and screenshot and video pickers; Videos also searches active Wallpaper Manager folders.

## Shinigami Shell screenshots

These screenshots show the Shinigami Shell Control Center.

<table>
  <tr>
    <td align="center" width="50%">
      <strong>Quick</strong><br>
      <img src="docs/screenshots/shinigami-quick.png"
           alt="Shinigami Quick controls with V2 active"
           width="100%">
    </td>
    <td align="center" width="50%">
      <strong>Configure</strong><br>
      <img src="docs/screenshots/shinigami-configure.png"
           alt="Shinigami Configure landing page"
           width="100%">
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <strong>Bars</strong><br>
      <img src="docs/screenshots/shinigami-bars.png"
           alt="Shinigami V2 bar form controls"
           width="100%">
    </td>
    <td align="center" width="50%">
      <strong>Plugins</strong><br>
      <img src="docs/screenshots/shinigami-plugins.png"
           alt="Shinigami plugin catalog"
           width="100%">
    </td>
  </tr>
</table>

## Install

Shinigami is currently installed from source. The `packaging/` directory is a
local package scaffold; `shinigami-shell` is not yet published in the Omarchy
package repository, so `omarchy pkg add shinigami-shell` is not a valid install
command yet.

Run lifecycle commands from a terminal in an unlocked Omarchy desktop session.
Plain SSH cannot reach the compositor for the shell restart. Use a clean
Shinigami Git checkout on Omarchy Quattro. The installer requires a committed
Git revision even for a dry run. A source archive or a directory copied without
its Git metadata cannot run the installer.

**Recovery caution:** `--dry-run` previews the requested operation, but an
eligible interrupted transaction can be recovered before that preview. Use
`./scripts/shinigami-suite status` to inspect without running recovery. See
[state and recovery](docs/install.md#state-and-recovery).

1. In an unlocked Omarchy desktop session, open a terminal. Run this complete
   block for a fresh install. If you already cloned the repository, skip the
   first two lines and run the rest from the checkout root. Review the dry-run
   output, then confirm the interactive install prompt.

   Omarchy 4.6 already includes Git, Quickshell, NetworkManager, jq, the Omarchy
   power profiles daemon, JetBrains Mono Nerd Font, and wl-clipboard. Install
   the remaining Shinigami dependencies:

   ```bash
   git clone https://github.com/guiestrela/shinigami-bar.git
   cd shinigami-bar
   sudo pacman -S --needed python python-dbus iputils glib2 systemd curl upower xdg-utils libnotify ttf-material-symbols-variable noto-fonts-cjk adwaita-fonts
   ./scripts/shinigami-suite install --dry-run
   ./scripts/install-caldir-runtime
   ./scripts/shinigami-suite install
   ```

   The installer switches from the current bar to Shinigami and restarts the
   Omarchy shell automatically. Keep the checkout's Git metadata intact.

To install the suite without replacing the active bar, use
`./scripts/shinigami-suite install --no-activate --keep-layout --yes`.

## Update

To update from GitHub without using the development checkout, run this from an
unlocked Omarchy desktop session. It downloads the updater from the official
`main` branch into a temporary directory; the updater then prepares and checks
its own managed source checkout before changing installed plugins:

```bash
shinigami_update_tmpdir=$(mktemp -d)
trap 'rm -rf -- "$shinigami_update_tmpdir"' EXIT
git clone --quiet --no-tags --single-branch --branch main https://github.com/guiestrela/shinigami-bar.git "$shinigami_update_tmpdir/source"
SHINIGAMI_REMOTE_BOOTSTRAP_ROOT="$shinigami_update_tmpdir/source" python3 "$shinigami_update_tmpdir/source/shinigami.control-center/manager/shinigami-git-update"
```

Control Center **Health → Check updates** queries GitHub directly. When an
update is available, **Update bar** uses the same remote source and transactional
suite updater. The original installation checkout may be absent or have local
changes; those changes are not used or pushed. The remote-managed checkout is
stored under `$XDG_DATA_HOME/shinigami/source-checkout` (normally
`~/.local/share/shinigami/source-checkout`).

If Health reports that the suite rejected the update, the Git checkout being
current does not mean the installed plugins were updated. Follow the recovery
instructions for the reported error before retrying.

See the [full update and recovery instructions](docs/install.md#update).

## Uninstall

From the checkout root, preview and remove all managed Shinigami plugins:

```bash
./scripts/shinigami-suite uninstall --dry-run
./scripts/shinigami-suite uninstall --yes
```

Use `--keep-settings` to retain the dormant Shinigami State entry for a later
reinstall. Do not remove individual plugin roots or use `omarchy pkg drop` for
a source installation.

[Uninstall options and settings preservation](docs/install.md#uninstall)

## Documentation

- [Install, update, repair, or remove Shinigami](docs/install.md)
- [Configure the shell](docs/configuration.md)
- [Use Shinigami plugins with other bars](docs/plugin-compatibility.md)
- [Troubleshoot a problem](docs/development/troubleshooting.md)
- [Understand the architecture](docs/architecture/overview.md)
- [Check Omarchy Quattro compatibility](docs/architecture/quattro-compatibility.md)

## Credits

**guiestrela** maintains Shinigami. The project builds on HANCORE’s Shibumi Shell and ports widgets from QS Rise. Lacuna Shell by **OldJobobo** inspired the plugin-suite structure. [Shibumi Shell releases](https://github.com/HANCORE-linux/Shibumi-Shell/releases) · [Lacuna Shell](https://github.com/OldJobobo/lacuna-shell)

[Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) ·
[MIT License](LICENSE)
