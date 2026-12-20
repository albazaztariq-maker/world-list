# World list builder (2026-12-17): every country by name, programme type inside it.
# Source: live iptv-org index.country.m3u + index.category.m3u. Stream-tested daily.
import re, urllib.request
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor
from collections import Counter, defaultdict

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
OUT = "world-all.m3u"
SRC_COUNTRY = "https://iptv-org.github.io/iptv/index.country.m3u"
SRC_CATEGORY = "https://iptv-org.github.io/iptv/index.category.m3u"


# Standing rule (Hussein, 2026-12-20): icons that do not show in TiviMate
# are SVG logos - replace ONLY those with PNG; logos already displaying
# (incl. Wikimedia .svg.png thumbnails, which ARE png) stay untouched.
def png_logo(u):
    if not u or ".svg" not in u.lower():
        return u
    if u.lower().split("?")[0].endswith(".png") or "format=png" in u.lower():
        return u
    m = re.match(r"(https?://(?:upload|thumb)\.wikimedia\.org/wikipedia/[^/]+)/([0-9a-f]/[0-9a-f]{2})/([^/?#]+\.svg)$", u, re.I)
    if m:
        return f"{m.group(1)}/thumb/{m.group(2)}/{m.group(3)}/500px-{m.group(3)}.png"
    if "static.wikia.nocookie.net" in u and ".svg/revision/" in u:
        base, _, q = u.partition("?")
        if "/scale-to-width-down/" not in base:
            base = base.rstrip("/") + "/scale-to-width-down/512"
        return base + "?" + (q + "&" if q else "") + "format=png"
    if u.lower().endswith(".svg"):
        # other hosts: try same-path PNG (verified for some); caller
        # keeps it only as logo candidate - SVG itself never displays.
        return u[:-4] + ".png"
    return u

COUNTRY_AR = {
 "united states":"أمريكا","united kingdom":"بريطانيا","france":"فرنسا","germany":"ألمانيا","italy":"إيطاليا",
 "spain":"إسبانيا","portugal":"البرتغال","greece":"اليونان","turkey":"تركيا","turkiye":"تركيا","russia":"روسيا",
 "ukraine":"أوكرانيا","poland":"بولندا","czechia":"التشيك","czech republic":"التشيك","bonaire":"بونير","british virgin islands":"جزر العذراء البريطانية","slovakia":"سلوفاكيا","hungary":"المجر",
 "romania":"رومانيا","bulgaria":"بلغاريا","serbia":"صربيا","croatia":"كرواتيا","bosnia and herzegovina":"البوسنة",
 "slovenia":"سلوفينيا","montenegro":"الجبل الأسود","north macedonia":"مقدونيا الشمالية","albania":"ألبانيا",
 "kosovo":"كوسوفو","moldova":"مولدوفا","belarus":"بيلاروسيا","lithuania":"ليتوانيا","latvia":"لاتفيا",
 "estonia":"إستونيا","finland":"فنلندا","sweden":"السويد","norway":"النرويج","denmark":"الدنمارك",
 "iceland":"آيسلندا","ireland":"أيرلندا","netherlands":"هولندا","belgium":"بلجيكا","luxembourg":"لوكسمبورغ",
 "switzerland":"سويسرا","austria":"النمسا","malta":"مالطا","cyprus":"قبرص","georgia":"جورجيا",
 "armenia":"أرمينيا","azerbaijan":"أذربيجان","kazakhstan":"كازاخستان","uzbekistan":"أوزبكستان",
 "turkmenistan":"تركمانستان","kyrgyzstan":"قيرغيزستان","tajikistan":"طاجيكستان","mongolia":"منغوليا",
 "china":"الصين","japan":"اليابان","south korea":"كوريا الجنوبية","north korea":"كوريا الشمالية",
 "india":"الهند","pakistan":"باكستان","bangladesh":"بنغلاديش","sri lanka":"سريلانكا","nepal":"نيبال",
 "thailand":"تايلاند","vietnam":"فيتنام","malaysia":"ماليزيا","indonesia":"إندونيسيا","philippines":"الفلبين",
 "singapore":"سنغافورة","myanmar":"ميانمار","cambodia":"كمبوديا","laos":"لاوس","taiwan":"تايوان",
 "hong kong":"هونغ كونغ","australia":"أستراليا","new zealand":"نيوزيلندا","canada":"كندا","mexico":"المكسيك",
 "brazil":"البرازيل","argentina":"الأرجنتين","chile":"تشيلي","colombia":"كولومبيا","peru":"بيرو",
 "venezuela":"فنزويلا","ecuador":"الإكوادور","bolivia":"بوليفيا","paraguay":"باراغواي","uruguay":"أوروغواي",
 "cuba":"كوبا","dominican republic":"الدومينيكان","puerto rico":"بورتوريكو","jamaica":"جامايكا",
 "trinidad and tobago":"ترينيداد","panama":"بنما","costa rica":"كوستاريكا","guatemala":"غواتيمالا",
 "honduras":"هندوراس","el salvador":"السلفادور","nicaragua":"نيكاراغوا","egypt":"مصر","saudi arabia":"السعودية",
 "united arab emirates":"الإمارات","qatar":"قطر","kuwait":"الكويت","iraq":"العراق","jordan":"الأردن",
 "lebanon":"لبنان","syria":"سوريا","palestine":"فلسطين","israel":"فلسطين","yemen":"اليمن","oman":"عُمان",
 "bahrain":"البحرين","iran":"إيران","afghanistan":"أفغانستان","algeria":"الجزائر","morocco":"المغرب",
 "tunisia":"تونس","libya":"ليبيا","sudan":"السودان","south sudan":"جنوب السودان","mauritania":"موريتانيا",
 "nigeria":"نيجيريا","ghana":"غانا","kenya":"كينيا","ethiopia":"إثيوبيا","south africa":"جنوب أفريقيا",
 "angola":"أنغولا","mozambique":"موزمبيق","tanzania":"تنزانيا","uganda":"أوغندا","cameroon":"الكاميرون",
 "senegal":"السنغال","ivory coast":"ساحل العاج","mali":"مالي","burkina faso":"بوركينا فاسو","niger":"النيجر",
 "chad":"تشاد","somalia":"الصومال","eritrea":"إريتريا","djibouti":"جيبوتي","zambia":"زامبيا","zimbabwe":"زيمبابوي",
 "botswana":"بوتسوانا","namibia":"ناميبيا","madagascar":"مدغشقر","mauritius":"موريشيوس","seychelles":"سيشل",
 "international":"دولي","western sahara":"الصحراء الغربية","fiji":"فيجي","papua new guinea":"بابوا غينيا",
 "guyana":"غيانا","suriname":"سورينام","belize":"بليز","bahamas":"الباهاما","barbados":"بربادوس",
 "haiti":"هايتي","greenland":"غرينلاند","faroe islands":"جزر فارو","gibraltar":"جبل طارق","andorra":"أندورا",
 "monaco":"موناكو","liechtenstein":"ليختنشتاين","san marino":"سان مارينو","vatican city":"الفاتيكان",
 "bhutan":"بوتان","maldives":"المالديف","brunei":"بروناي","timor-leste":"تيمور الشرقية","solomon islands":"جزر سليمان",
 "vanuatu":"فانواتو","samoa":"ساموا","tonga":"تونغا","kiribati":"كيريباتي","micronesia":"ميكرونيزيا",
 "palau":"بالاو","marshall islands":"جزر مارشال","nauru":"ناورو","tuvalu":"توفالو","cook islands":"جزر كوك",
 "guam":"غوام","french guiana":"غيانا الفرنسية","martinique":"مارتينيك","guadeloupe":"غوادلوب",
 "reunion":"ريونيون","mayotte":"مايوت","new caledonia":"كاليدونيا الجديدة","french polynesia":"بولينيزيا الفرنسية",
 "aruba":"أروبا","curacao":"كوراساو","saint lucia":"سانت لوسيا","grenada":"غرينادا","dominica":"دومينيكا",
 "antigua and barbuda":"أنتيغوا","saint kitts and nevis":"سانت كيتس","saint vincent and the grenadines":"سانت فينسنت",
 "cape verde":"الرأس الأخضر","sao tome and principe":"ساو تومي","equatorial guinea":"غينيا الاستوائية",
 "gabon":"الغابون","congo":"الكونغو","democratic republic of the congo":"الكونغو الديمقراطية",
 "central african republic":"أفريقيا الوسطى","guinea":"غينيا","guinea-bissau":"غينيا بيساو","liberia":"ليبيريا",
 "sierra leone":"سيراليون","togo":"توغو","benin":"بنين","rwanda":"رواندا","burundi":"بوروندي","malawi":"ملاوي",
 "lesotho":"ليسوتو","eswatini":"إسواتيني","comoros":"جزر القمر","gambia":"غامبيا",
 "republic of the congo":"جمهورية الكونغو","sint maarten":"سانت مارتن",
}
CAT_AR = {"sports":"رياضة","movies":"أفلام","series":"مسلسلات ودراما","documentary":"وثائقيات واكتشاف",
 "science":"وثائقيات واكتشاف","outdoor":"وثائقيات واكتشاف","kids":"أطفال","animation":"أطفال",
 "news":"أخبار","business":"أخبار","weather":"أخبار","music":"موسيقى وطرب","cooking":"طبخ ومنزل",
 "lifestyle":"طبخ ومنزل","travel":"سفر وسياحة","religious":"دينية","culture":"ثقافة وتعليم",
 "education":"ثقافة وتعليم","entertainment":"ترفيه","comedy":"ترفيه","family":"ترفيه","classic":"أفلام",
 "general":"عامة","undefined":"عامة","public":"عامة","legislative":"عامة","shop":"عامة",
 "relax":"موسيقى وطرب","auto":"رياضة"}
CAT_PRIO = ["sports","movies","documentary","kids","series","news","music","cooking","travel",
 "animation","science","outdoor","lifestyle","entertainment","comedy","family","culture","education",
 "religious","classic","business","weather","auto","relax","general","public","legislative","shop","interactive","undefined"]
CAT_RANK = ["رياضة","أفلام","مسلسلات ودراما","وثائقيات واكتشاف","أطفال","أخبار","موسيقى وطرب",
 "طبخ ومنزل","سفر وسياحة","دينية","ثقافة وتعليم","ترفيه","عامة"]

def fetch_text(url, timeout=90):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    return urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "ignore")

def parse(text):
    lines = text.splitlines(); out = []; i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("#EXTINF"):
            name = ln.rsplit(",", 1)[-1].strip()
            ua = ref = None
            m = re.search(r'http-user-agent="([^"]+)"', ln)
            if m: ua = m.group(1)
            m = re.search(r'http-referrer="([^"]+)"', ln)
            if m: ref = m.group(1)
            m = re.search(r'tvg-logo="([^"]+)"', ln)
            logo = png_logo(m.group(1)) if m else ""
            m = re.search(r'tvg-id="([^"]+)"', ln)
            tvgid = m.group(1) if m else ""
            gm = re.search(r'group-title="([^"]*)"', ln)
            group = gm.group(1) if gm else ""
            i += 1; url = None
            while i < len(lines):
                l2 = lines[i]
                if l2.startswith("#EXTVLCOPT"):
                    m = re.search(r'http-user-agent=(.+)$', l2)
                    if m: ua = m.group(1).strip()
                    m = re.search(r'http-referrer=(.+)$', l2)
                    if m: ref = m.group(1).strip()
                    i += 1
                elif l2.strip() == "" or l2.startswith("#"): i += 1
                else: url = l2.strip(); i += 1; break
            if url:
                out.append({"name": name, "url": url, "ua": ua, "ref": ref,
                            "logo": logo, "tvgid": tvgid, "group": group})
        else: i += 1
    return out

def clean(n):
    n = re.sub(r'\s*\[[^\]]*\]\s*', ' ', n)
    n = re.sub(r'\s*\((\d{3,4}p|4K|UHD|HD|SD)\)\s*$', '', n, flags=re.I)
    n = re.sub(r'\s*[ⓈⒼ]\s*$', '', n)
    return re.sub(r'\s+', ' ', n).strip()

def name_tag_p(n):
    m = re.search(r'\((\d{3,4})p\)', n)
    if m: return int(m.group(1))
    if re.search(r'\(4K\)', n, re.I): return 2160
    return 0


# Naming format (Hussein, 2026-12-19): "Name |1080P|HD" for 720p+,
# "Name |576P|" below; resolution measured or source-declared, never invented.
def fmt_name(name, p=0):
    m = re.search(r'\|(\d{3,4})P\|', name) or re.search(r'\((\d{3,4})[pi]\)', name)
    if not p and m: p = int(m.group(1))
    base = re.sub(r'\s*\|\d{3,4}P\|(HD)?\s*$', '', name)
    base = re.sub(r'\s*\((\d{3,4}p|4K|UHD|HD|SD)\)\s*$', '', base, flags=re.I)
    base = re.sub(r'\s+HD\s*$', '', base)
    base = re.sub(r'\s+', ' ', base).strip()
    if p >= 720: return f"{base} |{p}P|HD"
    if p: return f"{base} |{p}P|"
    return base

def is_radio(n):
    nl = n.lower()
    return ("radio" in nl) or bool(re.search(r'\bfm\b', nl))

def fetch(url, ua=None, ref=None, timeout=6, rng=None):
    h = {"User-Agent": ua or UA}
    if ref: h["Referer"] = ref
    if rng: h["Range"] = rng
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read(131072)


def seg_probe(seg_url, ua, ref):
    # measure actual height from a segment when master has no RESOLUTION
    import subprocess, tempfile, os
    try:
        h = {"User-Agent": ua or UA}
        if ref: h["Referer"] = ref
        h["Range"] = "bytes=0-400000"
        data = urllib.request.urlopen(urllib.request.Request(seg_url, headers=h), timeout=12).read()
        fd, path = tempfile.mkstemp(suffix=".ts"); os.write(fd, data); os.close(fd)
        try:
            r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                               capture_output=True, text=True, timeout=20)
        finally:
            os.unlink(path)
        m = re.search(r'(\d{3,5}),(\d{3,5})', r.stdout)
        if m:
            w, hh = int(m.group(1)), int(m.group(2))
            return hh if w >= hh else w
    except Exception:
        pass
    return 0

def test(ch):
    url, ua, ref = ch["url"], ch.get("ua"), ch.get("ref")
    try:
        s, body = fetch(url, ua, ref)
        t = body.decode("utf-8", "ignore")
        if "#EXTM3U" not in t: return (ch, 0, False)
        ress = re.findall(r'RESOLUTION=(\d+)x(\d+)', t)
        p = 0
        if ress:
            w, h = max(((int(a), int(b)) for a, b in ress), key=lambda x: x[0] * x[1])
            p = h if w >= h else w
        items = [l.strip() for l in t.splitlines() if l.strip() and not l.startswith("#")]
        if not items: return (ch, p, False)
        if "#EXT-X-STREAM-INF" in t:
            vurl = urljoin(url, items[0]); s2, b2 = fetch(vurl, ua, ref)
            t2 = b2.decode("utf-8", "ignore")
            if "#EXTM3U" not in t2: return (ch, p, False)
            segs = [l.strip() for l in t2.splitlines() if l.strip() and not l.startswith("#")]
            if not segs: return (ch, p, False)
            seg = urljoin(vurl, segs[0])
        else:
            seg = urljoin(url, items[0])
        s, _ = fetch(seg, ua, ref, rng="bytes=0-2047")
        if s in (200, 206) and not p:
            p = seg_probe(seg, ua, ref)
        return (ch, p, s in (200, 206))
    except Exception:
        return (ch, 0, False)

# category lookup by stream url (best-priority category wins)
cat_by_url = {}
for e in parse(fetch_text(SRC_CATEGORY)):
    g = e["group"].strip().lower()
    if g in ("xxx", ""): continue
    if g not in CAT_PRIO: g = "undefined"
    cur = cat_by_url.get(e["url"])
    if cur is None or CAT_PRIO.index(g) < CAT_PRIO.index(cur):
        cat_by_url[e["url"]] = g
print("category entries:", len(cat_by_url))

entries = parse(fetch_text(SRC_COUNTRY))
print("index entries:", len(entries))

# dedupe per country by clean name, keep best-scoring variant
best = {}
for e in entries:
    if e["url"].endswith(".mpd") or is_radio(e["name"]):
        continue
    country_raw = e["group"].strip()
    if not country_raw:
        continue
    cat_raw = cat_by_url.get(e["url"], "undefined")
    e["country"] = country_raw  # English country names (Hussein 2026-12-17)
    e["cat"] = CAT_AR.get(cat_raw, "عامة")
    e["geo"] = "[geo-blocked]" in e["name"].lower()
    e["tagp"] = name_tag_p(e["name"])
    e["disp"] = clean(e["name"])
    score = (4 if e["tagp"] >= 2160 else 3 if e["tagp"] >= 1080 else 2 if e["tagp"] >= 720
             else 1 if e["tagp"] >= 540 else 0)
    score += 1 if e["logo"] else 0
    score += 1 if cat_raw not in ("undefined", "general") else 0
    score -= 1 if "[not 24/7]" in e["name"].lower() else 0
    e["score"] = score
    k = (e["country"], e["disp"].lower())
    if k not in best or score > best[k]["score"] or (best[k]["geo"] and not e["geo"]):
        best[k] = e
pool = list(best.values())
print("deduped pool:", len(pool))

# practical caps: best channels per country/category (TV-browsable, not thousands of junk)
by_cc = defaultdict(list)
for e in pool:
    by_cc[(e["country"], e["cat"], e["geo"])].append(e)
selected = []
for (country, cat, geo), lst in by_cc.items():
    lst.sort(key=lambda e: (-e["score"], e["disp"].lower()))
    selected.extend(lst[:4 if geo else 8])
by_country = defaultdict(list)
for e in selected:
    by_country[(e["country"], e["geo"])].append(e)
selected = []
for (country, geo), lst in by_country.items():
    lst.sort(key=lambda e: (-e["score"], e["disp"].lower()))
    selected.extend(lst[:20 if geo else 50])
print("selected for testing:", len(selected),
      "geo:", sum(1 for e in selected if e["geo"]))

with ThreadPoolExecutor(max_workers=60) as ex:
    results = list(ex.map(test, selected))

kept = []
for ch, p, ok in results:
    if ch["geo"]:
        kept.append((ch, p))  # labelled geo-blocked in its country/category; TV/VPN is judge
        continue
    if not ok:
        continue
    eff = p or ch["tagp"]
    if eff >= 700 or (ch["cat"] in ("وثائقيات واكتشاف", "أطفال", "أخبار") and eff >= 540) \
            or (eff == 0 and ch["logo"]):
        kept.append((ch, p))
print("kept:", len(kept), "geo kept:", sum(1 for c, _ in kept if c["geo"]))

# final cap per country/category by measured quality
by_cc = defaultdict(list)
for ch, p in kept:
    by_cc[(ch["country"], ch["cat"], ch["geo"])].append((ch, p))
final = []
for (country, cat, geo), lst in by_cc.items():
    lst.sort(key=lambda r: (-(r[1] or r[0]["tagp"]), r[0]["disp"].lower()))
    final.extend(lst[:4 if geo else 8])

def sort_key(r):
    ch, p = r
    return (1 if ch["country"].lower() == "international" else 0, ch["country"],
            CAT_RANK.index(ch["cat"]) if ch["cat"] in CAT_RANK else 50,
            1 if ch["geo"] else 0, -(p or ch["tagp"]), ch["disp"].lower())
final.sort(key=sort_key)

out = ["#EXTM3U"]
for ch, p in final:
    grp = f"{ch['country']} | {ch['cat']}" + (" — محجوبة جغرافياً" if ch["geo"] else "")
    eff = p or ch["tagp"]
    attrs = ""
    if ch["tvgid"]: attrs += f' tvg-id="{ch["tvgid"]}"'
    if ch["logo"]: attrs += f' tvg-logo="{png_logo(ch["logo"])}"'
    if ch["ua"]: attrs += f' http-user-agent="{ch["ua"]}"'
    if ch["ref"]: attrs += f' http-referrer="{ch["ref"]}"'
    out.append(f'#EXTINF:-1{attrs} group-title="{grp}",{fmt_name(ch["disp"], eff)}')
    if ch["ua"]: out.append(f'#EXTVLCOPT:http-user-agent={ch["ua"]}')
    if ch["ref"]: out.append(f'#EXTVLCOPT:http-referrer={ch["ref"]}')
    out.append(ch["url"])
open(OUT, "w", encoding="utf-8").write("\n".join(out) + "\n")
countries = Counter(ch["country"] for ch, _ in final)
print("wrote", OUT, "total:", len(final), "countries:", len(countries))
print("top countries:", countries.most_common(15))
