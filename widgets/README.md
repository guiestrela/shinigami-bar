# Shared widget copies

`ShinigamiPanel.qml` in this directory is a checked vendored copy of the
canonical [`shared/presentation/ShinigamiPanel.qml`](../shared/presentation/ShinigamiPanel.qml).
Edit the canonical file, then run `./scripts/sync-shared.sh --write` from the
repository root to update all mapped copies. Verify parity with
`./scripts/sync-shared.sh --check`.
