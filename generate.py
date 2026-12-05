import asyncio, datetime as d, json, pathlib, subprocess, time, hashlib, wave
import requests, edge_tts
from zoneinfo import ZoneInfo
tz=ZoneInfo("Europe/Istanbul")
now=d.datetime.now(tz)
site=pathlib.Path("site"); site.mkdir(exist_ok=True)
minute=now.hour*60+now.minute
night=minute>=1410 or minute<480
closing=1380<=minute<1410
selected=[]
new_events=[]
def get(url,params):
    for attempt in range(3):
        try:
            r=requests.get(url,params=params,timeout=15); r.raise_for_status(); return r.json()
        except Exception:
            if attempt==2: raise
            time.sleep(3*(attempt+1))
try:
    w=get("https://api.open-meteo.com/v1/forecast",{"latitude":39.8468,"longitude":33.5153,"current":"temperature_2m,weather_code","timezone":"Europe/Istanbul"})["current"]
    c=int(w["weather_code"])
    condition="açık" if c==0 else "parçalı bulutlu" if c<=2 else "kapalı" if c==3 else "sisli" if c<=48 else "kar yağışlı" if 71<=c<=77 or 85<=c<=86 else "yağışlı"
    weather=f"Kırıkkale'de hava {condition}, sıcaklık {round(w['temperature_2m'])} derece."
except Exception as exc:
    print(f"Open-Meteo failed: {exc!r}", flush=True)
    try:
        fallback=get("https://wttr.in/39.8468,33.5153",{"format":"j1"})["current_condition"][0]
        temp=round(float(fallback["temp_C"]))
        code=int(fallback["weatherCode"])
        condition="açık" if code==113 else "parçalı bulutlu" if code==116 else "kapalı" if code in (119,122) else "sisli" if code in (143,248,260) else "kar yağışlı" if code in (179,227,230,320,323,326,329,332,335,338,368,371,392,395) else "yağışlı"
        weather=f"Kırıkkale'de hava {condition}, sıcaklık {temp} derece."
    except Exception as backup_exc:
        print(f"Backup weather failed: {backup_exc!r}", flush=True)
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
        try:
            stamp=d.datetime.fromisoformat(str(e["date"]).replace("Z","+00:00"))
            if stamp.tzinfo is None: stamp=stamp.replace(tzinfo=tz)
            if now-d.timedelta(minutes=120)<stamp<=now: new_events.append(e)
        except (KeyError,ValueError,TypeError): pass
    quake=f"AFAD verilerine göre Türkiye'de son yirmi dört saatte dört ve üzeri büyüklükte doğrulanabilen {len(selected)} deprem kaydedildi."
    for e in selected[:5]:
        quake+=f" {e.get('location','Konum belirtilmedi')}, büyüklük {e['magnitude']}."
    if not selected and not unknown:
        quake="AFAD verilerine göre son yirmi dört saat içerisinde Türkiye’de dört ve üzeri büyüklükte deprem kaydedilmemiştir."
    elif not selected and unknown:
        quake="AFAD kayıtlarında Türkiye için deprem bilgisi kesin olarak doğrulanamadı."
    elif unknown: quake+=" Bazı kayıtların ülke bilgisi doğrulanamadı."
except Exception:
    quake="AFAD güncel deprem bilgisi alınamadı."
intro="Burası Yanki Mayk İki Kilo Tango Delta, Kırıkkale KITRAD rölesi."
months=("Ocak","Şubat","Mart","Nisan","Mayıs","Haziran","Temmuz","Ağustos","Eylül","Ekim","Kasım","Aralık")
days=("Pazartesi","Salı","Çarşamba","Perşembe","Cuma","Cumartesi","Pazar")
date_text=f"Bugün {now.day} {months[now.month-1]} {now.year}, günlerden {days[now.weekday()]}."
greeting="günaydınlar" if now.hour<12 else "iyi günler" if now.hour<18 else "iyi akşamlar" if now.hour<23 else "iyi geceler"
mode="routine"
morning_date=f" {date_text}" if 480<=minute<510 else ""
text=f"{intro}{morning_date} Dinlemede olan tüm amatör telsizcilere {greeting}. {weather} {quake} Yetmiş üç."
if closing:
    mode="closing"
    text=f"{intro} {weather} {quake} Dinlemede olan tüm amatör telsizcilere iyi geceler. Saat yirmi üç otuzdan sabah sekize kadar rutin anons yapılmayacaktır. Bu süre içinde dört ve üzeri büyüklükte yeni deprem kaydedilirse bilgilendirme anonsu yapılacaktır. Yetmiş üç."
elif night:
    if new_events:
        mode="earthquake"
        text=f"{intro} AFAD deprem bilgilendirmesi. "
        for e in new_events:
            text+=f"{e.get('location','Konum belirtilmedi')}, büyüklük {e['magnitude']}. "
        text+="Dinlemede olan tüm amatör telsizcilere iyi geceler. Yetmiş üç."
    else:
        mode="quiet"
        text=""
if text:
    for attempt in range(3):
        try:
            asyncio.run(asyncio.wait_for(edge_tts.Communicate(text,"tr-TR-AhmetNeural",rate="+10%").save("voice.mp3"),timeout=45))
            break
        except Exception:
            if attempt==2: raise
            time.sleep(3*(attempt+1))
    subprocess.run(["ffmpeg","-y","-i","voice.mp3","-ar","8000","-ac","1","-c:a","pcm_u8",str(site/"beacon.wav")],check=True,timeout=30)
else:
    subprocess.run(["ffmpeg","-y","-f","lavfi","-i","anullsrc=r=8000:cl=mono","-t","0.128","-c:a","pcm_u8",str(site/"beacon.wav")],check=True,timeout=30)
(site/"announcement.txt").write_text(text or "Gece sessiz modu",encoding="utf-8")
with wave.open(str(site/"beacon.wav"),"rb") as w:
    assert (w.getnchannels(),w.getsampwidth(),w.getframerate())==(1,1,8000)
    assert w.getnframes()>=1024
(site/"status.json").write_text(json.dumps({"generated_at":now.isoformat(),"voice":"tr-TR-AhmetNeural","mode":mode,"sha256":hashlib.sha256((site/"beacon.wav").read_bytes()).hexdigest()}))
