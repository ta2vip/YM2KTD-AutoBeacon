import asyncio, datetime as d, json, pathlib, subprocess
import requests, edge_tts
from zoneinfo import ZoneInfo
tz=ZoneInfo("Europe/Istanbul")
now=d.datetime.now(tz)
site=pathlib.Path("site"); site.mkdir(exist_ok=True)
def get(url,params):
    r=requests.get(url,params=params,timeout=25); r.raise_for_status(); return r.json()
try:
    w=get("https://api.open-meteo.com/v1/forecast",{"latitude":39.8468,"longitude":33.5153,"current":"temperature_2m,weather_code","timezone":"Europe/Istanbul"})["current"]
    c=int(w["weather_code"])
    condition="açık" if c==0 else "parçalı bulutlu" if c<=2 else "kapalı" if c==3 else "sisli" if c<=48 else "kar yağışlı" if 71<=c<=77 or 85<=c<=86 else "yağışlı"
    weather=f"Kırıkkale'de hava {condition}, sıcaklık {round(w['temperature_2m'])} derece."
except Exception:
    weather="Güncel hava durumu bilgisi alınamadı."
try:
    start=now-d.timedelta(hours=24)
    events=get("https://servisnet.afad.gov.tr/apigateway/deprem/apiv2/event/filter",{"start":start.strftime("%Y-%m-%dT%H:%M:%S"),"end":now.strftime("%Y-%m-%dT%H:%M:%S"),"minmag":4,"format":"json"})
    if not isinstance(events,list): raise ValueError("Unexpected AFAD response")
    selected=[]; unknown=False
    for e in events:
        if float(e["magnitude"])<4: continue
        country=str(e.get("country") or "").casefold()
        if not country:
            unknown=True; continue
        if country not in ("türkiye","turkey","turkiye"): continue
        selected.append(e)
    quake=f"AFAD verilerine göre Türkiye'de son yirmi dört saatte dört ve üzeri büyüklükte doğrulanabilen {len(selected)} deprem kaydedildi."
    for e in selected[:5]:
        quake+=f" {e.get('location','Konum belirtilmedi')}, büyüklük {e['magnitude']}."
    if unknown: quake+=" Bazı kayıtların ülke bilgisi doğrulanamadı."
except Exception:
    quake="AFAD güncel deprem bilgisi alınamadı."
text=f"Burası Yankee Mike Two Kilo Tango Delta, Kırıkkale KİTRAD rölesi. Bülten hazırlanma saati {now:%H:%M}. {weather} {quake} Tüm amatör telsizcilere yetmiş üç."
asyncio.run(edge_tts.Communicate(text,"tr-TR-AhmetNeural",rate="-5%").save("voice.mp3"))
subprocess.run(["ffmpeg","-y","-i","voice.mp3","-ar","8000","-ac","1","-c:a","pcm_u8",str(site/"beacon.wav")],check=True)
(site/"announcement.txt").write_text(text,encoding="utf-8")
(site/"status.json").write_text(json.dumps({"generated_at":now.isoformat(),"voice":"tr-TR-AhmetNeural"}))
