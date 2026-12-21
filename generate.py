import os, datetime as d, json, pathlib, subprocess, time, hashlib, wave
import requests

if os.environ.get("GITHUB_ACTIONS") != "true":
    raise SystemExit("Run this generator on GitHub Actions only.")
from zoneinfo import ZoneInfo
# Special day announcements: True = enabled, False = disabled
SPECIAL_DAYS_ENABLED = True
FIXED_SPECIAL_DAYS = {
    "02-06": "6 Şubat depremlerinde hayatını kaybeden vatandaşlarımızı rahmetle anıyoruz.",
    "03-18": "Çanakkale Zaferi'nin yıl dönümünde aziz şehitlerimizi rahmet ve minnetle anıyoruz.",
    "04-18": "Dünya Amatör Radyo Günü kutlu olsun. Tüm amatör telsizcilere başarılı çalışmalar ve bol QSO'lu günler diliyoruz.",
    "04-23": "Tüm çocuklarımızın ve milletimizin 23 Nisan Ulusal Egemenlik ve Çocuk Bayramı kutlu olsun.",
    "05-19": "19 Mayıs Atatürk'ü Anma, Gençlik ve Spor Bayramımız kutlu olsun.",
    "06-21": "Kırıkkale'mizin il oluşunun yıl dönümü kutlu olsun.",
    "07-15": "Demokrasi ve Millî Birlik Günü'nde aziz şehitlerimizi rahmetle, gazilerimizi minnetle anıyoruz.",
    "08-17": "Marmara depreminde hayatını kaybeden vatandaşlarımızı rahmetle anıyoruz.",
    "08-30": "Büyük Zafer'in yıl dönümünde milletimizin 30 Ağustos Zafer Bayramı'nı kutluyoruz.",
    "11-10": "Cumhuriyetimizin kurucusu Gazi Mustafa Kemal Atatürk'ü saygı, rahmet ve minnetle anıyoruz.",
    "11-24": "Başöğretmen Gazi Mustafa Kemal Atatürk başta olmak üzere tüm öğretmenlerimizin Öğretmenler Günü kutlu olsun.",
    "12-31": "Geride bıraktığımız yılın ardından tüm amatör telsizcilere sağlıklı, huzurlu ve başarılı bir yeni yıl diliyoruz."
}
# Religious dates: 2026 and 2027; extend annually.
RELIGIOUS_SPECIAL_DAYS = {
    "2026-01-15": "Tüm dinleyicilerimizin Miraç Kandili mübarek olsun.",
    "2027-01-04": "Tüm dinleyicilerimizin Miraç Kandili mübarek olsun.",
    "2027-12-24": "Tüm dinleyicilerimizin Miraç Kandili mübarek olsun.",
    "2026-02-02": "Tüm dinleyicilerimizin Berat Kandili mübarek olsun.",
    "2027-01-22": "Tüm dinleyicilerimizin Berat Kandili mübarek olsun.",
    "2026-08-24": "Tüm dinleyicilerimizin Mevlid Kandili mübarek olsun.",
    "2027-08-13": "Tüm dinleyicilerimizin Mevlid Kandili mübarek olsun.",
    "2026-12-10": "Tüm dinleyicilerimizin Regaip Kandili mübarek olsun.",
    "2027-12-02": "Tüm dinleyicilerimizin Regaip Kandili mübarek olsun.",
    "2026-03-16": "Kadir Gecemiz mübarek olsun.",
    "2027-03-05": "Kadir Gecemiz mübarek olsun.",
    "2026-02-19": "Mübarek Ramazan ayının tüm milletimize sağlık, huzur ve bereket getirmesini diliyoruz.",
    "2027-02-08": "Mübarek Ramazan ayının tüm milletimize sağlık, huzur ve bereket getirmesini diliyoruz.",
    "2026-03-19": "Tüm amatör telsizcilerin ve ailelerinin Ramazan Bayramı arifesini tebrik ediyoruz.",
    "2027-03-08": "Tüm amatör telsizcilerin ve ailelerinin Ramazan Bayramı arifesini tebrik ediyoruz.",
    "2026-03-20": "Tüm amatör telsizcilerin ve ailelerinin Ramazan Bayramı mübarek olsun.",
    "2026-03-21": "Tüm amatör telsizcilerin ve ailelerinin Ramazan Bayramı mübarek olsun.",
    "2026-03-22": "Tüm amatör telsizcilerin ve ailelerinin Ramazan Bayramı mübarek olsun.",
    "2027-03-09": "Tüm amatör telsizcilerin ve ailelerinin Ramazan Bayramı mübarek olsun.",
    "2027-03-10": "Tüm amatör telsizcilerin ve ailelerinin Ramazan Bayramı mübarek olsun.",
    "2027-03-11": "Tüm amatör telsizcilerin ve ailelerinin Ramazan Bayramı mübarek olsun.",
    "2026-05-26": "Tüm amatör telsizcilerin ve ailelerinin Kurban Bayramı arifesini tebrik ediyoruz.",
    "2027-05-15": "Tüm amatör telsizcilerin ve ailelerinin Kurban Bayramı arifesini tebrik ediyoruz.",
    "2026-05-27": "Tüm amatör telsizcilerin ve ailelerinin Kurban Bayramı mübarek olsun.",
    "2026-05-28": "Tüm amatör telsizcilerin ve ailelerinin Kurban Bayramı mübarek olsun.",
    "2026-05-29": "Tüm amatör telsizcilerin ve ailelerinin Kurban Bayramı mübarek olsun.",
    "2026-05-30": "Tüm amatör telsizcilerin ve ailelerinin Kurban Bayramı mübarek olsun.",
    "2027-05-16": "Tüm amatör telsizcilerin ve ailelerinin Kurban Bayramı mübarek olsun.",
    "2027-05-17": "Tüm amatör telsizcilerin ve ailelerinin Kurban Bayramı mübarek olsun.",
    "2027-05-18": "Tüm amatör telsizcilerin ve ailelerinin Kurban Bayramı mübarek olsun.",
    "2027-05-19": "Tüm amatör telsizcilerin ve ailelerinin Kurban Bayramı mübarek olsun."
}

def special_day_message(now):
    if not SPECIAL_DAYS_ENABLED:
        return ""
    key=now.strftime("%m-%d")
    messages=[FIXED_SPECIAL_DAYS.get(key,"")]
    if key=="01-01":
        messages.append(f"Tüm amatör telsizcilerin ve ailelerinin yeni yılını kutluyor, {now.year} yılının sağlık, huzur, mutluluk ve bol QSO getirmesini diliyoruz.")
    if key=="10-29":
        messages.append(f"Cumhuriyetimizin kuruluşunun {now.year-1923}. yıl dönümünde tüm milletimizin Cumhuriyet Bayramı'nı kutluyoruz.")
    messages.append(RELIGIOUS_SPECIAL_DAYS.get(now.date().isoformat(),""))
    return " ".join(m for m in messages if m)

tz=ZoneInfo("Europe/Istanbul")
now=d.datetime.now(tz)
site=pathlib.Path("site"); site.mkdir(exist_ok=True)
minute=now.hour*60+now.minute
night=minute>=1410 or minute<480
closing=1335<=minute<1410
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
    condition={0: "açık", 1: "az bulutlu", 2: "parçalı bulutlu", 3: "kapalı", 45: "sisli", 48: "kırağı oluşturan sisli", 51: "hafif çiseli", 53: "orta şiddette çiseli", 55: "yoğun çiseli", 56: "hafif donan çiseli", 57: "yoğun donan çiseli", 61: "hafif yağmurlu", 63: "orta şiddette yağmurlu", 65: "şiddetli yağmurlu", 66: "hafif donan yağmurlu", 67: "şiddetli donan yağmurlu", 71: "hafif kar yağışlı", 73: "orta şiddette kar yağışlı", 75: "yoğun kar yağışlı", 77: "kar tanecikli", 80: "hafif sağanak yağışlı", 81: "orta şiddette sağanak yağışlı", 82: "şiddetli sağanak yağışlı", 85: "hafif kar sağanaklı", 86: "yoğun kar sağanaklı", 95: "gök gürültülü sağanak yağışlı", 96: "gök gürültülü ve hafif dolu yağışlı", 97: "şiddetli gök gürültülü sağanak yağışlı", 99: "gök gürültülü ve yoğun dolu yağışlı"}.get(c,"hava durumu sınıflandırılamadı")
    temp=round(w['temperature_2m'])
    spoken_temp=f"eksi {abs(temp)}" if temp<0 else str(temp)
    weather=f"Kırıkkale'de hava {condition}, sıcaklık {spoken_temp} derece."
except Exception as exc:
    print(f"Open-Meteo failed: {exc!r}", flush=True)
    try:
        fallback=get("https://wttr.in/39.8468,33.5153",{"format":"j1"})["current_condition"][0]
        temp=round(float(fallback["temp_C"]))
        code=int(fallback["weatherCode"])
        condition={113: "açık", 116: "parçalı bulutlu", 119: "bulutlu", 122: "kapalı", 143: "sisli", 176: "yer yer yağmurlu", 179: "yer yer kar yağışlı", 182: "yer yer karla karışık yağmurlu", 185: "yer yer donan çiseli", 200: "gök gürültülü", 227: "rüzgarlı kar yağışlı", 230: "tipili", 248: "sisli", 260: "donan sisli", 263: "yer yer hafif çiseli", 266: "hafif çiseli", 281: "donan çiseli", 284: "yoğun donan çiseli", 293: "yer yer hafif yağmurlu", 296: "hafif yağmurlu", 299: "yer yer orta şiddette yağmurlu", 302: "orta şiddette yağmurlu", 305: "yer yer şiddetli yağmurlu", 308: "şiddetli yağmurlu", 311: "hafif donan yağmurlu", 314: "orta veya şiddetli donan yağmurlu", 317: "hafif karla karışık yağmurlu", 320: "orta veya şiddetli karla karışık yağmurlu", 323: "yer yer hafif kar yağışlı", 326: "hafif kar yağışlı", 329: "yer yer orta şiddette kar yağışlı", 332: "orta şiddette kar yağışlı", 335: "yer yer yoğun kar yağışlı", 338: "yoğun kar yağışlı", 350: "buz tanecikli", 353: "hafif sağanak yağışlı", 356: "orta veya şiddetli sağanak yağışlı", 359: "çok şiddetli sağanak yağışlı", 362: "hafif karla karışık sağanak yağışlı", 365: "orta veya şiddetli karla karışık sağanak yağışlı", 368: "hafif kar sağanaklı", 371: "orta veya yoğun kar sağanaklı", 386: "hafif gök gürültülü sağanak yağışlı", 389: "orta veya şiddetli gök gürültülü sağanak yağışlı", 392: "hafif gök gürültülü kar yağışlı", 395: "orta veya yoğun gök gürültülü kar yağışlı"}.get(code,"hava durumu sınıflandırılamadı")
        spoken_temp=f"eksi {abs(temp)}" if temp<0 else str(temp)
        weather=f"Kırıkkale'de hava {condition}, sıcaklık {spoken_temp} derece."
    except Exception as backup_exc:
        print(f"Backup weather failed: {backup_exc!r}", flush=True)
        weather="Güncel hava durumu bilgisi alınamadı."
def earthquake_details(e):
    location=e.get("location","Konum belirtilmedi")
    province=str(e.get("province") or "").strip()
    district=str(e.get("district") or "").strip()
    if str(location).strip().casefold() in ("akdeniz","ege denizi","karadeniz") and province and district:
        sea_name={"akdeniz":"Akdeniz'de,","ege denizi":"Ege Denizi'nde,","karadeniz":"Karadeniz'de,"}[str(location).strip().casefold()]
        location=f"{sea_name} {province} {district} açıklarında"
    elif province and district and str(location).strip().casefold() == f"{district} ({province})".casefold():
        location=f"{province} {district}"
    try:
        stamp=d.datetime.fromisoformat(str(e["date"]).replace("Z","+00:00"))
        if stamp.tzinfo is None:
            stamp=stamp.replace(tzinfo=d.timezone.utc)
        stamp=stamp.astimezone(tz)
        if stamp.date() == now.date():
            day_label="bugün"
        elif stamp.date() == now.date()-d.timedelta(days=1):
            day_label="dün"
        else:
            day_label=stamp.strftime("%d.%m.%Y tarihinde")
        clock=f", {day_label} saat {stamp:%H:%M}"
    except (KeyError,ValueError,TypeError):
        clock=", saat bilgisi alınamadı"
    digits=("sıfır","bir","iki","üç","dört","beş","altı","yedi","sekiz","dokuz")
    magnitude=" ".join(digits[int(c)] if c in "0123456789" else "virgül" if c in ".," else c for c in str(e["magnitude"]))
    return f"{location}{clock}, büyüklük {magnitude}."

try:
    end_utc=now.astimezone(d.timezone.utc)
    start=end_utc-d.timedelta(hours=24)
    events=get("https://servisnet.afad.gov.tr/apigateway/deprem/apiv2/event/filter",{"start":start.strftime("%Y-%m-%dT%H:%M:%S"),"end":end_utc.strftime("%Y-%m-%dT%H:%M:%S"),"minmag":4,"format":"json"})
    if not isinstance(events,list): raise ValueError("Unexpected AFAD response")
    selected=[]; unknown=False
    for e in events:
        if float(e["magnitude"])<4: continue
        country=str(e.get("country") or "").strip().casefold()
        location=str(e.get("location") or "").casefold()
        sea=any(name in location for name in ("akdeniz","ege denizi","karadeniz"))
        if not sea and country not in ("türkiye","turkey","turkiye"):
            if not country: unknown=True
            continue
        selected.append(e)
        try:
            stamp=d.datetime.fromisoformat(str(e["date"]).replace("Z","+00:00"))
            if stamp.tzinfo is None: stamp=stamp.replace(tzinfo=d.timezone.utc)
            if now-d.timedelta(minutes=120)<stamp<=now: new_events.append(e)
        except (KeyError,ValueError,TypeError): pass
    quake=f"AFAD verilerine göre son yirmi dört saat içerisinde Türkiye genelinde dört ve üzeri büyüklükte {len(selected)} deprem oldu."
    for e in selected[:5]:
        quake+=" "+earthquake_details(e)
    if not selected and not unknown:
        quake="AFAD verilerine göre son yirmi dört saat içerisinde Türkiye genelinde dört ve üzeri büyüklükte deprem olmadı."
    elif not selected and unknown:
        quake="AFAD kayıtlarında takip edilen bölgeler için deprem bilgisi kesin olarak doğrulanamadı."
    elif unknown: quake+=" Bazı kayıtların ülke bilgisi doğrulanamadı."
except Exception:
    quake="AFAD güncel deprem bilgisi alınamadı."
intro="Burası Yanki Mayk İki Kilo Tango Delta, Kırıkkale KITRAD rölesi."
months=("Ocak","Şubat","Mart","Nisan","Mayıs","Haziran","Temmuz","Ağustos","Eylül","Ekim","Kasım","Aralık")
days=("Pazartesi","Salı","Çarşamba","Perşembe","Cuma","Cumartesi","Pazar")
date_text=f"Bugün {now.day} {months[now.month-1]} {now.year}, günlerden {days[now.weekday()]}."
greeting="günaydınlar" if now.hour<12 else "iyi günler" if now.hour<18 else "iyi akşamlar" if now.hour<23 else "iyi geceler"
mode="routine"
morning_date=f" {date_text}" if 480<=minute<555 else ""
text=f"{intro}{morning_date} Dinlemede olan tüm amatör telsizcilere {greeting}. {weather} {quake} Yetmişüç"
if closing:
    mode="closing"
    text=f"{intro} {weather} {quake} Dinlemede olan tüm amatör telsizcilere iyi geceler. Saat yirmi üç otuzdan sabah sekize kadar rutin anons yapılmayacaktır. Bu süre içinde dört ve üzeri büyüklükte yeni deprem kaydedilirse bilgilendirme anonsu yapılacaktır. Yetmişüç"
elif night:
    if new_events:
        mode="earthquake"
        text=f"{intro} AFAD deprem bilgilendirmesi. "
        for e in new_events:
            text+=earthquake_details(e)+" "
        text+="Dinlemede olan tüm amatör telsizcilere iyi geceler. Yetmişüç"
    else:
        mode="quiet"
        text=""
if text and not night:
    special=special_day_message(now)
    if special:
        text=text.replace(" Yetmişüç", " "+special+" Yetmişüç", 1)
if text:
    from pocket_tts_turkish import TurkishTTS, save_wav

    model = TurkishTTS.from_pretrained()
    audio = model.generate(text, voice="female_1", emotion="happy")
    save_wav("voice.wav", audio, model.sample_rate)
    subprocess.run(["ffmpeg","-y","-i","voice.wav","-ar","8000","-ac","1","-c:a","pcm_u8",str(site/"beacon.wav")],check=True,timeout=30)
else:
    subprocess.run(["ffmpeg","-y","-f","lavfi","-i","anullsrc=r=8000:cl=mono","-t","0.128","-c:a","pcm_u8",str(site/"beacon.wav")],check=True,timeout=30)
(site/"announcement.txt").write_text(text or "Gece sessiz modu",encoding="utf-8")
with wave.open(str(site/"beacon.wav"),"rb") as w:
    assert (w.getnchannels(),w.getsampwidth(),w.getframerate())==(1,1,8000)
    assert w.getnframes()>=1024
(site/"status.json").write_text(json.dumps({"generated_at":now.isoformat(),"voice":"female_1" if text else None,"model":"wite-tech/pocket-tts-turkish","emotion":"happy" if text else None,"mode":mode,"sha256":hashlib.sha256((site/"beacon.wav").read_bytes()).hexdigest()}))
