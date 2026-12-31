#!/usr/bin/env python3
"""Regenerate weather/news data inside index.html for the iPad 2 display."""
import datetime
import html
import json
import re
import urllib.request
import xml.etree.ElementTree as ET

WEATHER_URL = (
    "https://api.open-meteo.com/v1/forecast?latitude=22.62&longitude=120.31"
    "&current=temperature_2m,relative_humidity_2m,apparent_temperature,weather_code"
    "&hourly=relative_humidity_2m"
    "&daily=weather_code,temperature_2m_max,temperature_2m_min,"
    "precipitation_probability_max,precipitation_sum"
    "&past_days=1&forecast_days=7&timezone=Asia%2FTaipei"
)
NEWS_URL = "https://feeds.feedburner.com/rsscna/politics"
CODES = {0: "晴", 1: "大致晴朗", 2: "多雲", 3: "陰", 45: "霧", 48: "霧",
         51: "毛毛雨", 53: "毛毛雨", 55: "毛毛雨", 61: "小雨", 63: "雨",
         65: "大雨", 80: "陣雨", 81: "陣雨", 82: "大陣雨", 95: "雷雨",
         96: "雷雨", 99: "雷雨"}


SYMBOLS = {0: "☀", 1: "🌤", 2: "⛅", 3: "☁", 45: "🌫", 48: "🌫",
           51: "🌦", 53: "🌦", 55: "🌦", 61: "🌧", 63: "🌧", 65: "🌧",
           80: "🌦", 81: "🌧", 82: "🌧", 95: "⛈", 96: "⛈", 99: "⛈"}


def code(c):
    return CODES.get(c, "天氣代碼" + str(c))


def symbol(c):
    return SYMBOLS.get(c, "☁")


def big_icon(c):
    sun = ('<circle cx="48" cy="48" r="20" fill="#ffd75e"/>'
           '<g stroke="#ffd75e" stroke-width="7" stroke-linecap="round">'
           '<line x1="48" y1="4" x2="48" y2="18"/><line x1="48" y1="78" x2="48" y2="92"/>'
           '<line x1="4" y1="48" x2="18" y2="48"/><line x1="78" y1="48" x2="92" y2="48"/>'
           '<line x1="17" y1="17" x2="27" y2="27"/><line x1="69" y1="69" x2="79" y2="79"/>'
           '<line x1="79" y1="17" x2="69" y2="27"/><line x1="27" y1="69" x2="17" y2="79"/></g>')
    cloud = ('<path d="M28 72 a18 18 0 1 1 4-35 a24 24 0 0 1 44 6 a16 16 0 1 1 -2 29 z" fill="#cfd8de"/>')
    rain = cloud + ('<g stroke="#5db9ff" stroke-width="7" stroke-linecap="round">'
                    '<line x1="34" y1="80" x2="30" y2="92"/><line x1="52" y1="80" x2="48" y2="92"/>'
                    '<line x1="70" y1="80" x2="66" y2="92"/></g>')
    thunder = cloud + '<polygon points="52,66 38,90 50,90 44,98 66,76 54,76 62,66" fill="#ffd75e"/>'
    fog = ('<g stroke="#aebfca" stroke-width="8" stroke-linecap="round">'
           '<line x1="16" y1="34" x2="80" y2="34"/><line x1="24" y1="52" x2="88" y2="52"/>'
           '<line x1="16" y1="70" x2="80" y2="70"/></g>')
    part = ('<circle cx="34" cy="34" r="16" fill="#ffd75e"/>'
            '<path d="M34 84 a16 16 0 1 1 3-31 a22 22 0 0 1 40 5 a15 15 0 1 1 -2 26 z" fill="#cfd8de"/>')
    if c == 0:
        body = sun
    elif c in (1, 2):
        body = part
    elif c in (45, 48):
        body = fog
    elif c in (95, 96, 99):
        body = thunder
    elif c in (51, 53, 55, 61, 63, 65, 80, 81, 82):
        body = rain
    else:
        body = cloud
    return '<svg width="96" height="96" viewBox="0 0 96 96">%s</svg>' % body


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "ipad2-display/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def main():
    w = json.loads(fetch(WEATHER_URL).decode("utf-8"))
    root = ET.fromstring(fetch(NEWS_URL))
    items = []
    for it in root.iter("item"):
        t = (it.findtext("title") or "").strip()
        d = (it.findtext("pubDate") or "").strip()
        link = (it.findtext("link") or "").strip()
        if t:
            items.append((t, d, link))
        if len(items) >= 8:
            break
    news = "".join(
        '<li><a href="%s">%s</a> <span class="nt">%s</span></li>' % (
            html.escape(link, quote=True), html.escape(t), html.escape(d[5:22]))
        for t, d, link in items
    )
    cur, daily = w["current"], w["daily"]
    hum = w["hourly"]["relative_humidity_2m"][:24]
    yavg = round(sum(hum) / len(hum))
    rows = ""
    for i in range(1, 8):
        pop = daily["precipitation_probability_max"][i]
        rows += "<tr><td>%s</td><td><span class=\"wx\">%s</span> %s</td><td>%s-%s°C</td><td>%s%%</td></tr>" % (
            daily["time"][i][5:], symbol(daily["weather_code"][i]), code(daily["weather_code"][i]),
            round(daily["temperature_2m_min"][i]), round(daily["temperature_2m_max"][i]),
            pop if pop is not None else "-")
    tmax, tmin = daily["temperature_2m_max"][1], daily["temperature_2m_min"][1]
    pop = daily["precipitation_probability_max"][1] or 0
    psum = daily["precipitation_sum"][1] or 0
    if tmax >= 30:
        cloth = "短袖、透氣衣物"
    elif tmax >= 26:
        cloth = "短袖或薄長袖"
    elif tmax >= 21:
        cloth = "薄長袖"
    elif tmax >= 16:
        cloth = "長袖加外套"
    elif tmax >= 11:
        cloth = "毛衣加厚外套"
    else:
        cloth = "保暖衣物、厚外套"
    if tmax - tmin >= 8:
        cloth += "，早晚溫差大，帶件外套"
    umb = "建議帶傘" if (pop >= 50 or psum >= 3) else (
        "建議帶折傘備用" if (pop >= 20 or psum >= 0.5) else "可不帶傘")
    now = datetime.datetime.now(
        datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M")

    page = open("index.html", encoding="utf-8").read()
    page = re.sub(r'<span id="wxSymbol">.*?</span>',
                  '<span id="wxSymbol">%s</span>' % big_icon(cur["weather_code"]),
                  page, flags=re.S)
    page = re.sub(r'<span id="temp">.*?</span>',
                  '<span id="temp">%s°C</span>' % round(cur["temperature_2m"], 1),
                  page, flags=re.S)
    page = re.sub(r'<div class="line" id="cond">.*?</div>',
                  '<div class="line" id="cond">%s，體感 %s°C，濕度 %s%%</div>' % (
                      code(cur["weather_code"]), round(cur["apparent_temperature"], 1),
                      cur["relative_humidity_2m"]), page, flags=re.S)
    page = re.sub(r'<div class="line">今日 .*?</div>',
                  '<div class="line">今日 %s-%s°C，降雨機率 %s%%，預估雨量 %s mm</div>' % (
                      round(tmin), round(tmax), pop, psum), page, flags=re.S)
    page = re.sub(r'<div class="line">昨日 .*?</div>',
                  '<div class="line">昨日 %s %s，%s-%s°C，濕度平均 %s%%（%s-%s%%）</div>' % (
                      symbol(daily["weather_code"][0]), code(daily["weather_code"][0]),
                      round(daily["temperature_2m_min"][0]),
                      round(daily["temperature_2m_max"][0]), yavg, min(hum), max(hum)),
                  page, flags=re.S)
    page = re.sub(r'<div class="advice">穿衣建議：.*?</div>',
                  '<div class="advice">穿衣建議：%s</div>' % cloth, page, flags=re.S)
    page = re.sub(r'(<div class="advice">雨具：).*?( <button)',
                  r'\g<1>%s\g<2>' % umb, page, flags=re.S)
    page = re.sub(r'<div id="status">.*?</div>',
                  '<div id="status">資料時間 %s</div>' % now, page, flags=re.S)
    page = re.sub(r'<table>.*?</table>', '<table>%s</table>' % rows, page, flags=re.S)
    page = re.sub(r'<ul id="newsList">.*?</ul>', '<ul id="newsList">%s</ul>' % news, page, flags=re.S)
    page = re.sub(r'<ul id="newsListBig">.*?</ul>', '<ul id="newsListBig">%s</ul>' % news, page, flags=re.S)
    open("index.html", "w", encoding="utf-8").write(page)
    print("updated", now, "news", len(items))


if __name__ == "__main__":
    main()
