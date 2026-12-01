.pragma library
.import "WeatherLocationModel.js" as Location

// Parser budget only. Actual acquisition bytes are the reader's responsibility.
function object(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value)
}

function decimal(value, minimum, maximum, integral) {
  if (typeof value !== "string" && typeof value !== "number") return null
  var text = String(value)
  if (text.length > 16 || !/^-?[0-9]+(?:\.[0-9]+)?$/.test(text)) return null
  var number = Number(text)
  if (!isFinite(number) || number < minimum || number > maximum
      || (integral && Math.floor(number) !== number)) return null
  return text
}

function labelList(value) {
  // Absent descriptive metadata stays optional; malformed supplied metadata
  // does not become an empty successful label.
  if (value === undefined || value === null) return ""
  if (!Array.isArray(value) || value.length > 1) return null
  if (value.length === 0) return ""
  if (!object(value[0])) return null
  return Location.boundedText(value[0].value, true)
}

function dateKey(value) {
  if (typeof value !== "string" || !/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(value)) return null
  var year = Number(value.slice(0, 4))
  var month = Number(value.slice(5, 7))
  var day = Number(value.slice(8, 10))
  if (year < 1 || month < 1 || month > 12 || day < 1) return null
  var date = new Date(0)
  date.setUTCFullYear(year, month - 1, day)
  date.setUTCHours(0, 0, 0, 0)
  return date.getUTCFullYear() === year && date.getUTCMonth() === month - 1
    && date.getUTCDate() === day ? value : null
}

function solarClock(value, kind) {
  if (value === undefined || value === null || value === ""
      || value === "No " + kind) return ""
  if (typeof value !== "string") return null
  var match = value.match(/^(0?[1-9]|1[0-2]):([0-5][0-9])\s*([AP]M)$/i)
  return match ? value : null
}

function forecast(day) {
  if (!object(day)) return null
  var date = dateKey(day.date)
  var minC = decimal(day.mintempC, -150, 150, false)
  var maxC = decimal(day.maxtempC, -150, 150, false)
  var minF = decimal(day.mintempF, -238, 302, false)
  var maxF = decimal(day.maxtempF, -238, 302, false)
  if (date === null || minC === null || maxC === null || minF === null || maxF === null
      || Number(minC) > Number(maxC) || Number(minF) > Number(maxF)) return null
  var hourly = day.hourly
  if (!Array.isArray(hourly) || hourly.length < 1 || hourly.length > 24) return null
  var rain = 0
  var code = ""
  var previous = -1
  for (var index = 0; index < hourly.length; index++) {
    var hour = hourly[index]
    if (!object(hour)) return null
    var time = decimal(hour.time, 0, 2359, true)
    var chance = decimal(hour.chanceofrain, 0, 100, false)
    var hourCode = decimal(hour.weatherCode, 0, 999, true)
    if (time === null || chance === null || hourCode === null) return null
    var clock = Number(time)
    if (clock % 100 >= 60) return null
    var minutes = Math.floor(clock / 100) * 60 + clock % 100
    if (minutes <= previous) return null
    previous = minutes
    rain = Math.max(rain, Number(chance))
    // Preserve V1's fifth-hour record (or first for a short forecast).
    if (index === (hourly.length > 4 ? 4 : 0)) code = hourCode
  }
  var sunrise = ""
  var sunset = ""
  if (day.astronomy !== undefined && day.astronomy !== null) {
    if (!Array.isArray(day.astronomy) || day.astronomy.length > 1) return null
    if (day.astronomy.length === 1) {
      var astronomy = day.astronomy[0]
      if (!object(astronomy)) return null
      sunrise = solarClock(astronomy.sunrise, "sunrise")
      sunset = solarClock(astronomy.sunset, "sunset")
      if (sunrise === null || sunset === null) return null
    }
  }
  return { date: date, minC: minC, maxC: maxC, minF: minF, maxF: maxF,
    code: code, rain: rain, sunrise: sunrise, sunset: sunset }
}

function wttrCodeFromWmo(rawCode) {
  var code = Number(rawCode)
  switch (code) {
    case 0: return 113
    case 1:
    case 2: return 116
    case 3: return 122
    case 45:
    case 48: return 248
    case 51:
    case 53:
    case 55: return 176
    case 56:
    case 57: return 185
    case 61:
    case 63: return 296
    case 65: return 308
    case 66:
    case 67: return 374
    case 71:
    case 73: return 326
    case 75: return 338
    case 77: return 227
    case 80:
    case 81: return 353
    case 82: return 359
    case 85: return 323
    case 86: return 332
    case 95: return 386
    case 96:
    case 99: return 395
    default: return null
  }
}

function descriptionForWmo(rawCode) {
  var code = Number(rawCode)
  if (code === 0) return "Clear"
  if (code === 1) return "Mainly clear"
  if (code === 2) return "Partly cloudy"
  if (code === 3) return "Overcast"
  if (code === 45 || code === 48) return "Fog"
  if (code >= 51 && code <= 57) return "Drizzle"
  if (code >= 61 && code <= 67) return "Rain"
  if (code >= 71 && code <= 77) return "Snow"
  if (code >= 80 && code <= 82) return "Rain showers"
  if (code === 85 || code === 86) return "Snow showers"
  if (code === 95 || code === 96 || code === 99) return "Thunderstorm"
  return ""
}

function convertedDecimal(value, multiplier, offset, minimum, maximum) {
  var converted = Math.round((Number(value) * multiplier + offset) * 10) / 10
  return decimal(converted, minimum, maximum, false)
}

function openMeteoReport(report) {
  var current = report.current
  var daily = report.daily
  if (!object(current) || !object(daily)) return null

  var currentCode = decimal(current.weather_code, 0, 99, true)
  var isDay = decimal(current.is_day, 0, 1, true)
  var tempC = decimal(current.temperature_2m, -150, 150, false)
  var feelsC = decimal(current.apparent_temperature, -150, 150, false)
  var humidity = decimal(current.relative_humidity_2m, 0, 100, false)
  var windKmh = decimal(current.wind_speed_10m, 0, 600, false)
  if (currentCode === null || isDay === null || tempC === null
      || feelsC === null || humidity === null || windKmh === null
      || (Number(isDay) !== 0 && Number(isDay) !== 1)) return null

  var mappedCurrentCode = wttrCodeFromWmo(currentCode)
  var description = descriptionForWmo(currentCode)
  var tempF = convertedDecimal(tempC, 9 / 5, 32, -238, 302)
  var feelsF = convertedDecimal(feelsC, 9 / 5, 32, -238, 302)
  var windMph = convertedDecimal(windKmh, 0.621371, 0, 0, 400)
  if (mappedCurrentCode === null || description === "" || tempF === null
      || feelsF === null || windMph === null) return null

  var fields = ["time", "weather_code", "temperature_2m_min",
    "temperature_2m_max", "precipitation_probability_max"]
  var count = daily.time
  if (!Array.isArray(count) || count.length < 1 || count.length > 3) return null
  for (var fieldIndex = 0; fieldIndex < fields.length; fieldIndex++) {
    var values = daily[fields[fieldIndex]]
    if (!Array.isArray(values) || values.length !== count.length) return null
  }

  var forecastDays = []
  for (var index = 0; index < count.length; index++) {
    var date = dateKey(daily.time[index])
    var dayCode = decimal(daily.weather_code[index], 0, 99, true)
    var minC = decimal(daily.temperature_2m_min[index], -150, 150, false)
    var maxC = decimal(daily.temperature_2m_max[index], -150, 150, false)
    var rain = decimal(daily.precipitation_probability_max[index], 0, 100, false)
    if (date === null || dayCode === null || minC === null || maxC === null
        || rain === null || !(Number(minC) <= Number(maxC))) return null
    var mappedDayCode = wttrCodeFromWmo(dayCode)
    var minF = convertedDecimal(minC, 9 / 5, 32, -238, 302)
    var maxF = convertedDecimal(maxC, 9 / 5, 32, -238, 302)
    if (mappedDayCode === null || minF === null || maxF === null
        || !(Number(minF) <= Number(maxF))) return null
    if (index > 0) {
      var previous = new Date(forecastDays[index - 1].date + "T00:00:00Z").getTime()
      var currentDate = new Date(date + "T00:00:00Z").getTime()
      if (currentDate !== previous + 86400000) return null
    }
    forecastDays.push({ date: date, minC: minC, maxC: maxC, minF: minF,
      maxF: maxF, code: String(mappedDayCode), rain: Number(rain) })
  }

  return {
    code: String(mappedCurrentCode),
    isDay: Number(isDay),
    tempC: tempC,
    tempF: tempF,
    feelsC: feelsC,
    feelsF: feelsF,
    description: description,
    place: "",
    country: "",
    humidity: humidity,
    windKmh: windKmh,
    windMph: windMph,
    sunrise: "",
    sunset: "",
    forecastDays: forecastDays
  }
}

function parse(raw) {
  if (typeof raw !== "string" || raw.length === 0 || raw.length > 131072) return null
  try {
    var report = JSON.parse(raw)
    if (object(report) && object(report.current) && object(report.daily))
      return openMeteoReport(report)
    if (!object(report) || (report.error !== undefined && report.error !== false)
        || !Array.isArray(report.current_condition) || report.current_condition.length !== 1
        || !object(report.current_condition[0])
        || !Array.isArray(report.weather) || report.weather.length < 1 || report.weather.length > 3) return null
    var current = report.current_condition[0]
    var candidate = {
      code: decimal(current.weatherCode, 0, 999, true),
      tempC: decimal(current.temp_C, -150, 150, false),
      tempF: decimal(current.temp_F, -238, 302, false),
      feelsC: decimal(current.FeelsLikeC, -150, 150, false),
      feelsF: decimal(current.FeelsLikeF, -238, 302, false),
      humidity: decimal(current.humidity, 0, 100, false),
      windKmh: decimal(current.windspeedKmph, 0, 600, false),
      windMph: decimal(current.windspeedMiles, 0, 400, false),
      description: labelList(current.weatherDesc), place: "", country: "",
      sunrise: "", sunset: "", forecastDays: []
    }
    for (var field in candidate) if (candidate[field] === null) return null
    if (report.nearest_area !== undefined && report.nearest_area !== null) {
      if (!Array.isArray(report.nearest_area) || report.nearest_area.length > 1) return null
      if (report.nearest_area.length === 1) {
        if (!object(report.nearest_area[0])) return null
        candidate.place = labelList(report.nearest_area[0].areaName)
        candidate.country = labelList(report.nearest_area[0].country)
        if (candidate.place === null || candidate.country === null) return null
      }
    }
    for (var index = 0; index < report.weather.length; index++) {
      var day = forecast(report.weather[index])
      if (day === null) return null
      if (index > 0) {
        var previous = new Date(candidate.forecastDays[index - 1].date + "T00:00:00Z").getTime()
        var currentDate = new Date(day.date + "T00:00:00Z").getTime()
        if (currentDate - previous !== 86400000) return null
      }
      if (index === 0) {
        candidate.sunrise = day.sunrise
        candidate.sunset = day.sunset
      }
      candidate.forecastDays.push({ date: day.date, minC: day.minC, maxC: day.maxC,
        minF: day.minF, maxF: day.maxF, code: day.code, rain: day.rain })
    }
    return candidate
  } catch (_error) {
    return null
  }
}
