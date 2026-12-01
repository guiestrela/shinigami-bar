import QtQuick
import Quickshell
import "center" as Center

ShellRoot {
  id: root

  property int attempts: 0

  Center.WeatherService {
    id: weather
    enabled: true
  }

  Timer {
    interval: 50
    repeat: true
    running: true
    onTriggered: {
      root.attempts++
      if (weather.loaded) {
        if (weather.weatherProvider !== "open-meteo"
            || weather.tempC !== "22" || weather.tempF !== "71.6"
            || weather.feelsC !== "21.5"
            || weather.description !== "Mainly clear"
            || weather.place !== "Testville"
            || weather.forecastDays.length !== 3
            || weather.unavailable) {
          console.error("weather fallback smoke: invalid fallback report")
          Qt.exit(1)
          throw new Error("weather fallback smoke: invalid fallback report")
        }
        stop()
        console.log("weather fallback smoke passed")
        Qt.exit(0)
        return
      }
      if (root.attempts >= 100) {
        console.error("weather fallback smoke: fallback did not load")
        Qt.exit(1)
        throw new Error("weather fallback smoke: fallback did not load")
      }
    }
  }
}
