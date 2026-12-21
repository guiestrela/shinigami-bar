#!/usr/bin/env bash

set -euo pipefail

repo_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
source "$repo_root/tests/lib/baselines.sh"
shinigami_load_omarchy_baseline
omarchy_path=$OMARCHY_PATH
quickshell_bin=${QUICKSHELL_BIN:-/usr/bin/quickshell}
tmpdir=$(mktemp -d /tmp/shinigami-center.XXXXXX)
trap 'rm -rf -- "$tmpdir"' EXIT

fail() {
  printf 'center plugin regression failed: %s\n' "$*" >&2
  exit 1
}

[[ -d $omarchy_path/shell ]] || fail "Omarchy shell not found: $omarchy_path/shell"
[[ -x $quickshell_bin ]] || fail "Quickshell not found: $quickshell_bin"

forecast_fixture="$repo_root/tests/fixtures/weather-curl"
geocode_fixture="$repo_root/tests/fixtures/weather-geocode-curl"
if bash "$forecast_fixture" --header 'X-Test: --max-filesize 131072' \
    'https://wttr.in/?format=j1' >/dev/null 2>&1 \
    || bash "$forecast_fixture" -fsS --max-time 5 --max-filesize 1 \
      'https://wttr.in/?format=j1' >/dev/null 2>&1 \
    || bash "$forecast_fixture" -fsS --max-time 5 --max-filesize \
      'https://wttr.in/?format=j1' >/dev/null 2>&1 \
    || bash "$forecast_fixture" -fsS --max-time 5 --max-filesize 131072 \
      'https://wttr.in/?format=j1' 'https://example.invalid/' >/dev/null 2>&1; then
  fail "weather forecast fixture accepted an inexact argument vector"
fi
if bash "$forecast_fixture" -fsS --max-time 5 --max-filesize 131072 \
    'https://api.open-meteo.com/v1/forecast?latitude=52.52&longitude=13.405' \
    >/dev/null 2>&1; then
  fail "weather fallback fixture accepted an incomplete URL"
fi
if bash "$geocode_fixture" --header 'X-Test: --max-filesize 65536' \
    'https://geocoding-api.open-meteo.com/v1/search?language=de' >/dev/null 2>&1 \
    || bash "$geocode_fixture" -fsS --max-time 5 --max-filesize 1 \
      'https://geocoding-api.open-meteo.com/v1/search?language=de' >/dev/null 2>&1 \
    || bash "$geocode_fixture" -fsS --max-time 5 --max-filesize \
      'https://geocoding-api.open-meteo.com/v1/search?language=de' >/dev/null 2>&1 \
    || bash "$geocode_fixture" -fsS --max-time 5 --max-filesize 65536 \
      'https://geocoding-api.open-meteo.com/v1/search?language=de' \
      'https://example.invalid/' >/dev/null 2>&1; then
  fail "weather geocode fixture accepted an inexact argument vector"
fi

python3 "$repo_root/tests/weather-location-regression.py"
python3 "$repo_root/tests/weather-report-regression.py"
python3 "$repo_root/tests/weather-panel-control-regression.py" --host-shell "$omarchy_path/shell"

mkdir -p "$tmpdir/runtime"
chmod 700 "$tmpdir/runtime"
shinigami_stage_suite_runtime "$repo_root" "$tmpdir"
mkdir -p "$tmpdir/shinigami.bar"
install -Dm0644 "$repo_root/shinigami.bar/core/GroupRegistry.js" \
  "$tmpdir/shinigami.bar/core/GroupRegistry.js"
cp -a -- "$repo_root/shinigami.bar/services" \
  "$tmpdir/shinigami.bar/services"
cp -a -- "$repo_root/shinigami.center" "$tmpdir/center"
cp -a -- "$omarchy_path/shell/Commons" "$tmpdir/Commons"
cp -a -- "$omarchy_path/shell/Ui" "$tmpdir/Ui"
install -m 0644 "$repo_root/tests/center-plugin-smoke.qml" "$tmpdir/shell.qml"
install -m 0644 "$repo_root/tests/center-reveal-budget.qml" "$tmpdir/"
install -m 0644 "$repo_root/tests/fixtures/CenterTestCalendar.qml" \
  "$tmpdir/CenterTestCalendar.qml"
install -m 0644 "$repo_root/tests/fixtures/WeatherPanelTestView.qml" \
  "$tmpdir/WeatherPanelTestView.qml"

set +e
output=$(timeout 8 env \
  QT_QPA_PLATFORM=offscreen \
  WAYLAND_DISPLAY= \
  XDG_RUNTIME_DIR="$tmpdir/runtime" \
  QML_IMPORT_PATH="$omarchy_path/shell${QML_IMPORT_PATH:+:$QML_IMPORT_PATH}" \
  QML2_IMPORT_PATH="$omarchy_path/shell${QML2_IMPORT_PATH:+:$QML2_IMPORT_PATH}" \
  "$quickshell_bin" -p "$tmpdir" 2>&1)
rc=$?
set -e

printf '%s\n' "$output"
[[ $rc -eq 0 ]] || fail "component smoke exited $rc"
grep -F 'center plugin smoke passed' <<<"$output" >/dev/null \
  || fail "success marker missing"

mkdir -p "$tmpdir/calendar-home" "$tmpdir/calendar-data" \
  "$tmpdir/calendar-config" "$tmpdir/calendar-cache" "$tmpdir/calendar-state"
chmod 700 "$tmpdir/calendar-home" "$tmpdir/calendar-data" \
  "$tmpdir/calendar-config" "$tmpdir/calendar-cache" "$tmpdir/calendar-state"
mkdir -p "$tmpdir/calendar-data/io.github.guiestrela.omarchy-google-calendar-clock/bin"
cat >"$tmpdir/calendar-data/io.github.guiestrela.omarchy-google-calendar-clock/bin/caldir" <<'CALDIR_FIXTURE'
#!/usr/bin/env bash
sleep 0.2
printf '[]\n'
CALDIR_FIXTURE
chmod 0755 "$tmpdir/calendar-data/io.github.guiestrela.omarchy-google-calendar-clock/bin/caldir"
install -m 0644 "$repo_root/tests/calendar-agenda-refresh-smoke.qml" \
  "$tmpdir/shell.qml"
install -m 0644 "$repo_root/tests/fixtures/ShinigamiPanelTest.qml" \
  "$tmpdir/center/ShinigamiPanel.qml"
set +e
calendar_output=$(timeout 8 env \
  HOME="$tmpdir/calendar-home" \
  XDG_DATA_HOME="$tmpdir/calendar-data" \
  XDG_CONFIG_HOME="$tmpdir/calendar-config" \
  XDG_CACHE_HOME="$tmpdir/calendar-cache" \
  XDG_STATE_HOME="$tmpdir/calendar-state" \
  QT_QPA_PLATFORM=offscreen \
  WAYLAND_DISPLAY= \
  XDG_RUNTIME_DIR="$tmpdir/runtime" \
  QML_IMPORT_PATH="$omarchy_path/shell${QML_IMPORT_PATH:+:$QML_IMPORT_PATH}" \
  QML2_IMPORT_PATH="$omarchy_path/shell${QML2_IMPORT_PATH:+:$QML2_IMPORT_PATH}" \
  "$quickshell_bin" -p "$tmpdir" 2>&1)
calendar_rc=$?
set -e
printf '%s\n' "$calendar_output"
[[ $calendar_rc -eq 0 ]] || fail "calendar OAuth smoke exited $calendar_rc"
grep -F 'googleOAuth=launched' <<<"$calendar_output" >/dev/null \
  || fail "Google OAuth action did not pass the terminal launch regression"

mkdir -p "$tmpdir/weather-runtime" "$tmpdir/weather-home" "$tmpdir/bin"
chmod 700 "$tmpdir/weather-runtime"
mkdir -p "$tmpdir/weather-home/.local/state/omarchy/settings"
printf '{"name":"Testville","latitude":52.52,"longitude":13.405}\n' \
  >"$tmpdir/weather-home/.local/state/omarchy/settings/weather.json"
install -m 0755 "$repo_root/tests/fixtures/weather-curl" "$tmpdir/bin/curl"
install -m 0644 "$repo_root/tests/weather-service-start-smoke.qml" \
  "$tmpdir/shell.qml"

set +e
weather_output=$(timeout 8 env \
  HOME="$tmpdir/weather-home" \
  PATH="$tmpdir/bin:$PATH" \
  QT_QPA_PLATFORM=offscreen \
  WAYLAND_DISPLAY= \
  XDG_RUNTIME_DIR="$tmpdir/weather-runtime" \
  QML_IMPORT_PATH="$omarchy_path/shell${QML_IMPORT_PATH:+:$QML_IMPORT_PATH}" \
  QML2_IMPORT_PATH="$omarchy_path/shell${QML2_IMPORT_PATH:+:$QML2_IMPORT_PATH}" \
  "$quickshell_bin" -p "$tmpdir" 2>&1)
weather_rc=$?
set -e

printf '%s\n' "$weather_output"
[[ $weather_rc -eq 0 ]] || fail "weather start smoke exited $weather_rc"
grep -F 'weather service start smoke passed' <<<"$weather_output" >/dev/null \
  || fail "weather service did not load before interaction"

install -m 0644 "$repo_root/tests/weather-service-fallback-smoke.qml" \
  "$tmpdir/shell.qml"
set +e
weather_fallback_output=$(timeout 8 env \
  HOME="$tmpdir/weather-home" \
  PATH="$tmpdir/bin:$PATH" \
  SHINIGAMI_WEATHER_CURL_EXIT=22 \
  QT_QPA_PLATFORM=offscreen \
  WAYLAND_DISPLAY= \
  XDG_RUNTIME_DIR="$tmpdir/weather-runtime" \
  QML_IMPORT_PATH="$omarchy_path/shell${QML_IMPORT_PATH:+:$QML_IMPORT_PATH}" \
  QML2_IMPORT_PATH="$omarchy_path/shell${QML2_IMPORT_PATH:+:$QML2_IMPORT_PATH}" \
  "$quickshell_bin" -p "$tmpdir" 2>&1)
weather_fallback_rc=$?
set -e

printf '%s\n' "$weather_fallback_output"
[[ $weather_fallback_rc -eq 0 ]] \
  || fail "weather fallback smoke exited $weather_fallback_rc"
grep -F 'weather fallback smoke passed' <<<"$weather_fallback_output" >/dev/null \
  || fail "weather service did not publish the Open-Meteo fallback"

install -m 0644 "$repo_root/tests/weather-service-failure-smoke.qml" \
  "$tmpdir/shell.qml"
set +e
weather_failure_output=$(timeout 8 env \
  HOME="$tmpdir/weather-home" \
  PATH="$tmpdir/bin:$PATH" \
  SHINIGAMI_WEATHER_CURL_EXIT=63 \
  SHINIGAMI_WEATHER_FALLBACK_CURL_EXIT=63 \
  QT_QPA_PLATFORM=offscreen \
  WAYLAND_DISPLAY= \
  XDG_RUNTIME_DIR="$tmpdir/weather-runtime" \
  QML_IMPORT_PATH="$omarchy_path/shell${QML_IMPORT_PATH:+:$QML_IMPORT_PATH}" \
  QML2_IMPORT_PATH="$omarchy_path/shell${QML2_IMPORT_PATH:+:$QML2_IMPORT_PATH}" \
  "$quickshell_bin" -p "$tmpdir" 2>&1)
weather_failure_rc=$?
set -e

printf '%s\n' "$weather_failure_output"
[[ $weather_failure_rc -eq 0 ]] \
  || fail "weather failed-transfer smoke exited $weather_failure_rc"
grep -F 'weather failed transfer stayed unpublished' \
  <<<"$weather_failure_output" >/dev/null \
  || fail "failed weather transfer published its output"

mkdir -p "$tmpdir/teardown-runtime" "$tmpdir/teardown-bin"
chmod 700 "$tmpdir/teardown-runtime"
install -m 0755 "$repo_root/tests/fixtures/weather-curl" \
  "$tmpdir/teardown-bin/weather-curl"
cat >"$tmpdir/teardown-bin/curl" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
printf 'call\n' >>"$WEATHER_CURL_LOG"
sleep 0.2
exec "$(dirname -- "$0")/weather-curl" "$@"
EOF
chmod 0755 "$tmpdir/teardown-bin/curl"
install -m 0644 "$repo_root/tests/weather-service-teardown-smoke.qml" \
  "$tmpdir/shell.qml"
set +e
weather_teardown_output=$(timeout 8 env \
  HOME="$tmpdir/weather-home" \
  PATH="$tmpdir/teardown-bin:$PATH" \
  WEATHER_CURL_LOG="$tmpdir/teardown-curl.log" \
  QT_QPA_PLATFORM=offscreen \
  WAYLAND_DISPLAY= \
  XDG_RUNTIME_DIR="$tmpdir/teardown-runtime" \
  QML_IMPORT_PATH="$omarchy_path/shell${QML_IMPORT_PATH:+:$QML_IMPORT_PATH}" \
  QML2_IMPORT_PATH="$omarchy_path/shell${QML2_IMPORT_PATH:+:$QML2_IMPORT_PATH}" \
  "$quickshell_bin" -p "$tmpdir" 2>&1)
weather_teardown_rc=$?
set -e

printf '%s\n' "$weather_teardown_output"
[[ $weather_teardown_rc -eq 0 ]] \
  || fail "weather teardown smoke exited $weather_teardown_rc"
grep -F 'weather pending refresh teardown passed' \
  <<<"$weather_teardown_output" >/dev/null \
  || fail "weather teardown success marker is missing"
if grep -Eq 'Internal error|TypeError|ReferenceError|Binding loop|Unable to assign' \
    <<<"$weather_teardown_output"; then
  fail "weather teardown produced a QML lifecycle warning"
fi
[[ -f $tmpdir/teardown-curl.log ]] \
  || fail "weather teardown fixture was not called"
[[ $(wc -l <"$tmpdir/teardown-curl.log") -eq 1 ]] \
  || fail "destroyed weather service started a pending refresh"

mkdir -p "$tmpdir/location-runtime"
chmod 700 "$tmpdir/location-runtime"
install -m 0644 "$repo_root/tests/fixtures/ShinigamiPanelTest.qml" \
  "$tmpdir/center/ShinigamiPanel.qml"
install -m 0755 "$repo_root/tests/fixtures/weather-geocode-curl" \
  "$tmpdir/bin/curl"
install -m 0755 "$repo_root/tests/fixtures/weather-location-helper" \
  "$tmpdir/bin/omarchy-weather-location"
install -m 0644 "$repo_root/tests/weather-panel-location-smoke.qml" \
  "$tmpdir/shell.qml"

set +e
location_output=$(timeout 8 env \
  HOME="$tmpdir/weather-home" \
  PATH="$tmpdir/bin:$PATH" \
  WEATHER_LOCATION_LOG="$tmpdir/location.log" \
  QT_QPA_PLATFORM=offscreen \
  WAYLAND_DISPLAY= \
  XDG_RUNTIME_DIR="$tmpdir/location-runtime" \
  QML_IMPORT_PATH="$omarchy_path/shell${QML_IMPORT_PATH:+:$QML_IMPORT_PATH}" \
  QML2_IMPORT_PATH="$omarchy_path/shell${QML2_IMPORT_PATH:+:$QML2_IMPORT_PATH}" \
  "$quickshell_bin" -p "$tmpdir" 2>&1)
location_rc=$?
set -e

printf '%s\n' "$location_output"
[[ $location_rc -eq 0 ]] || fail "weather location smoke exited $location_rc"
grep -F 'weather panel location smoke passed' <<<"$location_output" >/dev/null \
  || fail "weather location success marker missing"
if grep -Eq 'weather-panel-location-smoke:|TypeError|ReferenceError|Binding loop|Unable to assign' \
    <<<"$location_output"; then
  fail "weather location QML runtime error detected"
fi
[[ -f $tmpdir/location.log ]] || fail "weather location helper was not called"
grep -Fx -- '--set|Berlin|52.52,13.405' "$tmpdir/location.log" >/dev/null \
  || fail "manual weather coordinates were not persisted"
grep -Fx -- '--clear' "$tmpdir/location.log" >/dev/null \
  || fail "automatic weather location was not restored"
[[ $(wc -l <"$tmpdir/location.log") -eq 2 ]] \
  || fail "unexpected weather location helper calls"

center_widget="$repo_root/shinigami.center/BarWidget.qml"
center_service="$repo_root/shinigami.center/Service.qml"
weather_panel="$repo_root/shinigami.center/WeatherPanel.qml"
rg -U -q 'Presentation\.PillSurface \{\n([^\n]*\n)*[[:space:]]*anchors\.verticalCenter: parent\.verticalCenter\n[[:space:]]*height: root\.tokens \? root\.tokens\.pillHeight : 0' \
  "$center_widget" \
  || fail "G8 pill does not retain the exact shared pill height"
if rg -q 'anchors\.(top|bottom)Margin:.*pillHeight' "$center_widget"; then
  fail "G8 pill height still depends on independently rounded margins"
fi
rg -q 'serviceFor\("shinigami\.center"\)' "$center_widget" \
  || fail "center view does not resolve its shared service"
rg -q 'serviceFor\("shinigami\.status"\)' "$center_widget" \
  || fail "center view does not resolve the shared status service"
if rg -q 'bar\.(clockService|weatherService|statusService)' \
    "$repo_root/shinigami.center"; then
  fail "center plugin depends on transitional bar-owned feature state"
fi
rg -q '^  ClockService \{ id: clockState \}$' "$center_service" \
  || fail "center service does not own one clock source"
rg -q '^  WeatherService \{' "$center_service" \
  || fail "center service does not own one weather source"
if rg -q 'StatusService|firstPartyServiceFor\("omarchy\.(idle|notifications)' \
    "$center_service"; then
  fail "center service duplicates the shared status owner"
fi
rg -q 'running: root\.enabled' \
  "$repo_root/shinigami.center/WeatherService.qml" \
  || fail "weather refresh is not service-lifecycle bounded"
if rg -q 'registered(Source|Component)\("omarchy\.weather"\)' "$center_widget"; then
  fail "center instantiates Quattro weather beside the Shinigami weather owner"
fi
rg -q 'WeatherPanel\.qml' "$repo_root/shinigami.center/WeatherWidget.qml" \
  || fail "weather facade does not lazy-load the V1 panel"
rg -q 'forecastDays' "$repo_root/shinigami.center/WeatherService.qml" \
  || fail "weather service does not own forecast state"
rg -q '\.local/state/omarchy/settings/weather\.json' \
  "$repo_root/shinigami.center/WeatherService.qml" \
  || fail "weather service ignores the Quattro location contract"
for location_contract in \
  'WeatherLocationModel.parseGeocodingResults' \
  'geocoding-api.open-meteo.com/v1/search' \
  '["omarchy-weather-location", "--set"' \
  '["omarchy-weather-location", "--clear"]' \
  'blocked: panel.editingLocation' \
  'enabled: panel.locationCanCommit' \
  'locationError = "No matching location"' \
  'readonly property string geocodeLanguage: "de"' \
  'id: locationHoverSurface' \
  'width: parent.width + 8' \
  'background: Rectangle {' \
  'radius: panel.controlRadius'; do
  rg -Fq "$location_contract" "$weather_panel" \
    || fail "weather location contract missing: $location_contract"
done
rg -Fq 'embed.resolveComponent("shinigami.center", "omarchy.system-update")' "$center_widget" \
  || fail "center does not retain the official update action owner"
if rg -U -q 'onLoaded: \{[^}]*root\.scheduleOfficialSync' "$center_widget"; then
  fail "loaded center children recursively reschedule their own loaders"
fi
rg -Fq 'tooltipText: ""' "$center_widget" \
  || fail "date label still exposes a tooltip Rise does not show"

rise_clock="$repo_root/shinigami.center/rise/components/ClockWidget.qml"
rg -Fq 'font.pixelSize: 12' "$rise_clock" \
  || fail "Rise clock lost its 12 px typography"
rg -Fq 'font.letterSpacing: 1' "$rise_clock" \
  || fail "Rise clock lost its letter spacing"
rg -Fq 'days[now.getDay()] + ", " + now.getDate() + " " + months[now.getMonth()] + " " + now.getFullYear()' \
  "$rise_clock" || fail "Rise clock tooltip text drifted"

weather_widget="$repo_root/shinigami.center/WeatherWidget.qml"
if rg -q 'text: root\.weatherService.*(temp|description|place)' "$weather_widget"; then
  fail "weather bar icon is no longer glyph-only"
fi
rg -Fq 'font.pixelSize: 14' "$weather_widget" \
  || fail "weather bar glyph lost its 14 px typography"
for weather_tooltip in \
  'Weather stale · ' \
  'Weather offline' \
  'Weather…' \
  'weatherService.description ? " / " + weatherService.description : ""'; do
  rg -Fq "$weather_tooltip" "$weather_widget" \
    || fail "weather tooltip contract missing: $weather_tooltip"
done

calendar_panel="$repo_root/shinigami.center/CalendarPanel.qml"
rg -Fq 'property Process agendaReader: Process {' "$calendar_panel" \
  || fail "calendar agenda process is not an owned named property"
rg -Fq 'contentWidth: fittedContentWidth(280)' "$calendar_panel" \
  || fail "calendar popup lost its 280 px Rise width"
rg -Fq 'centerOnBar: true' "$calendar_panel" \
  || fail "calendar popup is no longer centered on the bar"
rg -Fq 'model: ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]' "$calendar_panel" \
  || fail "calendar weekdays are no longer Monday-first"
rg -Fq 'agendaEvents.slice(0, 4)' "$calendar_panel" \
  || fail "calendar agenda is no longer limited to four rows"
rg -Fq 'selectedDay || displayDate.getDate()' "$calendar_panel" \
  || fail "calendar agenda lost Rise's zero-means-today selection"
rg -Fq '    monthOffset--' "$calendar_panel" \
  || fail "calendar previous-month navigation still invents a selection"
rg -Fq '    monthOffset++' "$calendar_panel" \
  || fail "calendar next-month navigation still invents a selection"
rg -Fq 'selectedDay = 0' "$calendar_panel" \
  || fail "calendar reset no longer restores Rise's today state"
rg -Fq 'panel.monthOffset === 0 && panel.selectedDay === modelData.day' "$calendar_panel" \
  || fail "calendar selection ring escapes the current month"
rg -Fq 'height: 18' "$calendar_panel" \
  || fail "calendar agenda lost Rise's 18 px row height"
rg -Fq 'CalendarModel.calendarColor(agendaRow.modelData)' "$calendar_panel" \
  || fail "calendar agenda lost Rise's calendar color stripe"
rg -Fq 'String(agendaRow.modelData.start || "").slice(11, 16)' "$calendar_panel" \
  || fail "calendar agenda time column drifted from Rise"
rg -Fq 'width: agendaRow.width - 88' "$calendar_panel" \
  || fail "calendar agenda title column drifted from Rise"
rg -Fq 'function calendarColor(event)' "$repo_root/shinigami.center/CalendarModel.js" \
  || fail "calendar model lost Rise's event color helper"
rg -q 'component CalendarAction: Rectangle' "$calendar_panel" \
  || fail "calendar navigation does not own its V1 action appearance"
rg -q 'Presentation\.ShinigamiPillToolTip \{' "$calendar_panel" \
  || fail "calendar navigation bypasses the Shinigami tooltip"
if rg -q 'Ui\.PanelActionButton' "$calendar_panel"; then
  fail "calendar navigation still uses the host tooltip appearance"
fi

weather_radar="$repo_root/shinigami.center/WeatherRadar.qml"
rg -Fq 'RAINVIEWER RADAR · ESRI IMAGERY' "$weather_radar" \
  || fail "weather panel lost Rise's radar heading"
rg -Fq 'https://api.rainviewer.com/public/weather-maps.json' "$weather_radar" \
  || fail "weather radar lost Rise's metadata endpoint"
rg -Fq 'running: radar.tilesActive && radar.visible' "$weather_radar" \
  || fail "weather radar metadata is not lazy while the panel is closed"
rg -Fq 'tilesActive: !!panel && panel.open === true && located' "$weather_radar" \
  || fail "weather radar lost its panel-open ownership gate"
rg -Fq 'tilecache.rainviewer.com' "$weather_radar" \
  || fail "weather radar lost Rise's validated tile host"
rg -Fq 'World_Imagery/MapServer/tile/' "$weather_radar" \
  || fail "weather radar lost Rise's imagery source"
rg -Fq 'model: radar.tilesActive ? 9 : 0' "$weather_radar" \
  || fail "weather radar tiles are not lazy"
rg -Fq 'Weather location is unavailable' "$weather_radar" \
  || fail "weather radar lost its no-location state"
rg -Fq 'WeatherRadar {' "$weather_panel" \
  || fail "weather panel does not embed the Rise-parity radar"
rg -Fq 'hostPanel: panel' "$weather_panel" \
  || fail "weather radar is not owned by the weather panel"
rg -Fq 'fittedContentHeight(contentColumn.implicitHeight,' "$weather_panel" \
  || fail "weather panel lost its viewport fit"
if rg -U -q 'fittedContentHeight\(contentColumn\.implicitHeight,\s*520\)' "$weather_panel"; then
  fail "weather panel still clips the embedded radar"
fi

printf 'center plugin regression passed\n'
