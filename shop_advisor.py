#!/usr/bin/env python3
"""LoL Shop Advisor / Conseiller de boutique LoL.

Reads your League of Legends game live (Riot's official local API, https://127.0.0.1:2999)
and shows over the game what to buy and why, for your champion and role.
Lit ta partie en direct et affiche par-dessus le jeu quoi acheter, et pourquoi.

Run / Lancer :  python shop_advisor.py            (before or during a game)
Options      :  --lang=fr|en|...  --role=top|jungle|mid|adc|support  --demo[=Champion]  --debug  --browser
Settings     :  config.json  (language, role, transparency…)
Translations :  lang/<code>.json  (copy en.json to add a language)
Only Python 3 is needed.
"""
import json, os, re, ssl, sys, threading, time, unicodedata, urllib.request, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 8766
LIVE_URL = "https://127.0.0.1:2999/liveclientdata/allgamedata"
DDRAGON = "https://ddragon.leagueoflegends.com"
ARGS = {a.split("=")[0]: (a.split("=", 1)[1] if "=" in a else True) for a in sys.argv[1:]}
DEMO = ARGS.get("--demo")

# ---------- Settings (config.json) ----------
CONFIG = {"language": "auto", "role": "auto", "transparency": 0.8, "recall_key": "B", "position_offset": [14, 70]}
try:
    with open(os.path.join(HERE, "config.json"), encoding="utf-8") as _f:
        CONFIG.update(json.load(_f))
except Exception:
    pass


# ---------- Translations (lang/*.json) ----------
def _system_lang():
    try:
        import ctypes, locale
        return locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage(), "en")[:2]
    except Exception:
        import locale
        return (locale.getlocale()[0] or "en")[:2]


def load_lang():
    code = ARGS.get("--lang") or CONFIG.get("language", "auto")
    if not code or code == "auto":
        code = _system_lang()
    code = str(code).lower()
    texts = {}
    for c in ("en", code):              # English first, then the chosen language on top
        try:
            with open(os.path.join(HERE, "lang", c + ".json"), encoding="utf-8") as f:
                texts.update(json.load(f))
        except Exception:
            pass
    if not os.path.exists(os.path.join(HERE, "lang", code + ".json")):
        code = "en"
    return code, texts


LANG, TEXTS = load_lang()


def T(key, **kw):
    s = TEXTS.get(key, key)
    try:
        return s.format(**kw)
    except Exception:
        return s


def TN(key, names, **kw):
    """Text with a list of names: uses '<key>_1' (singular) when there is only one name."""
    names = list(names)
    k1 = key + "_1"
    return T(k1 if len(names) == 1 and k1 in TEXTS else key, names=join_names(names), **kw)


def join_names(lst):
    lst = list(lst)
    if not lst:
        return ""
    return lst[0] if len(lst) == 1 else ", ".join(lst[:-1]) + " " + T("and") + " " + lst[-1]


# ---------- Champions ----------
# damage | type | traits.  type: mk marksman, mg mage, ap AP assassin, ah AP on-hit, aa AD assassin,
# br fighter, tk tank, en enchanter.  traits: T tank, H heals, C hard CC, B burst, S shields, R auto-attacks
CHAMPS_RAW = "Aatrox|AD|br|H;Ahri|AP|mg|B;Akali|AP|ap|B;Akshan|AD|mk|B;Alistar|AP|tk|TC;Ambessa|AD|br|H;Amumu|AP|tk|TC;Anivia|AP|mg|C;Annie|AP|mg|BC;Aphelios|AD|mk|R;Ashe|AD|mk|RC;Aurelion Sol|AP|mg|;Aurora|AP|mg|B;Azir|AP|ah|;Bard|AP|en|C;Bel'Veth|AD|br|R;Blitzcrank|AP|tk|C;Brand|AP|mg|;Braum|AD|tk|TC;Briar|AD|br|HB;Caitlyn|AD|mk|R;Camille|AD|br|B;Cassiopeia|AP|mg|C;Cho'Gath|AP|tk|TC;Corki|AP|mk|;Darius|AD|br|C;Diana|AP|ap|B;Dr. Mundo|AD|tk|TH;Draven|AD|mk|R;Ekko|AP|ap|B;Elise|AP|ap|B;Evelynn|AP|ap|B;Ezreal|AD|mk|;Fiddlesticks|AP|mg|CH;Fiora|AD|br|H;Fizz|AP|ap|B;Galio|AP|tk|TC;Gangplank|AD|br|B;Garen|AD|br|T;Gnar|AD|br|TC;Gragas|AP|tk|TC;Graves|AD|mk|B;Gwen|AP|br|H;Hecarim|AD|br|C;Heimerdinger|AP|mg|;Hwei|AP|mg|C;Illaoi|AD|br|H;Irelia|AD|br|HR;Ivern|AP|en|S;Janna|AP|en|SC;Jarvan IV|AD|br|C;Jax|M|br|R;Jayce|AD|aa|B;Jhin|AD|mk|B;Jinx|AD|mk|R;K'Sante|AD|tk|TC;Kai'Sa|M|mk|RB;Kalista|AD|mk|R;Karma|AP|en|S;Karthus|AP|mg|;Kassadin|AP|ap|B;Katarina|AP|ap|B;Kayle|AP|ah|R;Kayn|AD|aa|BH;Kennen|AP|mg|C;Kha'Zix|AD|aa|B;Kindred|AD|mk|R;Kled|AD|br|;Kog'Maw|AD|mk|R;LeBlanc|AP|ap|B;Lee Sin|AD|br|B;Leona|AP|tk|TC;Lillia|AP|mg|;Lissandra|AP|mg|C;Lucian|AD|mk|B;Lulu|AP|en|S;Lux|AP|mg|CS;Malphite|AP|tk|TC;Malzahar|AP|mg|C;Maokai|AP|tk|TCH;Master Yi|AD|mk|RH;Mel|AP|mg|;Milio|AP|en|SH;Miss Fortune|AD|mk|B;Mordekaiser|AP|br|S;Morgana|AP|mg|C;Naafiri|AD|aa|B;Nami|AP|en|HC;Nasus|AD|br|TH;Nautilus|AP|tk|TC;Neeko|AP|mg|C;Nidalee|AP|ap|B;Nilah|AD|mk|RH;Nocturne|AD|aa|B;Nunu & Willump|AP|tk|TC;Olaf|AD|br|H;Orianna|AP|mg|SC;Ornn|AP|tk|TC;Pantheon|AD|aa|B;Poppy|AD|tk|TC;Pyke|AD|aa|BC;Qiyana|AD|aa|BC;Quinn|AD|mk|B;Rakan|AP|en|CS;Rammus|AP|tk|TC;Rek'Sai|AD|br|;Rell|AP|tk|TC;Renata Glasc|AP|en|S;Renekton|AD|br|H;Rengar|AD|aa|B;Riven|AD|br|SB;Rumble|AP|mg|;Ryze|AP|mg|;Samira|AD|mk|BH;Sejuani|AP|tk|TC;Senna|AD|mk|H;Seraphine|AP|en|HSC;Sett|AD|br|S;Shaco|AD|aa|B;Shen|AP|tk|TS;Shyvana|AD|br|;Singed|AP|tk|T;Sion|AD|tk|TC;Sivir|AD|mk|RS;Skarner|AD|tk|TC;Smolder|AD|mk|;Sona|AP|en|HS;Soraka|AP|en|H;Swain|AP|mg|HC;Sylas|AP|ap|H;Syndra|AP|mg|BC;Tahm Kench|AP|tk|TS;Taliyah|AP|mg|C;Talon|AD|aa|B;Taric|AP|tk|HSC;Teemo|AP|ah|;Thresh|AP|tk|CS;Tristana|AD|mk|RB;Trundle|AD|br|H;Tryndamere|AD|br|R;Twisted Fate|AP|mg|C;Twitch|AD|mk|R;Udyr|M|br|T;Urgot|AD|br|S;Varus|AD|mk|;Vayne|AD|mk|R;Veigar|AP|mg|BC;Vel'Koz|AP|mg|;Vex|AP|mg|B;Vi|AD|br|C;Viego|AD|br|H;Viktor|AP|mg|;Vladimir|AP|mg|H;Volibear|M|br|H;Warwick|AD|br|H;Wukong|AD|br|C;Xayah|AD|mk|R;Xerath|AP|mg|;Xin Zhao|AD|br|;Yasuo|AD|br|RS;Yone|AD|br|RS;Yorick|AD|br|;Yunara|AD|mk|R;Yuumi|AP|en|HS;Zac|AP|tk|TCH;Zed|AD|aa|B;Zeri|AD|mk|RS;Ziggs|AP|mg|;Zilean|AP|en|C;Zoe|AP|mg|B;Zyra|AP|mg|C"


def norm(s):
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", s.lower())


CH = {}
for _e in CHAMPS_RAW.split(";"):
    _n, _d, _a, _t = _e.split("|")
    CH[norm(_n)] = {"n": _n, "d": _d, "a": _a, "t": _t}
CH["monkeyking"] = CH["wukong"]
CH["nunu"] = CH["nunuwillump"]
CH["renata"] = CH["renataglasc"]
CHAMP_NAMES = {}      # normalized key -> name in the chosen language (Data Dragon)


def champ_from_ddragon(c):
    """Champions not in the table above (new releases): guessed from Riot's own tags."""
    tags, info = c.get("tags", []), c.get("info", {})
    ap = info.get("magic", 0) > info.get("attack", 0)
    t0 = tags[0] if tags else "Fighter"
    a = {"Marksman": "mk", "Mage": "mg", "Tank": "tk", "Support": "en", "Fighter": "br",
         "Assassin": "ap" if ap else "aa"}.get(t0, "br")
    if t0 == "Support" and "Tank" in tags:
        a = "tk"
    traits = ("T" if "Tank" in tags else "") + ("B" if "Assassin" in tags else "") + ("R" if t0 == "Marksman" else "")
    return {"n": c.get("name", c.get("id", "?")), "d": "AP" if ap else "AD", "a": a, "t": traits}


def champ_of(p):
    raw = (p.get("rawChampionName") or "").split("_")[-1]
    return CH.get(norm(raw)) or CH.get(norm(p.get("championName")))


def champ_name(c):
    return CHAMP_NAMES.get(norm(c["n"]), c["n"]) if c else "?"


# ---------- Items (English names below; names in your language and prices come from Data Dragon) ----------
ITEMS, BYID, ICONS = {}, {}, {}
ICON_FAIL = {}            # item id -> time of the last failed download (retried after 20 s)
ITEM_SOURCE = {"version": None}
SUPPORT_QUEST_IDS = {3865, 3866, 3867, 3869, 3870, 3871, 3876, 3877}
# Boots upgraded by the role quest (ADC...): other item ids, kept in their own slot next to the inventory
TIER3_BOOTS = {3168, 3170, 3171, 3172, 3173, 3174, 3175, 3176}
ANTIHEAL = {"Morellonomicon", "Mortal Reminder", "Chempunk Chainsword", "Thornmail",
            "Oblivion Orb", "Executioner's Calling", "Bramble Vest"}
BOOT_NAMES = ["Berserker's Greaves", "Sorcerer's Shoes", "Plated Steelcaps", "Mercury's Treads",
              "Ionian Boots of Lucidity", "Boots of Swiftness", "Gluttonous Greaves", "Swiftmarch",
              "Crimson Lucidity", "Gunmetal Greaves", "Chainlaced Crushers", "Armored Advance",
              "Spellslinger's Shoes", "Immortal Path"]
CACHE_DIR = os.path.join(HERE, "cache")


def get_json(url, ctx=None, timeout=5):
    req = urllib.request.Request(url, headers={"User-Agent": "lol-shop-advisor"})
    with urllib.request.urlopen(req, context=ctx, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def ddragon(path):
    """Data Dragon file, kept in cache/ so the advisor also starts without internet."""
    cache = os.path.join(CACHE_DIR, path.replace("/", "_"))
    try:
        data = get_json(f"{DDRAGON}/{path}")
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(cache, "w", encoding="utf-8") as f:
            json.dump(data, f)
        return data
    except Exception:
        with open(cache, encoding="utf-8") as f:
            return json.load(f)


def stat_line(desc, short):
    """'<stats>+200 PV<br>+10 accélération…</stats>' -> '+200 PV · +10 accélération'"""
    m = re.search(r"<stats>(.*?)</stats>", desc or "", re.S)
    out = []
    for part in re.split(r"<br\s*/?>", m.group(1)) if m else []:
        t = re.sub(r"<[^>]+>", "", part).strip()
        if not t:
            continue
        for a, b in short:
            t = t.replace(a, b)
        out.append(("+" + t) if t[0].isdigit() else t)
    return " · ".join(out)


def active_info(desc, tags):
    """Active effect of an item ('<active>Name</active><br>Effect'), [] if passive or a consumable."""
    if "Consumable" in (tags or []):
        return []
    m = re.search(r"<active>([^<]*)</active>\s*<br>(?!\s*<active>)(.*?)(?:<br>|</mainText>|$)", desc or "", re.S)
    if not m:
        return []
    txt = re.sub(r"\s*\([^)]*\)", "", re.sub(r"<[^>]+>", "", m.group(2))).strip()
    txt = re.split(r"(?<=[.!])\s", txt)[0]
    if len(txt) > 110:
        txt = txt[:107].rsplit(" ", 1)[0] + "…"
    return [m.group(1).strip(), txt]


def inventory(me):
    """Items in the 6 inventory slots (slot 6 is the trinket)."""
    inv = [i for i in me.get("items", []) if isinstance(i.get("slot"), int) and 0 <= i["slot"] <= 5]
    return inv, len({i["slot"] for i in inv}) >= 6


def item_tree(iid, depth=0):
    d = BYID.get(iid)
    out = set()
    for c in (d["frm"] if d else []):
        out.add(c)
        if depth < 3:
            out |= item_tree(c, depth + 1)
    return out


def sell_candidate(inv, keep):
    """Cheapest item worth selling to free a slot: consumables, then starting items, then components.
    Never boots, the support quest item, finished items or a piece of the item you are building."""
    best = None
    for i in inv:
        iid = i.get("itemID")
        d = BYID.get(iid)
        if not d or iid in SUPPORT_QUEST_IDS or iid in keep or "Boots" in d["tags"] or d["en"] in BOOT_NAMES or d["price"] >= 2000:
            continue
        rank = 0 if "Consumable" in d["tags"] else 1 if ("Lane" in d["tags"] or "Jungle" in d["tags"]) else 2
        if not best or (rank, d["price"]) < best[0]:
            best = ((rank, d["price"]), d)
    return best[1] if best else None


def load_data():
    loc = TEXTS.get("ddragon_locale", "en_US")
    try:
        try:
            v = get_json(DDRAGON + "/api/versions.json")[0]
        except Exception:
            v = sorted(f.split("_")[1] for f in os.listdir(CACHE_DIR) if f.startswith("cdn_"))[-1]
        en = ddragon(f"cdn/{v}/data/en_US/item.json")["data"]
        tr = ddragon(f"cdn/{v}/data/{loc}/item.json")["data"] if loc != "en_US" else en
        for iid, it in en.items():
            i = int(iid)
            if i >= 10000 or not it.get("maps", {}).get("11"):
                continue
            d = {"id": i, "en": it["name"], "name": tr.get(iid, {}).get("name", it["name"]),
                 "price": it.get("gold", {}).get("total", 0), "buy": it.get("gold", {}).get("purchasable", False),
                 "frm": [int(x) for x in it.get("from", []) if x.isdigit()],
                 "stats": it.get("stats", {}), "tags": it.get("tags", []),
                 "act": active_info(tr.get(iid, it).get("description", ""), it.get("tags", [])),
                 "fx": stat_line(tr.get(iid, it).get("description", ""), TEXTS.get("stat_short", []))}
            BYID[i] = d
            if d["buy"] and (it["name"] not in ITEMS or i < ITEMS[it["name"]]["id"]):
                ITEMS[it["name"]] = d
        ITEM_SOURCE["version"] = v
        champs = ddragon(f"cdn/{v}/data/{loc}/champion.json")["data"]
        for key, c in champs.items():
            CHAMP_NAMES[norm(key)] = c["name"]
            if norm(key) not in CH and norm(c["name"]) not in CH:
                CH[norm(key)] = champ_from_ddragon(c)
        for k, c in list(CH.items()):          # display names in the chosen language (Wukong = MonkeyKing…)
            if k in CHAMP_NAMES:
                CHAMP_NAMES[norm(c["n"])] = CHAMP_NAMES[k]
        print(T("console.items_loaded", v=v))
    except Exception as e:
        print(T("console.ddragon_fail", err=e))


def icon_bytes(item_id):
    v = ITEM_SOURCE["version"]
    if not item_id or not v:
        return None
    if item_id in ICONS:
        return ICONS[item_id]
    if time.time() - ICON_FAIL.get(item_id, 0) < 20:
        return None
    data = None
    path = os.path.join(CACHE_DIR, f"icon_{item_id}.png")
    try:
        with open(path, "rb") as f:
            data = f.read()
    except Exception:
        for _ in range(2):
            try:
                req = urllib.request.Request(f"{DDRAGON}/cdn/{v}/img/item/{item_id}.png", headers={"User-Agent": "lol-shop-advisor"})
                with urllib.request.urlopen(req, timeout=6) as r:
                    data = r.read()
                os.makedirs(CACHE_DIR, exist_ok=True)
                with open(path, "wb") as f:
                    f.write(data)
                break
            except Exception:
                pass
    if data:
        ICONS[item_id] = data
    else:
        ICON_FAIL[item_id] = time.time()
    return data


def item_why(name):
    key = "item." + name
    return T(key) if key in TEXTS else T("why.generic")


def boots_why(name):
    key = "why.boots." + name
    return T(key) if key in TEXTS else T("why.generic_boots")


def pick(options):
    """First item of the list that exists in the current patch."""
    for o in ([options] if isinstance(options, str) else options):
        if o in ITEMS:
            return o
    return None


# ---------- Builds by champion type ----------
# Each core slot lists alternatives: the first one found in the current patch is used.
BUILDS = {
    "mk":  {"start": ["Doran's Blade", "Health Potion"], "boots": "Berserker's Greaves",
            "core": [["Yun Tal Wildarrows", "Kraken Slayer"], ["Infinity Edge"], ["Navori Flickerblade", "Phantom Dancer"]],
            "late": [["Bloodthirster"], ["Lord Dominik's Regards"]]},
    "mg":  {"start": ["Doran's Ring", "Health Potion"], "boots": "Sorcerer's Shoes",
            "core": [["Luden's Echo", "Malignance"], ["Shadowflame"], ["Rabadon's Deathcap"]],
            "late": [["Void Staff"], ["Zhonya's Hourglass"]]},
    "ap":  {"start": ["Doran's Ring", "Health Potion"], "boots": "Sorcerer's Shoes",
            "core": [["Hextech Rocketbelt", "Stormsurge"], ["Shadowflame"], ["Rabadon's Deathcap"]],
            "late": [["Zhonya's Hourglass"], ["Void Staff"]]},
    "ah":  {"start": ["Doran's Ring", "Health Potion"], "boots": "Berserker's Greaves",
            "core": [["Nashor's Tooth"], ["Guinsoo's Rageblade"], ["Rabadon's Deathcap"]],
            "late": [["Void Staff"], ["Zhonya's Hourglass"]]},
    "aa":  {"start": ["Doran's Blade", "Health Potion"], "boots": "Ionian Boots of Lucidity",
            "core": [["Youmuu's Ghostblade"], ["Voltaic Cyclosword", "Hubris"], ["Serylda's Grudge"]],
            "late": [["Edge of Night"], ["Axiom Arc"]]},
    "br":  {"start": ["Doran's Blade", "Health Potion"], "boots": "Plated Steelcaps",
            "core": [["Black Cleaver", "Trinity Force"], ["Sterak's Gage"], ["Death's Dance"]],
            "late": [["Spirit Visage"], ["Maw of Malmortius"]]},
    "tk":  {"start": ["Doran's Shield", "Health Potion"], "boots": "Plated Steelcaps",
            "core": [["Sunfire Aegis", "Hollow Radiance"], ["Jak'Sho, The Protean"], ["Thornmail"]],
            "late": [["Kaenic Rookern"], ["Frozen Heart"]]},
    "en":  {"start": ["World Atlas", "Health Potion"], "boots": "Ionian Boots of Lucidity",
            "core": [["Moonstone Renewer", "Echoes of Helia"], ["Redemption"], ["Staff of Flowing Water"]],
            "late": [["Mikael's Blessing"], ["Dawncore"]]},
    "tks": {"start": ["World Atlas", "Health Potion"], "boots": "Plated Steelcaps",
            "core": [["Locket of the Iron Solari"], ["Knight's Vow"], ["Zeke's Convergence"]],
            "late": [["Frozen Heart"], ["Thornmail"]]},
    "mgs": {"start": ["World Atlas", "Health Potion"], "boots": "Sorcerer's Shoes",
            "core": [["Liandry's Torment"], ["Rylai's Crystal Scepter"], ["Zhonya's Hourglass"]],
            "late": [["Void Staff"], ["Morellonomicon"]]},
}
CHAMP_BUILDS = {}         # builds made for one champion ("champions" in builds.json): normalized name -> build
# Items the game does not let you own together
EXCLUSIVE = [{"Lord Dominik's Regards", "Mortal Reminder", "Serylda's Grudge", "Black Cleaver", "Terminus"},
             {"Immortal Shieldbow", "Sterak's Gage", "Maw of Malmortius", "Archangel's Staff"},
             {"Trinity Force", "Lich Bane", "Iceborn Gauntlet", "Essence Reaver"},
             {"Manamune", "Archangel's Staff", "Winter's Approach"},
             {"Mortal Reminder", "Chempunk Chainsword", "Morellonomicon", "Thornmail"}]   # allowed, but one anti-heal is enough
# Items that turn into another one once charged: they still count as owned
TRANSFORMS = {"Muramana": "Manamune", "Seraph's Embrace": "Archangel's Staff", "Fimbulwinter": "Winter's Approach"}
# ---------- Online updates from the GitHub repository ----------
VERSION = "1.8.0"
REPO_RAW = "https://raw.githubusercontent.com/rivs-k/lol-shop-advisor/main/"
UPDATABLE = {"shop_advisor.py", "Start.bat", "README.md", "shop_default.json", "builds.json", "icon.ico"}


def fetch_raw(path, timeout=8):
    url = REPO_RAW + path + "?v=" + str(int(time.time() // 300))      # avoids a stale copy
    req = urllib.request.Request(url, headers={"User-Agent": "lol-shop-advisor", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _valid_builds(b):
    try:
        return isinstance(b, dict) and all(
            isinstance(x["start"], list) and isinstance(x["boots"], str) and
            all(isinstance(slot, list) for slot in x["core"] + x["late"]) for x in b.values())
    except Exception:
        return False


def load_builds():
    """builds.json: online copy (follows the patches) > last downloaded copy > local file > built-in table."""
    cache = os.path.join(CACHE_DIR, "builds.json")
    data, src = None, "builtin"
    if CONFIG.get("online_builds", True) and "--no-update" not in ARGS:
        try:
            data, src = json.loads(fetch_raw("builds.json").decode("utf-8")), "online"
            if not _valid_builds(data.get("builds")):
                raise ValueError("invalid builds.json")
            os.makedirs(CACHE_DIR, exist_ok=True)
            with open(cache, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
        except Exception:
            data = None
    for path, name in ((cache, "cache"), (os.path.join(HERE, "builds.json"), "local")):
        if data is None:
            try:
                with open(path, encoding="utf-8") as f:
                    data, src = json.load(f), name
                if not _valid_builds(data.get("builds")):
                    data = None
            except Exception:
                data = None
    try:                                              # a newer file next to the program wins
        with open(os.path.join(HERE, "builds.json"), encoding="utf-8") as f:
            mine = json.load(f)
        if data and _valid_builds(mine.get("builds")) and str(mine.get("version", "")) > str(data.get("version", "")):
            data, src = mine, "local"
    except Exception:
        pass
    if data and _valid_builds(data.get("builds")):
        BUILDS.update(data["builds"])
        for k, b in (data.get("champions") or {}).items():
            if _valid_builds({k: dict({"start": []}, **b)} if isinstance(b, dict) else None) and isinstance(b.get("roles"), list):
                CHAMP_BUILDS[norm(k)] = b
        texts = data.get("texts", {})
        for k, v in texts.get("en", {}).items():          # explanations for items added after this version
            TEXTS.setdefault(k, v)
        TEXTS.update(texts.get(LANG, {}))
        print(T("console.builds_" + src, v=data.get("version", "?")))
    else:
        print(T("console.builds_builtin"))


def _vt(v):
    return tuple(int(x) for x in re.findall(r"\d+", str(v))[:3])


def _allowed(f):
    return ".." not in f and not os.path.isabs(f) and (f in UPDATABLE or re.fullmatch(r"lang/[a-z]{2,3}(_[A-Za-z]{2})?\.json", f))


def self_update():
    """Checks version.json on GitHub; if newer, downloads, checks, backs up the old files and restarts."""
    if not CONFIG.get("auto_update", True) or DEMO or "--no-update" in ARGS:
        return
    try:
        info = json.loads(fetch_raw("version.json").decode("utf-8"))
    except Exception:
        return                                            # offline: keep the current version
    if _vt(info.get("version", "0")) <= _vt(VERSION):
        return
    new_v = info["version"]
    print(T("console.updating", old=VERSION, new=new_v))
    try:
        files = {}
        for f in info.get("files", []):
            if not _allowed(f):
                continue
            data = fetch_raw(f)
            if f.endswith(".py"):
                compile(data, f, "exec")                  # refuses a broken file
            elif f.endswith(".json"):
                json.loads(data.decode("utf-8"))
            files[f] = data
        if "shop_advisor.py" not in files:
            raise ValueError("shop_advisor.py missing")
        backup = os.path.join(HERE, "backup", VERSION)
        for f, data in files.items():
            dst = os.path.join(HERE, *f.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if os.path.exists(dst):
                os.makedirs(os.path.dirname(os.path.join(backup, *f.split("/"))), exist_ok=True)
                with open(dst, "rb") as a, open(os.path.join(backup, *f.split("/")), "wb") as b:
                    b.write(a.read())
            with open(dst + ".new", "wb") as out:
                out.write(data)
            os.replace(dst + ".new", dst)
    except Exception as e:
        print(T("console.update_failed", err=e))
        return
    notes = info.get("notes", {})
    print(T("console.updated", new=new_v, notes=notes.get(LANG) or notes.get("en", "")))
    import subprocess
    sys.exit(subprocess.call([sys.executable, os.path.join(HERE, "shop_advisor.py")] + sys.argv[1:]))


ROLE_KEYS = {"TOP": "top", "JUNGLE": "jungle", "MIDDLE": "mid", "MID": "mid", "BOTTOM": "adc", "BOT": "adc",
             "UTILITY": "support", "SUPPORT": "support", "ADC": "adc"}
DEFAULT_ROLE = {"mk": "adc", "mg": "mid", "ap": "mid", "ah": "top", "aa": "mid", "br": "top", "tk": "top", "en": "support"}


def detect_role(me, c):
    forced = ARGS.get("--role") or CONFIG.get("role", "auto")
    if forced and forced != "auto":
        return ROLE_KEYS.get(str(forced).upper(), str(forced).lower()), "config"
    pos = (me.get("position") or "").upper()
    if pos in ROLE_KEYS:
        return ROLE_KEYS[pos], "game"
    spells = json.dumps(me.get("summonerSpells", {}))
    if "Smite" in spells or "SummonerSmite" in spells:
        return "jungle", "smite"
    return DEFAULT_ROLE.get(c["a"] if c else "br", "mid"), "guess"


def build_type(c, role):
    a = c["a"] if c else "br"
    if role == "support":
        return {"tk": "tks", "br": "tks", "mg": "mgs", "ap": "mgs", "ah": "mgs"}.get(a, a)
    if a == "en":
        return "mg"                       # an enchanter played in another role builds like a mage
    return a


# ---------- Analysis of the game (same info as the Tab scoreboard) ----------
def build_of(pl):
    gold = ad = ap = armor = mr = hp = crit = aspd = 0
    leth = antiheal = vamp = False
    items = []
    for i in pl.get("items", []):
        d = BYID.get(i.get("itemID"))
        n = int(i.get("count", 1) or 1)
        price = (d["price"] if d else i.get("price", 0)) or 0
        items.append(d["name"] if d else i.get("displayName", "?"))
        if d and "Consumable" in d.get("tags", []):
            continue
        gold += price
        if not d:
            continue
        st = d.get("stats", {})
        ad += st.get("FlatPhysicalDamageMod", 0) * n
        ap += st.get("FlatMagicDamageMod", 0) * n
        armor += st.get("FlatArmorMod", 0) * n
        mr += st.get("FlatSpellBlockMod", 0) * n
        hp += st.get("FlatHPPoolMod", 0) * n
        crit += st.get("FlatCritChanceMod", 0) * n
        aspd += st.get("PercentAttackSpeedMod", 0) * n
        if "ArmorPenetration" in d.get("tags", []):
            leth = True
        if d["en"] in ANTIHEAL:
            antiheal = True
        if d["price"] >= 2500 and {"LifeSteal", "SpellVamp"} & set(d.get("tags", [])):
            vamp = True                     # heals himself with his items (Bloodthirster, Riftmaker...)
    c = champ_of(pl)
    dmg = c["d"] if c else "M"
    if ad + ap >= 40:                       # items tell better than the champion where the damage comes from
        dmg = "AP" if ap > ad * 1.6 else "AD" if ad * 1.6 > ap else "M"
    tank = (armor + mr >= 90 or hp >= 900) and ad + ap < 60
    label = [T("label." + dmg)]
    if crit >= 0.25: label.append(T("label.crit"))
    if leth: label.append(T("label.lethality"))
    if tank or (c and "T" in c["t"]): label.append(T("label.tank"))
    if antiheal: label.append(T("label.antiheal"))
    return {"gold": gold, "dmg": dmg, "crit": crit, "aspd": aspd, "ap": ap, "ad": ad, "leth": leth,
            "tank": tank, "antiheal": antiheal, "vamp": vamp, "items": items, "label": ", ".join(label)}


def profile(players):
    ad = ap = 0.0
    p = {k: [] for k in "HTCBSR"}
    p.update(crit=[], leth=[], antiheal=[], names=[], Hstrong=[])
    for pl in players:
        c = champ_of(pl)
        if not c:
            continue
        b, nm = pl["_b"], champ_name(c)
        p["names"].append(nm)
        w = 0.5 if c["a"] == "tk" else 0.4 if c["a"] == "en" else 1
        w *= 1 + b["gold"] / 4000           # an enemy rich in items weighs more
        if b["dmg"] == "AD":
            ad += w
        elif b["dmg"] == "AP":
            ap += w
        else:
            ad += w / 2; ap += w / 2
        for k in "HCBSR":
            if k in c["t"]:
                p[k].append(nm)
        if "T" in c["t"] or b["tank"]:
            p["T"].append(nm)
        if b["crit"] >= 0.25: p["crit"].append(nm)
        if b["leth"]: p["leth"].append(nm)
        if b["antiheal"]: p["antiheal"].append(nm)
        if b["vamp"] and nm not in p["H"]:
            p["H"].append(nm)
        sc = pl.get("scores", {})
        if nm in p["H"] and (sc.get("kills", 0) > sc.get("deaths", 0) or b["gold"] >= 3000):
            p["Hstrong"].append(nm)         # a healer who is doing well: one is enough to need anti-heal
    p["n"] = len(p["names"])
    p["ad"] = ad / (ad + ap) if ad + ap else 0.5
    return p


def item_view(name, why="", owned=False, kind="core"):
    it = ITEMS[name]
    return {"name": it["name"], "en": it["en"], "price": it["price"], "why": why, "owned": owned, "kind": kind,
            "id": it["id"], "fx": it.get("fx", ""), "act": it.get("act", []), "key": name}


def recipe(iid, pool):
    """What an item really costs you: its price minus the pieces you already own (like the game does).
    pool: how many of each item you own; the pieces used are taken out of it.
    Returns (gold to pay, [(piece id, gold to pay for it, its own pieces), ...] for each piece still to buy)."""
    d = BYID.get(iid)
    if not d:
        return 0, []
    total, pieces = d["price"], []
    for c in d["frm"]:
        dc = BYID.get(c)
        if not dc:
            continue
        if pool.get(c, 0) > 0:
            pool[c] -= 1
            total -= dc["price"]
            continue
        sub_cost, sub_pieces = recipe(c, pool)
        total -= dc["price"] - sub_cost
        pieces.append((c, sub_cost, sub_pieces))
    return max(0, total), pieces


MANA_ITEMS = {"mg": ["Luden's Echo", "Malignance", "Blackfire Torch", "Archangel's Staff", "Rod of Ages"],
              "en": ["Moonstone Renewer", "Echoes of Helia", "Staff of Flowing Water", "Redemption", "Dawncore"],
              "tk": ["Winter's Approach", "Frozen Heart"],
              "mk": ["Essence Reaver", "Manamune"]}
MANA_ITEMS.update(ap=["Malignance", "Luden's Echo", "Blackfire Torch"], ah=MANA_ITEMS["mg"], aa=MANA_ITEMS["mk"],
                  br=["Manamune", "Essence Reaver"], mgs=["Malignance", "Luden's Echo", "Blackfire Torch"])
MANA_FIRST = {"mg", "ap", "mgs", "en"}        # casters who run dry early: their 1st item must give mana
SURVIVE = {"mg": (["Zhonya's Hourglass"], ["Banshee's Veil"]),
           "mk": (["Guardian Angel"], ["Maw of Malmortius", "Guardian Angel"]),
           "br": (["Death's Dance", "Sterak's Gage"], ["Maw of Malmortius", "Spirit Visage"]),
           "tk": (["Randuin's Omen", "Thornmail"], ["Force of Nature", "Kaenic Rookern"])}
SURVIVE.update(ap=SURVIVE["mg"], ah=SURVIVE["mg"], en=SURVIVE["mg"], aa=SURVIVE["mk"])
SELF = {"t": -1.0, "low": False, "dry": 0, "lowt": 0.0, "boots": False}
STEALTHY = {norm(x) for x in ("Evelynn", "Akali", "Twitch", "Shaco", "Kha'Zix", "Rengar", "Pyke", "Teemo", "Wukong", "Vayne", "Talon")}


def track_self(ap_, me, gtime):
    """Watches how YOUR game goes: how many times your mana runs out."""
    if gtime < SELF["t"] - 5:
        SELF.update(low=False, dry=0, lowt=0.0, boots=False)   # new game
    dt = min(max(gtime - SELF["t"], 0), 2) if SELF["t"] >= 0 else 0
    SELF["t"] = gtime
    st = ap_.get("championStats", {}) or {}
    if me.get("isDead") or str(st.get("resourceType", "")).upper() != "MANA" or (st.get("resourceMax") or 0) < 50:
        return
    r = (st.get("resourceValue") or 0) / st["resourceMax"]
    if r < 0.25:
        SELF["lowt"] += dt                              # time spent with almost no mana
    if not SELF["low"] and r < 0.15:
        SELF["low"] = True
        SELF["dry"] += 1                                # out of mana once more
    elif SELF["low"] and r > 0.4:
        SELF["low"] = False


def mana_trouble():
    if SELF["t"] < 15 * 60:                             # early game: react the first time it happens
        return SELF["dry"] >= 1 or SELF["lowt"] >= 15
    return SELF["dry"] >= 2 or SELF["lowt"] >= 45


def gives_mana(name):
    d = ITEMS.get(name)
    return bool(d and d["price"] >= 2000 and {"Mana", "ManaRegen"} & set(d["tags"]))


def advise(g):
    ap_ = g.get("activePlayer", {})
    players = g.get("allPlayers", [])
    my_ids = {ap_.get("riotId"), ap_.get("summonerName")} - {None, ""}
    me = next((p for p in players if p.get("riotId") in my_ids or p.get("summonerName") in my_ids), None)
    if not me:
        return {"status": "waiting", "msg": T("ui.spectator")}
    for p in players:
        p["_b"] = build_of(p)
    team = me.get("team")
    allies = [p for p in players if p.get("team") == team and p is not me]
    enemies = [p for p in players if p.get("team") != team]
    gold = int(ap_.get("currentGold", 0))
    gtime = g.get("gameData", {}).get("gameTime", 0)
    mine = champ_of(me)
    role, role_src = detect_role(me, mine)
    bt = build_type(mine, role)
    base = BUILDS[bt]
    own = CHAMP_BUILDS.get(norm(mine["n"])) if mine else None
    if own and role in own["roles"]:                 # a build made for this champion
        base = dict(base, boots=own["boots"], core=own["core"], late=own["late"])
    cls = {"tks": "tk", "mgs": "mg"}.get(bt, bt)      # family used for defensive choices
    support = role == "support"

    track_self(ap_, me, gtime)
    owned_ids = {i.get("itemID") for i in me.get("items", [])} - {None, 0}
    owned_count = {}
    for i in me.get("items", []):
        if i.get("itemID"):
            owned_count[i["itemID"]] = owned_count.get(i["itemID"], 0) + 1
    owned_names = {norm(i.get("displayName")) for i in me.get("items", [])}
    owned_en = {TRANSFORMS.get(BYID[i]["en"], BYID[i]["en"]) for i in owned_ids if i in BYID}

    def has(name):
        it = ITEMS.get(name)
        return bool(it) and (it["id"] in owned_ids or norm(it["name"]) in owned_names or norm(it["en"]) in owned_names or it["en"] in owned_en)

    # Boots: any boots seen once this game count (upgraded boots move to their own slot)
    if any(i in TIER3_BOOTS or (i in BYID and "Boots" in BYID[i]["tags"] and BYID[i]["price"] > 300) for i in owned_ids):
        SELF["boots"] = True
    boots_done = SELF["boots"]

    ep = profile(enemies)
    tips = []

    # Most dangerous enemy: kills AND gold spent on items
    avg = sum(p["_b"]["gold"] for p in enemies) / max(1, len(enemies))
    threat = None
    for p in enemies:
        s, b = p.get("scores", {}), p["_b"]
        score = b["gold"] / 1000 + s.get("kills", 0) * 1.5 + s.get("assists", 0) * 0.3 - s.get("deaths", 0) * 0.7
        fed = s.get("kills", 0) >= 4 or (b["gold"] >= 2500 and b["gold"] >= avg * 1.35)
        if fed and champ_of(p) and (not threat or score > threat[0]):
            threat = (score, p)
    tp = threat[1] if threat else None
    tc, tb = (champ_of(tp), tp["_b"]) if tp else (None, None)
    tn = champ_name(tc) if tc else ""

    # Allies, and the ADC when you play support
    ally_c = [(champ_of(p), p["_b"], p) for p in allies if champ_of(p)]
    adc = next((x for x in ally_c if (x[2].get("position") or "").upper() == "BOTTOM"), None) \
        or next((x for x in ally_c if x[0]["a"] == "mk"), None)
    adc_info = None
    if adc and support:
        ac, ab, apl = adc
        s = apl.get("scores", {})
        style = ("ap" if ab["ap"] >= 60 and ab["ap"] > ab["ad"] else
                 "aspd" if ab["aspd"] >= 0.4 or (ab["gold"] < 1500 and "R" in ac["t"]) else
                 "crit" if ab["crit"] >= 0.25 else "ad")
        fed = s.get("kills", 0) >= 4 or (ab["gold"] >= 2500 and ab["gold"] == max(x[1]["gold"] for x in ally_c))
        weak = s.get("deaths", 0) >= s.get("kills", 0) + 3
        adc_info = {"champ": champ_name(ac), "style": style, "fed": fed, "weak": weak,
                    "kda": f"{s.get('kills',0)}/{s.get('deaths',0)}/{s.get('assists',0)}",
                    "items": ab["items"], "gold": ab["gold"], "style_label": T("adc_style." + style)}
    an = adc_info["champ"] if adc_info else None
    ap_allies = [champ_name(c) for c, b, p in ally_c if b["ap"] >= 60]
    engagers = [champ_name(c) for c, b, p in ally_c if "C" in c["t"] and c["a"] in ("tk", "br")]

    # ---- Boots
    boots = (base["boots"], boots_why(base["boots"]))
    attackers = sorted(set(ep["R"]) | set(ep["crit"]))
    need = 2 if cls in ("tk", "br", "en") else 3          # damage dealers keep their damage boots longer
    if ep["n"] and cls != "mk":
        if len(ep["crit"]) >= need or (ep["ad"] >= 0.7 and len(attackers) >= need):
            boots = ("Plated Steelcaps", TN("why.boots_steel", ep["crit"] if len(ep["crit"]) >= need else attackers))
        elif len(ep["C"]) >= 3:
            boots = ("Mercury's Treads", T("why.boots_merc_cc", n=len(ep["C"])))
        elif ep["ad"] <= 0.35:
            boots = ("Mercury's Treads", T("why.boots_merc_ap"))

    # ---- Core build (first available item of each slot)
    core = []
    for i, slot in enumerate(base["core"]):
        nm = pick(slot)
        if nm:
            core.append((nm, T("why.first", what=item_why(nm)) if i == 0 else item_why(nm)))
    if support and adc_info and adc_info["style"] == "ap" and bt == "en":
        core = [c for c in core if c[0] != "Staff of Flowing Water"]

    # ---- Casters: the 1st item gives mana, so you don't run dry early in the game
    uses_mana = str((ap_.get("championStats") or {}).get("resourceType", "")).upper() == "MANA"
    if uses_mana and cls in MANA_FIRST and core and not has(core[0][0]) and not gives_mana(core[0][0]):
        mname = next((c[0] for c in core if gives_mana(c[0])), None) or \
            next((n for n in MANA_ITEMS.get(cls, []) if gives_mana(n)), None)
        if mname and not has(mname):
            core = [(mname, T("why.mana_first"))] + [c for c in core if c[0] != mname]

    # ---- Situational items (name, reason, priority)
    sit = []
    add = lambda name, why, pr: sit.append((pick(name), why, pr)) if pick(name) else None
    H, Tk = ep["H"], ep["T"]
    # anti-heal
    mypos = (me.get("position") or "").upper()
    lane = {"BOTTOM", "UTILITY"} if mypos in ("BOTTOM", "UTILITY") else {mypos} if mypos else set()
    facing = [champ_name(champ_of(p)) for p in enemies if champ_of(p) and (p.get("position") or "").upper() in lane]
    if len(H) >= 2 or ep["Hstrong"] or (tc and champ_name(tc) in H) or any(n in H for n in facing):
        ah_item = {"mk": "Mortal Reminder", "aa": "Chempunk Chainsword", "br": "Chempunk Chainsword",
                   "mg": "Morellonomicon", "ap": "Morellonomicon", "ah": "Morellonomicon",
                   "tk": "Thornmail", "en": "Oblivion Orb"}[cls]
        add(ah_item, TN("why.antiheal", H), 3 * len(H) + (3 if ep["Hstrong"] or any(n in H for n in facing) else 0))
    # penetration against tanks
    if len(Tk) >= 2:
        pen = {"mk": "Lord Dominik's Regards", "aa": "Serylda's Grudge", "br": "Black Cleaver",
               "mg": "Void Staff", "ap": "Void Staff", "ah": "Void Staff"}.get(cls)
        if pen:
            add(pen, TN("why.pen_armor" if cls in ("mk", "aa", "br") else "why.pen_magic", Tk), 2 * len(Tk) + 1)
        if cls == "mg" and not support:
            add("Liandry's Torment", TN("why.liandry_tanks", Tk), 2 * len(Tk))
    # shields
    if len(ep["S"]) >= 2 and cls in ("mk", "aa", "br"):
        add("Serpent's Fang", TN("why.shields", ep["S"]), 1.5 * len(ep["S"]))
    ad_threat = tc and tb["dmg"] == "AD"
    ap_threat = tc and tb["dmg"] == "AP"
    ad_heavy, ap_heavy = ep["n"] and ep["ad"] >= 0.65, ep["n"] and ep["ad"] <= 0.35
    # defense by family
    if cls == "mk":
        if len(ep["B"]) >= 2 or len(ep["leth"]) >= 1:
            add("Guardian Angel", TN("why.ga", ep["leth"] or ep["B"]), 1.5 * len(ep["B"]) + 2 * len(ep["leth"]))
        if len(ep["C"]) >= 3:
            add("Mercurial Scimitar", T("why.qss", n=len(ep["C"])), len(ep["C"]))
    if cls in ("mg", "ap", "ah", "en"):
        if ad_threat or ep["leth"] or (ad_heavy and ep["B"]):
            why = (T("why.zhonya_threat", champ=tn) if ad_threat else
                   TN("why.zhonya_leth", ep["leth"]) if ep["leth"] else T("why.zhonya_ad"))
            add("Zhonya's Hourglass", why, 7 if (ad_threat or ep["leth"]) else 4)
        if ap_threat or ap_heavy:
            add("Banshee's Veil", T("why.banshee_threat", champ=tn) if ap_threat else T("why.banshee_ap"), 7 if ap_threat else 4)
    if cls == "aa":
        if ap_heavy or ap_threat:
            add("Maw of Malmortius", T("why.maw"), 5)
        if len(ep["C"]) >= 3:
            add("Edge of Night", T("why.edge", n=len(ep["C"])), len(ep["C"]))
    if cls == "br":
        if ap_heavy or ap_threat:
            add("Maw of Malmortius", T("why.maw"), 5)
            add("Spirit Visage", T("why.spirit"), 4)
        if len(ep["R"]) + len(ep["crit"]) >= 2:
            add("Thornmail", TN("why.thorn", ep["crit"] or ep["R"]), 3)
    if cls == "tk":
        if ad_heavy or ad_threat or len(ep["R"]) >= 2:
            add("Thornmail", TN("why.thorn", ep["R"] or ep["crit"] or [tn]), 3 + len(ep["R"]))
        if len(ep["crit"]) >= 1:
            add("Randuin's Omen", TN("why.randuin", ep["crit"]), 2 + len(ep["crit"]))
        if ap_heavy or ap_threat:
            add("Force of Nature", T("why.fon"), 5)
            add("Kaenic Rookern", T("why.kaenic"), 4)
        if ad_heavy:
            add("Frozen Heart", T("why.frozen"), 3)
    # support: depends on your ADC and team
    if support and bt == "en":
        if adc_info:
            st = adc_info["style"]
            if st == "aspd":
                add("Ardent Censer", T("why.ardent_aspd", champ=an), 8 if adc_info["fed"] else 7)
            elif st == "crit":
                add("Ardent Censer", T("why.ardent_crit", champ=an), 6 if adc_info["fed"] else 5)
            elif st == "ap":
                add("Staff of Flowing Water", T("why.staff_adc", champ=an), 8)
            if adc_info["weak"] and (ep["C"] or ep["leth"] or ep["B"]):
                add("Mikael's Blessing", T("why.mikael_adc", champ=an), 7)
        if len(ep["C"]) >= 3:
            add("Mikael's Blessing", T("why.mikael_cc", n=len(ep["C"])), 1.5 * len(ep["C"]))
        if len(ep["antiheal"]) >= 2 or engagers:
            why = (TN("why.shurelya_antiheal", ep["antiheal"]) if len(ep["antiheal"]) >= 2
                   else TN("why.shurelya_engage", engagers))
            add("Shurelya's Battlesong", why, 3 + (3 if len(ep["antiheal"]) >= 2 else 0))
        if len(ep["B"]) >= 2:
            add("Locket of the Iron Solari", TN("why.locket", ep["B"]), 1.5 * len(ep["B"]))
        if ap_allies and not any(x[0] == "Staff of Flowing Water" for x in core):
            add("Staff of Flowing Water", TN("why.staff_allies", ap_allies), 3)
    if support and bt == "tks" and adc_info:
        add("Knight's Vow", T("why.vow_adc", champ=an), 6 if adc_info["fed"] or adc_info["weak"] else 3)
    for slot in base["late"]:
        nm = pick(slot)
        if nm:
            sit.append((nm, item_why(nm), 1))

    # ---- How YOU play: always out of mana, or dying a lot -> that comes first
    my = me.get("scores", {})
    no_mana_item = uses_mana and not any(gives_mana(n) for n in owned_en)
    short_mana = mana_trouble() and no_mana_item
    # The 1st item of the build is bought before anything else (even anti-heal),
    # unless the enemy who heals is the one carrying the game
    first = next((c for c in core[:1]), None)
    healer_ahead = tc and champ_name(tc) in H
    lead = (first[0], first[1], "core") if first and not healer_ahead else None
    if no_mana_item and cls in MANA_FIRST and core and gives_mana(core[0][0]):
        lead = (core[0][0], T("why.mana_first"), "core")
    if short_mana:
        plan = [c[0] for c in core] + [x[0] for x in sit]
        mname = next((n for n in plan if gives_mana(n)), None) or \
            next((n for n in MANA_ITEMS.get(cls, []) if gives_mana(n)), None)
        if mname:
            why = T("why.mana")
            lead = (mname, why, "core")
            k = next((i for i, c in enumerate(core) if c[0] == mname), None)
            if k is not None:
                core.insert(0, (mname, why))
                del core[k + 1]
            else:
                add(mname, why, 9)
    dying = my.get("deaths", 0) >= 4 and my.get("deaths", 0) >= my.get("kills", 0) + 2
    if dying and cls in SURVIVE:
        phys = (ep["ad"] if ep["n"] else 0.5) >= 0.5
        sname = pick(SURVIVE[cls][0 if phys else 1])
        if sname:
            add(sname, T("why.dying_ad" if phys else "why.dying_ap", n=my.get("deaths", 0)), 8)

    best = {}
    for x in sit:
        if x[0] and (x[0] not in best or x[2] > best[x[0]][2]):
            best[x[0]] = x
    sit = sorted(best.values(), key=lambda x: -x[2])
    core_names = {c[0] for c in core}
    urgent = [x for x in sit if x[2] >= 6 and x[0] not in core_names]

    # ---- Buying order: 1st core item, boots, urgent items, rest of the core, situational
    # anti-heal already in the build: it moves up to 2nd place instead of buying two of them
    if any(x[0] in ANTIHEAL for x in urgent):
        k = next((i for i, c in enumerate(core) if i and c[0] in ANTIHEAL), None)
        if k is not None:
            why = next(x[1] for x in urgent if x[0] in ANTIHEAL)
            urgent = [x for x in urgent if x[0] not in ANTIHEAL]
            sit = [x for x in sit if x[0] not in ANTIHEAL]
            core.insert(1, (core.pop(k)[0], why))
    order = [lead] if lead else []
    order += [(x[0], x[1], "sit") for x in urgent if x[2] >= 9]
    order += ([(core[0][0], core[0][1], "core")] if core else []) + [(boots[0], boots[1], "core")]
    order += [(x[0], x[1], "sit") for x in urgent]
    order += [(c[0], c[1], "core") for c in core[1:]]
    order += [(x[0], x[1], "sit") for x in sit if x not in urgent]
    seen, path = set(), []
    for n, why, kind in order:
        if not n or n in seen or n not in ITEMS:
            continue
        if not has(n) and any(n in g and ((g - {n}) & (seen | owned_en)) for g in EXCLUSIVE):
            continue                                     # the shop would refuse it
        seen.add(n)
        owned = has(n) or (n == boots[0] and (boots_done or any(has(b) for b in BOOT_NAMES if b != "Boots")))
        v = item_view(n, why, owned, kind)
        if not owned:
            v["price"] = recipe(v["id"], dict(owned_count))[0]
        path.append(v)
    path = path[:7]

    # ---- Next purchase
    nxt = None
    pets = ["Gustwalker Hatchling", "Scorchclaw Pup", "Mosstomper Seedling"]
    start_needed = gtime < 90 and not any(has(x) for x in base["start"] + pets) and not (owned_ids & SUPPORT_QUEST_IDS)
    if start_needed:
        start = list(base["start"])
        if role == "jungle":
            pet = pick({"tk": ["Mosstomper Seedling"], "aa": ["Scorchclaw Pup"], "ap": ["Scorchclaw Pup"],
                        "mk": ["Scorchclaw Pup"]}.get(cls, []) + pets)
            start = [pet, "Health Potion"] if pet else start
        elif role == "support":
            start = ["World Atlas", "Health Potion"]
        first = pick(start[0])
        if first:
            key = {"World Atlas": "why.start_atlas", "Doran's Blade": "why.start_doran", "Doran's Ring": "why.start_doran",
                   "Doran's Shield": "why.start_doran_shield"}.get(first, "why.start_pet" if role == "jungle" else "why.start_doran")
            nxt = dict(item_view(first, T(key)), missing=max(0, ITEMS[first]["price"] - gold), parts=[], full=ITEMS[first]["price"])
    if not nxt:
        target = next((p for p in path if not p["owned"]), None)
        if target:
            it = ITEMS[target["key"]]
            cost, pieces = recipe(it["id"], dict(owned_count))
            missing = max(0, cost - gold)
            parts = []
            if missing:
                def affordable(pcs, depth=0):
                    out = []
                    for c, c_cost, c_pieces in pcs:
                        if c_cost <= gold:
                            out.append((c_cost, BYID[c]))
                        elif depth < 1:
                            out += affordable(c_pieces, depth + 1)
                    return out
                uniq = {}
                mana_pc = uses_mana and (cls in MANA_FIRST or mana_trouble())
                gm = lambda d: mana_pc and bool({"Mana", "ManaRegen"} & set(d.get("tags", [])))
                for c_cost, d in sorted(affordable(pieces), key=lambda x: (not gm(x[1]), -x[0])):   # mana pieces first
                    uniq.setdefault(d["id"], (c_cost, d))
                parts = [{"name": d["name"], "price": c_cost, "id": d["id"], "fx": d.get("fx", "")}
                         for c_cost, d in list(uniq.values())[:3]]
            nxt = dict(target, price=cost, full=it["price"], missing=missing, parts=parts)

    # ---- Full inventory: a new item needs a free slot (unless it is built from something you own)
    inv, inv_full = inventory(me)
    inv_ids = {i.get("itemID") for i in inv}
    if nxt and inv_full:
        frees = lambda iid: bool(item_tree(iid) & inv_ids)
        if not frees(nxt.get("id")):
            seller = sell_candidate(inv, item_tree(nxt.get("id")) | {nxt.get("id")})
            if seller:
                nxt["sell"] = {"name": seller["name"], "id": seller["id"], "price": seller["price"]}
                nxt["parts"] = []
            else:
                alt = next((p for p in path if not p["owned"] and frees(p["id"])), None)
                nxt = dict(alt, full=ITEMS[alt["key"]]["price"], missing=max(0, alt["price"] - gold), parts=[]) if alt else None
        if nxt:
            nxt["parts"] = [p for p in nxt["parts"] if frees(p["id"])]

    # ---- Tips
    sneaky = [champ_name(c) for c in (champ_of(p) for p in enemies) if c and norm(c["n"]) in STEALTHY]
    if sneaky:
        tips.append(TN("tip.stealth", sneaky, item=ITEMS["Oracle Lens"]["name"] if "Oracle Lens" in ITEMS else "Oracle Lens"))
    if not nxt and gold >= 500 and gtime > 20 * 60:
        elx = pick({"tk": "Elixir of Iron", "mk": "Elixir of Wrath", "aa": "Elixir of Wrath", "br": "Elixir of Wrath"}.get(cls, "Elixir of Sorcery"))
        if elx:
            tips.insert(0, T("tip.elixir", item=ITEMS[elx]["name"]))
    if mana_trouble():
        tips.append(T("tip.mana"))
    if dying:
        tips.append(T("tip.dying"))
    if gold >= 75 and "Control Ward" in ITEMS and not has("Control Ward") and not inv_full:
        tips.append(T("tip.ward", item=ITEMS["Control Ward"]["name"]))
    if tc:
        s = tp.get("scores", {})
        tips.append(T("tip.threat", champ=tn, kda=f"{s.get('kills',0)}/{s.get('deaths',0)}/{s.get('assists',0)}", gold=tb["gold"]))
    if ep["antiheal"] and (mine and "H" in mine["t"] or bt == "en"):
        tips.append(TN("tip.antiheal", ep["antiheal"]))
    if len(ep["C"]) >= 3:
        tips.append(T("tip.cc"))
    if adc_info and adc_info["weak"]:
        tips.append(T("tip.adc_weak", champ=an, kda=adc_info["kda"]))
    elif adc_info and adc_info["fed"]:
        tips.append(T("tip.adc_fed", champ=an, kda=adc_info["kda"]))
    if role_src == "guess":
        tips.append(T("tip.role_guess", role=T("role." + role)))

    def row(p):
        c, b, s = champ_of(p), p["_b"], p.get("scores", {})
        return {"champ": champ_name(c) if c else p.get("championName"), "kda": f"{s.get('kills',0)}/{s.get('deaths',0)}/{s.get('assists',0)}",
                "gold": b["gold"], "items": b["items"], "label": b["label"], "me": p is me, "threat": p is tp,
                "adc": bool(an) and c is not None and champ_name(c) == an and p in allies}

    return {"status": "ok", "champ": champ_name(mine) if mine else me.get("championName"), "gold": gold,
            "role": role, "role_label": T("role." + role), "type_label": T("type." + bt), "time": int(gtime),
            "next": nxt, "inv_full": inv_full, "path": path, "tips": tips, "adc": adc_info,
            "threat": {"champ": tn, "kda": f"{tp['scores'].get('kills',0)}/{tp['scores'].get('deaths',0)}/{tp['scores'].get('assists',0)}",
                       "gold": tb["gold"]} if tp else None,
            "dead": bool(me.get("isDead")),
            "board": {"allies": [row(me)] + [row(p) for p in allies], "enemies": [row(p) for p in enemies]},
            "enemy": {"ad": round(ep["ad"] * 100)}, "version": ITEM_SOURCE["version"], "demo": bool(DEMO)}


# ---------- Demo game (--demo or --demo=Champion) ----------
def demo_game():
    def it(name):
        d = ITEMS.get(name) or {"id": 0, "name": name, "price": 0}
        return {"itemID": d["id"], "displayName": d["name"], "price": d["price"], "count": 1}

    def pl(raw, team, pos="", k=0, d=0, a=0, items=(), rid=None, spells=""):
        return {"rawChampionName": "game_character_displayname_" + raw, "championName": raw, "team": team,
                "position": pos, "riotId": rid or raw + "#DEMO", "summonerName": rid or raw,
                "summonerSpells": {"summonerSpellOne": {"rawDisplayName": spells}},
                "scores": {"kills": k, "deaths": d, "assists": a}, "items": [it(x) for x in items]}
    mine = DEMO if isinstance(DEMO, str) else "Jinx"
    c = CH.get(norm(mine)) or CH["jinx"]
    role = ROLE_KEYS.get(str(ARGS.get("--role", "")).upper()) or DEFAULT_ROLE.get(c["a"], "mid")
    pos = {"top": "TOP", "jungle": "JUNGLE", "mid": "MIDDLE", "adc": "BOTTOM", "support": "UTILITY"}[role]
    team = [("Garen", "TOP", ["Plated Steelcaps"]), ("Vi", "JUNGLE", ["Black Cleaver"]),
            ("Ahri", "MIDDLE", ["Luden's Echo", "Sorcerer's Shoes"]), ("Jinx", "BOTTOM", ["Kraken Slayer", "Berserker's Greaves"]),
            ("Seraphine", "UTILITY", ["World Atlas"])]
    team = [t for t in team if t[1] != pos]
    me = pl(c["n"].replace(" ", "").replace("'", "").replace(".", ""), "ORDER", pos, 1, 2, 4, ["Health Potion"], rid="Me#DEMO",
            spells="GeneratedTip_SummonerSpell_SummonerSmite_DisplayName" if role == "jungle" else "")
    return {"activePlayer": {"riotId": "Me#DEMO", "summonerName": "Me", "currentGold": 1340},
            "gameData": {"gameTime": 840},
            "allPlayers": [me] + [pl(n, "ORDER", p, 2, 2, 3, its) for n, p, its in team[:4]] + [
                pl("Zed", "CHAOS", "MIDDLE", 6, 1, 2, ["Youmuu's Ghostblade", "Serylda's Grudge", "Ionian Boots of Lucidity"]),
                pl("Leona", "CHAOS", "UTILITY", 0, 2, 7, ["Locket of the Iron Solari"]),
                pl("Caitlyn", "CHAOS", "BOTTOM", 2, 2, 1, ["Infinity Edge", "Berserker's Greaves"]),
                pl("Soraka", "CHAOS", "JUNGLE", 0, 1, 5, ["Moonstone Renewer"]),
                pl("Darius", "CHAOS", "TOP", 1, 2, 1, ["Chempunk Chainsword", "Plated Steelcaps"])]}


# ---------- Reading the game in a loop ----------
STATE = {"status": "waiting", "msg": ""}
_unverified = ssl.create_default_context()
_unverified.check_hostname = False
_unverified.verify_mode = ssl.CERT_NONE   # the game uses a local self-signed certificate (127.0.0.1 only)
_last_report = {"key": None}


def report(st):
    """Prints in the console what the advisor reads from your game (when it changes)."""
    if st.get("status") != "ok":
        return
    me = next((r for r in st["board"]["allies"] if r["me"]), None)
    nxt = st["next"]["name"] if st.get("next") else T("ui.build_done")
    thr = st.get("threat")
    key = (tuple(me["items"]) if me else (), nxt, thr["champ"] if thr else None, st["gold"] // 500, st["role"])
    if key == _last_report["key"]:
        return
    _last_report["key"] = key
    t = st["time"]
    print(f"[{t//60:02d}:{t%60:02d}]{' DEMO' if st.get('demo') else ''} " + T("console.line1",
          champ=st["champ"], role=st["role_label"], type=st["type_label"], gold=st["gold"],
          items=", ".join(me["items"]) if me and me["items"] else "-"))
    print("        " + T("console.line2", enemies=", ".join(r["champ"] + " " + r["kda"] for r in st["board"]["enemies"])))
    print("        " + T("console.line3", item=nxt) + (("   ·   " + T("console.danger", champ=thr["champ"])) if thr else ""))


def poll():
    global STATE
    last = {"gold": None, "time": None}
    while True:
        try:
            g = demo_game() if DEMO else get_json(LIVE_URL, ctx=_unverified, timeout=2)
            gold = g.get("activePlayer", {}).get("currentGold")
            gt = g.get("gameData", {}).get("gameTime", 0)
            if gold is not None and last["gold"] is not None and last["time"] is not None \
                    and gt >= last["time"] and gold < last["gold"] - 0.5:
                UI["purchase_at"] = time.time()          # bought something => the shop is open right now
            last.update(gold=gold, time=gt)
            STATE = advise(g)
            report(STATE)
        except Exception as e:
            if STATE.get("status") == "ok":
                print(T("console.game_over"))
            STATE = {"status": "waiting", "msg": T("ui.waiting_long")}
            last.update(gold=None, time=None)
            if "--debug" in ARGS:
                print("debug:", repr(e))
        time.sleep(0.5)


PAGE = r"""<!DOCTYPE html><html lang="%%LANG%%"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>LoL Shop Advisor</title><style>
:root{--bg:#010a13;--panel:#0a1622;--ink:#f0e6d2;--mute:#a09b8c;--gold:#c8aa6e;--line:#463714;--teal:#0ac8b9;--red:#e0574c}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 "Segoe UI",system-ui,sans-serif}
.w{max-width:1100px;margin:0 auto;padding:24px 16px}h1{font:700 28px Georgia,serif;color:var(--gold);margin:0}
h2{font:700 17px Georgia,serif;color:var(--gold);margin:0 0 10px}.sub{color:var(--mute);margin:4px 0 20px}
.big{background:linear-gradient(135deg,#0a1e2e,#010a13);border:1px solid var(--gold);border-radius:4px;padding:22px;margin-bottom:18px}
.big .lab{color:var(--gold);font-weight:700;font-size:13px;letter-spacing:.04em}.big .name{font:700 30px Georgia,serif;margin:4px 0}
.gold{color:var(--gold);font-weight:700;white-space:nowrap}.ok{color:var(--teal);font-weight:700}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:10px}
.s{background:var(--panel);border:1px solid var(--line);border-radius:4px;padding:12px}.s.sit{border-style:dashed;border-color:#0a5a5a}
.s.own{opacity:.5}.s .n{font-weight:700}.e{font-size:13px;color:var(--mute)}.s .y{font-size:13px;margin-top:6px}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:18px}@media(max-width:760px){.cols{grid-template-columns:1fr}}
.card{background:var(--panel);border:1px solid var(--line);border-radius:4px;padding:16px}ul{margin:0;padding-left:20px}li{margin:5px 0}
table{width:100%;border-collapse:collapse}td{border-top:1px solid var(--line);padding:8px 6px;vertical-align:top}td.it{font-size:14px}tr.thr td{background:#3a1520}tr.me td{background:#13233a}
.pq{margin-top:12px;padding:10px 12px;background:#010a13;border-left:3px solid var(--gold);border-radius:2px;font-size:17px}
.ic{width:56px;height:56px;vertical-align:middle;margin-right:12px;border:2px solid var(--gold);border-radius:3px}.ics{width:36px;height:36px;float:right;border:1px solid var(--gold);border-radius:2px;margin-left:6px}
.wait{font-size:20px;padding:40px 0;color:var(--mute)}.tag{display:inline-block;background:var(--red);color:#fff;border-radius:3px;padding:0 6px;font-size:12px;margin-left:6px}
</style></head><body><div class="w"><h1 id="t"></h1><p class="sub" id="sub"></p><div id="app"></div></div>
<script>
const L=%%I18N%%;
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const f=(k,o={})=>String(L[k]??k).replace(/\{(\w+)\}/g,(m,x)=>o[x]??m);
const ico=(id,c)=>id?`<img class="${c}" src="/icon/${Number(id)}.png" alt="" onerror="this.remove()">`:'';
document.getElementById('t').textContent=f('page.title');
async function tick(){let s;try{s=await (await fetch('/api/state')).json()}catch(e){s={status:'waiting',msg:f('page.closed')}}
const a=document.getElementById('app');
if(s.status!=='ok'){a.innerHTML=`<p class="wait">${esc(s.msg)}</p>`;return}
document.getElementById('sub').innerHTML=`${esc(s.champ)} · ${esc(s.role_label)} · ${esc(s.type_label)} · ${Math.floor(s.time/60)} min · <span class="gold">${s.gold} ${esc(f('ui.gold'))}</span>${s.demo?'<span class="tag">DEMO</span>':''}${s.version?' · patch '+esc(s.version):''}`;
const n=s.next;let h='';
if(n){h+=`<div class="big"><div class="lab">${esc(f('page.buy_now'))}</div><div class="name">${ico(n.id,'ic')}${esc(n.name)}</div>
<div>${n.missing?esc(f(n.full>n.price?'ui.price_missing_parts':'ui.price_missing',{price:n.price,full:n.full,missing:n.missing})):`<span class="ok">${esc(f('ui.can_buy',{price:n.price}))}</span>`}</div>
${n.act&&n.act.length?`<div class="e" style="margin-top:6px;color:var(--gold)">${esc(f('ui.active',{name:n.act[0],txt:n.act[1]}))}</div>`:''}
${n.sell?`<div class="e" style="margin-top:6px;color:var(--red)">${ico(n.sell.id,'ics')}${esc(f('ui.sell',{item:n.sell.name}))}</div>`:''}
${n.missing&&n.parts.length?`<div class="e" style="margin-top:6px">${ico(n.parts[0].id,'ics')}${esc(f(n.parts[0].fx?'ui.parts_fx':'ui.parts',{item:n.parts[0].name,price:n.parts[0].price,fx:n.parts[0].fx||''}))}</div>`:''}
<div class="pq">💡 ${esc(n.why)}</div></div>`}else h+=`<div class="big"><div class="name">${esc(f(s.inv_full?'ui.inv_full_done':'ui.build_done'))}</div></div>`;
const ad=s.adc;
if(ad)h+=`<div class="card" style="margin-bottom:18px;border-color:var(--gold)"><h2>${esc(f('page.your_adc',{champ:ad.champ}))}</h2><div>${esc(ad.kda)} · <span class="gold">${ad.gold} ${esc(f('ui.gold'))}</span> · ${esc(ad.style_label)}${ad.fed?` · <b style="color:var(--teal)">${esc(f('page.ahead'))}</b>`:''}${ad.weak?` · <b style="color:var(--red)">${esc(f('page.behind'))}</b>`:''}</div><div class="e">${ad.items.map(esc).join(' · ')||'-'}</div></div>`;
h+=`<h2>${esc(f('page.path'))}</h2><div class="grid">${s.path.map(i=>`<div class="s ${i.kind==='sit'?'sit':''} ${i.owned?'own':''}">${i.owned?`<div class="ok">✓ ${esc(f('page.owned'))}</div>`:''}${ico(i.id,'ics')}<div class="n">${esc(i.name)}</div><div class="e gold">${i.price} ${esc(f('ui.gold'))}</div><div class="y">${esc(i.why)}</div></div>`).join('')}</div>`;
const tbl=(t,rows)=>`<div class="card"><h2>${esc(t)}</h2><table>${rows.map(r=>`<tr class="${r.threat?'thr':''} ${r.me?'me':''}"><td><b>${esc(r.champ)}</b>${r.threat?'<span class="tag">!</span>':''}${r.adc?'<span class="tag" style="background:#785a28">ADC</span>':''}<div class="e">${esc(r.kda)} · <span class="gold">${r.gold} ${esc(f('ui.gold'))}</span></div><div class="e">${esc(r.label)}</div></td><td class="it">${r.items.map(esc).join(' · ')||'<span class="e">-</span>'}</td></tr>`).join('')}</table></div>`;
h+=`<div class="cols"><div class="card"><h2>${esc(f('page.tips'))}</h2><ul>${s.tips.map(t=>`<li>${esc(t)}</li>`).join('')||`<li>${esc(f('page.no_tips'))}</li>`}</ul><p class="e">${esc(f('page.enemy_dmg',{ad:s.enemy.ad,ap:100-s.enemy.ad}))}</p></div>${tbl(f('page.enemies'),s.board.enemies)}</div><div style="margin-top:18px">${tbl(f('page.team'),s.board.allies)}</div>`;
a.innerHTML=h}
tick();setInterval(tick,2000);
</script></body></html>"""


def page_html():
    keys = [k for k in TEXTS if k.startswith(("page.", "ui."))]
    data = json.dumps({k: TEXTS[k] for k in keys}, ensure_ascii=False).replace("</", "<\\/")
    return PAGE.replace("%%LANG%%", LANG).replace("%%I18N%%", data)


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/quit"):          # a new launch asks the old one to close
            self.send_response(200); self.end_headers(); self.wfile.write(b"bye")
            threading.Timer(0.3, lambda: os._exit(0)).start()
            return
        if self.path.startswith("/icon/"):
            try:
                body = icon_bytes(int(self.path.split("/")[2].split(".")[0]))
            except ValueError:
                body = None
            if not body:
                self.send_response(404); self.end_headers(); return
            ctype = "image/png"
        elif self.path.startswith("/api/state"):
            body, ctype = json.dumps(STATE).encode(), "application/json"
        else:
            body, ctype = page_html().encode(), "text/html; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


# ---------- Window over the game (top right) ----------
OVERLAY_W = 320           # width of the full panel
ALPHA = float(CONFIG.get("transparency", 0.8))   # 1 = opaque, 0.5 = very transparent
ALPHA_MINI = float(CONFIG.get("transparency_small", min(ALPHA, 0.55)))   # small in-game window (shop closed)
OFF_X, OFF_Y = CONFIG.get("position_offset", [14, 70])   # offset from the top-right corner
SHOP_THRESHOLD = 0.7      # similarity with a saved shop picture (0 to 1) that always means "shop open"
SHOP_JUMP = 0.3           # start of a game, before your first purchase (shop contents change between games):
SHOP_MIN = 0.5            # this much above the usual level with the shop closed, and never below SHOP_MIN
SHOP_EARLY = 150          # seconds of game time where that rule applies (you are at the fountain)
CAPTURE_ZONE = (0.08, 0.12, 0.72, 0.88)   # part of the game screen compared: left, top, right, bottom
UI = {"shop": False, "flash": "", "flash_until": 0.0, "sim": 0.0, "recall_until": 0.0, "purchase_at": 0.0}
RECALL_KEY = str(CONFIG.get("recall_key", "B"))[:1] or "B"   # recall key in your game
RECALL_TIME = 9           # seconds the panel stays visible while recalling
# Recall button on the HUD, as a fraction of the game window: left, right, top, bottom
RECALL_ZONE = (0.630, 0.668, 0.920, 0.972)
SIG_FILE = os.path.join(HERE, "shop_signature.json")


# ---------- Recognizing the shop on screen ----------
# A mini image (48x32) of the centre of the game screen is compared with the one saved
# when you pressed Ctrl+Alt+S with the shop open. Nothing else is stored.
GRAB_W, GRAB_H = 48, 32


def similarity(a, b, tol=40):
    if not a or not b or len(a) != len(b):
        return 0.0
    ok = n = 0
    for i in range(0, len(a), 4):
        n += 1
        if abs(a[i] - b[i]) <= tol and abs(a[i + 1] - b[i + 1]) <= tol and abs(a[i + 2] - b[i + 2]) <= tol:
            ok += 1
    return ok / n if n else 0.0


DIAG_DIR = os.path.join(HERE, "diagnostic")


def write_png(path, bgra, w=None, h=None, scale=8):
    """Saves the mini image (scaled up) as PNG, without external libraries."""
    import zlib, struct
    w, h = w or GRAB_W, h or GRAB_H
    rows = []
    for y in range(h):
        line = bytearray()
        for x in range(w):
            i = (y * w + x) * 4
            line += bytes((bgra[i + 2], bgra[i + 1], bgra[i])) * scale
        rows.append(b"\x00" + bytes(line))
    raw = b"".join(r for r in rows for _ in range(scale))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w * scale, h * scale, 8, 2, 0, 0, 0)) \
        + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def journal(line):
    try:
        os.makedirs(DIAG_DIR, exist_ok=True)
        p = os.path.join(DIAG_DIR, "journal.txt")
        if os.path.exists(p) and os.path.getsize(p) > 300_000:
            os.replace(p, p + ".old")
        with open(p, "a", encoding="utf-8") as f:
            f.write(time.strftime("%H:%M:%S ") + line + "\n")
    except Exception:
        pass


def load_sigs():
    try:
        import base64
        with open(SIG_FILE, encoding="utf-8") as f:
            return [base64.b64decode(x) for x in json.load(f)]
    except Exception:
        return []


def save_sigs(sigs):
    import base64
    with open(SIG_FILE, "w", encoding="utf-8") as f:
        json.dump([base64.b64encode(x).decode() for x in sigs[-4:]], f)


DEFAULT_SIG_FILE = os.path.join(HERE, "shop_default.json")


def load_default_sigs():
    global SIG_FILE
    keep, SIG_FILE = SIG_FILE, DEFAULT_SIG_FILE
    try:
        return load_sigs()
    finally:
        SIG_FILE = keep


class ShopLearner:
    """Learns what YOUR shop looks like, with nothing to do.

    In League you can only buy with the shop open, and your gold only goes down when you buy.
    So when the gold drops, the frames captured just before show the shop. A picture is only kept
    if it clearly differs from what was on screen a few seconds earlier (a panel opened over the game),
    and two purchases giving the same picture confirm it (starting items + potion: first minute)."""

    def __init__(self, learned, defaults):
        from collections import deque
        self.learned, self.defaults, self.pending = list(learned), list(defaults), []
        self.frames = deque(maxlen=64)              # ~16 s of mini images (t, bytes)

    def refs(self):
        return self.learned + self.defaults

    def add_frame(self, t, img):
        if img:
            self.frames.append((t, img))

    def on_purchase(self, t):
        cands = [img for ft, img in self.frames if t - 1.3 <= ft <= t - 0.4] or \
                [img for ft, img in self.frames if t - 2.0 <= ft <= t]
        if not cands:
            return None
        c = cands[len(cands) // 2]
        best = max((similarity(c, x) for x in self.refs()), default=0.0)
        if best >= SHOP_THRESHOLD:
            return "known"
        before = [img for ft, img in self.frames if t - 15 <= ft <= t - 1.5]
        if not any(similarity(c, x) < 0.5 for x in before):
            return "unsure"                         # nothing opened over the game: don't learn this one
        if best >= 0.45:                            # same shop, other contents (new game): learn it at once
            self.learned = (self.learned + [c])[-4:]
            return "learned"
        for p in self.pending:
            if similarity(c, p) >= SHOP_THRESHOLD:
                self.learned = (self.learned + [p, c])[-4:]
                self.pending = []
                return "learned"
        self.pending = (self.pending + [c])[-6:]
        return "pending"


def make_grabber():
    """Returns grab(hwnd) -> BGRA bytes of the mini image, or None outside Windows."""
    try:
        import ctypes
        from ctypes import wintypes as wt
        u, g = ctypes.windll.user32, ctypes.windll.gdi32
    except Exception:
        return None
    HD = ctypes.c_void_p
    u.GetDC.restype = HD; u.GetDC.argtypes = [HD]
    u.ReleaseDC.argtypes = [HD, HD]
    g.CreateCompatibleDC.restype = HD; g.CreateCompatibleDC.argtypes = [HD]
    g.CreateCompatibleBitmap.restype = HD; g.CreateCompatibleBitmap.argtypes = [HD, ctypes.c_int, ctypes.c_int]
    g.SelectObject.restype = HD; g.SelectObject.argtypes = [HD, HD]
    g.DeleteObject.argtypes = [HD]; g.DeleteDC.argtypes = [HD]
    g.SetStretchBltMode.argtypes = [HD, ctypes.c_int]
    g.StretchBlt.argtypes = [HD, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                             HD, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint32]
    g.GetDIBits.argtypes = [HD, HD, ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint]

    class BMI(ctypes.Structure):
        _fields_ = [("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_int32), ("biHeight", ctypes.c_int32),
                    ("biPlanes", ctypes.c_uint16), ("biBitCount", ctypes.c_uint16), ("biCompression", ctypes.c_uint32),
                    ("biSizeImage", ctypes.c_uint32), ("biXPelsPerMeter", ctypes.c_int32), ("biYPelsPerMeter", ctypes.c_int32),
                    ("biClrUsed", ctypes.c_uint32), ("biClrImportant", ctypes.c_uint32), ("colors", ctypes.c_uint32 * 4)]

    def grab(hwnd):
        r = wt.RECT()
        if not u.GetWindowRect(hwnd, ctypes.byref(r)):
            return None
        W, Hh = r.right - r.left, r.bottom - r.top
        if W < 200 or Hh < 200:
            return None
        zx0, zy0, zx1, zy1 = CAPTURE_ZONE
        x0, y0 = r.left + int(W * zx0), r.top + int(Hh * zy0)
        w, h = int(W * (zx1 - zx0)), int(Hh * (zy1 - zy0))
        sdc = u.GetDC(None)
        mdc = g.CreateCompatibleDC(sdc)
        bmp = g.CreateCompatibleBitmap(sdc, GRAB_W, GRAB_H)
        old = g.SelectObject(mdc, bmp)
        try:
            g.SetStretchBltMode(mdc, 4)   # HALFTONE: averages the pixels
            g.StretchBlt(mdc, 0, 0, GRAB_W, GRAB_H, sdc, x0, y0, w, h, 0x00CC0020)
            bi = BMI(); bi.biSize = 40; bi.biWidth = GRAB_W; bi.biHeight = -GRAB_H; bi.biPlanes = 1; bi.biBitCount = 32
            buf = ctypes.create_string_buffer(GRAB_W * GRAB_H * 4)
            got = g.GetDIBits(mdc, bmp, 0, GRAB_H, buf, ctypes.byref(bi), 0)
            return bytes(buf) if got else None
        finally:
            g.SelectObject(mdc, old); g.DeleteObject(bmp); g.DeleteDC(mdc); u.ReleaseDC(None, sdc)
    return grab


def overlay():
    import tkinter as tk, base64
    BG, LINE, GOLD, GOLD2, INK, MUTE, TEAL, RED = "#010a13", "#785a28", "#c8aa6e", "#f0e6d2", "#e8e2d0", "#8c8a80", "#0ac8b9", "#e0574c"
    F = "Segoe UI"
    try:
        import ctypes as _c
        try:
            _c.windll.shcore.SetProcessDpiAwareness(2)     # real coordinates, per monitor
        except Exception:
            _c.windll.user32.SetProcessDPIAware()
    except Exception:
        pass
    root = tk.Tk()
    SC = max(1.0, root.winfo_fpixels("1i") / 96)          # Windows scaling (125%, 150%…)
    OW, OX, OY = int(OVERLAY_W * SC), int(OFF_X * SC), int(OFF_Y * SC)
    root.title("LoL Shop Advisor")
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    try:
        root.attributes("-alpha", ALPHA)
    except tk.TclError:
        pass
    root.configure(bg=BG)
    PX, PT, PB = int(15 * SC), int(15 * SC), int(12 * SC)       # inner margins (bigger on top: the gem)
    cv = tk.Canvas(root, bg=BG, highlightthickness=0, bd=0)
    cv.pack(fill="both", expand=True)
    box = tk.Frame(cv, bg=BG)
    box_id = cv.create_window(PX, PT, window=box, anchor="nw")

    def mix(c1, c2, t):
        a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
        b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
        return "#%02x%02x%02x" % tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))

    def diamond(c, x, y, r, fill, outline=""):
        return c.create_polygon(x, y - r, x + r, y, x, y + r, x - r, y, fill=fill, outline=outline, tags="orn")

    def draw_frame(w, h, big, alert=True, glow=0):
        """LoL-style frame: double border, ornate corners, hextech gem."""
        cv.delete("orn")
        k = SC
        cv.create_rectangle(0, 0, w - 1, h - 1, outline="#3c2d12", tags="orn")                       # dark outer border
        cv.create_rectangle(int(4 * k), int(4 * k), w - 1 - int(4 * k), h - 1 - int(4 * k), outline="#1e2328", tags="orn")
        L_ = int((18 if big else 10) * k)
        for (x, y, dx, dy) in ((0, 0, 1, 1), (w - 1, 0, -1, 1), (0, h - 1, 1, -1), (w - 1, h - 1, -1, -1)):
            cv.create_line(x, y + dy * L_, x, y, x + dx * L_, y, fill=GOLD, width=max(2, int(2 * k)), tags="orn")
            diamond(cv, x + dx * int(5 * k), y + dy * int(5 * k), max(2, int(2 * k)), GOLD)            # golden rivet
        if big:
            cx, gem = w / 2, int(6 * k)
            for i in range(24):                                   # golden line fading on both sides
                t = i / 24
                col = mix(GOLD, BG, t)
                a, b = cx + gem + int(4 * k) + i * int(3 * k), cx + gem + int(4 * k) + (i + 1) * int(3 * k)
                cv.create_line(a, int(6 * k), b, int(6 * k), fill=col, tags="orn")
                cv.create_line(2 * cx - a, int(6 * k), 2 * cx - b, int(6 * k), fill=col, tags="orn")
            diamond(cv, cx, int(6 * k), gem + 1, "#010a13", GOLD)    # setting
            diamond(cv, cx, int(6 * k), gem - int(2 * k), TEAL)     # hextech gem
            diamond(cv, cx - int(1 * k), int(5 * k), max(1, int(1.5 * k)), "#a0fff6")   # highlight
            diamond(cv, cx, h - 1 - int(4 * k), max(2, int(3 * k)), BG, GOLD)          # small diamond at the bottom
        else:
            diamond(cv, int(4 * k), h / 2, max(2, int(3 * k)), RED if alert else GOLD, "#5a1a16" if alert else "#785a28")   # gem on the left (red = alert)
        if glow:
            for i, t in enumerate((0, 0.35, 0.65)):
                cv.create_rectangle(i, i, w - 1 - i, h - 1 - i, outline=mix(TEAL, BG, t if glow == 1 else 0.6 + t / 3), tags="orn")
        cv.tag_lower("orn")

    full = tk.Frame(box, bg=BG)
    top = tk.Frame(full, bg=BG); top.pack(fill="x")
    icon_border = tk.Frame(top, bg=GOLD, padx=1, pady=1)
    icon_gap = tk.Frame(icon_border, bg="#010a13", padx=1, pady=1); icon_gap.pack()
    icon_in = tk.Frame(icon_gap, bg="#785a28", padx=1, pady=1); icon_in.pack()
    icon = tk.Label(icon_in, bg=BG, bd=0); icon.pack()
    info = tk.Frame(top, bg=BG); info.pack(side="left", fill="x", expand=True)
    L = lambda parent, **k: tk.Label(parent, bg=BG, anchor="w", justify="left", bd=0, **k)
    head = L(info, fg=GOLD, font=(F, 7, "bold"))
    head_txt = lambda t: "◆  " + t
    name = L(info, fg=GOLD2, font=(F, 12, "bold"), wraplength=OW - 2 * PX - int(60 * SC))
    fx = L(info, fg=TEAL, font=(F, 8), wraplength=OW - 2 * PX - int(60 * SC))
    money = L(info, fg=GOLD, font=(F, 9))
    for w in (head, name, fx, money):
        w.pack(fill="x")
    sep = tk.Canvas(full, bg=BG, height=int(9 * SC), highlightthickness=0, bd=0)

    def draw_sep(e=None):
        sep.delete("all")
        w, y, cx = sep.winfo_width(), int(4 * SC), sep.winfo_width() / 2
        n = 30
        for i in range(n):                       # line fading towards the edges
            col = mix("#785a28", BG, i / n)
            a, b = cx + int(6 * SC) + i * (cx - int(6 * SC)) / n, cx + int(6 * SC) + (i + 1) * (cx - int(6 * SC)) / n
            sep.create_line(a, y, b, y, fill=col)
            sep.create_line(2 * cx - a, y, 2 * cx - b, y, fill=col)
        diamond(sep, cx, y, int(3 * SC), BG, GOLD)
        diamond(sep, cx, y, max(1, int(1 * SC)), GOLD)
    sep.bind("<Configure>", draw_sep)
    wl = OW - 2 * PX - int(4 * SC)
    why = L(full, fg=INK, font=(F, 9), wraplength=wl)
    parts_row = tk.Frame(full, bg=BG)
    pico_b = tk.Frame(parts_row, bg="#785a28", padx=1, pady=1)
    pico = tk.Label(pico_b, bg=BG, bd=0); pico.pack()
    parts = L(parts_row, fg=MUTE, font=(F, 8), wraplength=wl - int(34 * SC))
    parts.pack(side="left", fill="x", expand=True)
    holder = {parts: parts_row}
    act = L(full, fg=GOLD, font=(F, 8), wraplength=wl)
    after = L(full, fg=MUTE, font=(F, 8), wraplength=wl)
    lower = (why, act, parts, after)
    warn = L(box, fg=RED, font=(F, 9, "bold"), padx=int(4 * SC), pady=0)     # always visible
    # Always visible too (shop closed): next item, icon + name + gold still needed
    mini = tk.Frame(box, bg=BG)
    mini_b = tk.Frame(mini, bg="#785a28", padx=1, pady=1)
    mini_ico = tk.Label(mini_b, bg=BG, bd=0); mini_ico.pack()
    mini_name = L(mini, fg=GOLD2, font=(F, 9, "bold")); mini_name.pack(side="left")
    mini_gold = L(mini, fg=GOLD, font=(F, 9)); mini_gold.pack(side="left", padx=(int(8 * SC), 0))

    photos, pending = {}, set()

    def icon_for(item_id, small=False):
        if not item_id:
            return ""
        key = (item_id, small)
        if key in photos:
            return photos[key]
        if ICONS.get(item_id):
            img = ""
            if True:
                try:
                    base = tk.PhotoImage(data=base64.b64encode(ICONS[item_id]).decode())   # 64 px
                    if small:
                        img = base.subsample(2) if SC >= 1.4 else base.subsample(3)        # ~22-32 px
                    else:
                        img = base.zoom(3).subsample(4) if SC >= 1.4 else base.subsample(2)  # ~32-48 px
                except tk.TclError:
                    img = ""
            photos[key] = img
            return img
        if item_id not in pending:
            pending.add(item_id)
            def load(i=item_id):
                icon_bytes(i)
                pending.discard(i)                  # failed? it is asked again on the next refresh
            threading.Thread(target=load, daemon=True).start()
        return ""

    def set_lower(pairs):
        sep.pack_forget()
        for w in lower:
            holder.get(w, w).pack_forget()
        pairs = [p for p in pairs if p[1]]
        if pairs:
            sep.pack(fill="x", pady=(7, 5))
        for w, text, pad in pairs:
            w.config(text=text)
            holder.get(w, w).pack(fill="x", pady=pad)

    def set_pico(item_id):
        img = icon_for(item_id, small=True) if item_id else ""
        if img:
            pico.config(image=img)
            pico_b.pack(side="left", anchor="n", padx=(0, int(7 * SC)), pady=(int(2 * SC), 0), before=parts)
        else:
            pico_b.pack_forget()
        return None

    def set_icon(img):
        if img:
            icon.config(image=img)
            icon_border.pack(side="left", padx=(0, 9), before=info)
        else:
            icon_border.pack_forget()

    # --- Windows: click-through, no focus stealing, rounded corners ---
    win = {"u": None}
    try:
        import ctypes, ctypes.wintypes as wt
        win["u"] = ctypes.windll.user32
    except Exception:
        pass

    def win_tweaks():
        u = win["u"]
        if not u:
            return
        try:
            hwnd = u.GetParent(root.winfo_id()) or root.winfo_id()
            u.SetWindowLongW(hwnd, -20, u.GetWindowLongW(hwnd, -20) | 0x80000 | 0x20 | 0x80 | 0x08000000)
            pref = ctypes.c_int(2)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(pref), ctypes.sizeof(pref))
        except Exception:
            pass

    def league_hwnd():
        u = win["u"]
        return u.FindWindowW(None, "League of Legends (TM) Client") if u else 0

    grab = make_grabber()
    learner = ShopLearner(load_sigs(), load_default_sigs())
    from collections import deque
    det = {"votes": 0, "combo": False, "purchase_seen": 0.0, "closed": deque(maxlen=360), "gt": -1, "fresh": True}

    def key_down(vk):
        return bool(win["u"].GetAsyncKeyState(vk) & 0x8000)

    def watch_keys():
        u = win["u"]
        if u:
            try:
                prev = det.setdefault("prev", {})
                down = lambda vk: bool(u.GetAsyncKeyState(vk) & 0x8000)

                def tapped(vk):           # true once per key press
                    st = u.GetAsyncKeyState(vk)
                    cur = bool(st & 0x8000)
                    edge = (cur and not prev.get(vk, False)) or (bool(st & 1) and not cur)
                    prev[vk] = cur
                    return edge
                ctrl = down(0x11) or down(0xA2) or down(0xA3)
                alt = down(0x12) or down(0xA4) or down(0xA5)
                s_tap, f8_tap = tapped(ord("S")), tapped(0x77)
                # Ctrl+Alt+S (handy on laptops) or Ctrl+F8
                combo = ctrl and ((alt and s_tap) or f8_tap)
                if combo:
                    det["save"] = True

                # --- Recall: B key or click on the recall button ---
                h = league_hwnd()
                focus = h and u.GetForegroundWindow() == h
                if tapped(0x0D):
                    det["chat"] = not det.get("chat", False)      # Enter opens / sends the chat
                if tapped(0x1B):
                    det["chat"] = False
                if focus and not det.get("chat"):
                    if tapped(ord(RECALL_KEY.upper())) and not ctrl and not alt:
                        UI["recall_until"] = time.time() + RECALL_TIME
                        journal("recall (key)")
                    if tapped(0x01):
                        pt, r = wt.POINT(), wt.RECT()
                        u.GetCursorPos(ctypes.byref(pt)); u.GetWindowRect(h, ctypes.byref(r))
                        fx = (pt.x - r.left) / max(1, r.right - r.left)
                        fy = (pt.y - r.top) / max(1, r.bottom - r.top)
                        x0, x1, y0, y1 = RECALL_ZONE
                        if x0 <= fx <= x1 and y0 <= fy <= y1:
                            UI["recall_until"] = time.time() + RECALL_TIME
                            journal(f"recall (click) {fx:.3f},{fy:.3f}")
                        elif fx > 0.5 and fy > 0.85:
                            journal(f"HUD click {fx:.3f},{fy:.3f}")   # to tune the button zone
                    # moving (right click) or casting a spell cancels the recall
                    cancel = [tapped(0x02)] + [tapped(ord(k)) for k in "QWERDF"]   # read all keys to stay in sync
                    if UI["recall_until"] > time.time() and any(cancel):
                        UI["recall_until"] = 0.0
                else:
                    for vk in [ord(RECALL_KEY.upper()), 0x01, 0x02] + [ord(k) for k in "QWERDF"]:
                        tapped(vk)          # ignore key presses made outside the game
            except Exception:
                pass
        root.after(30, watch_keys)

    def detect():
        u = win["u"]
        if u and grab:
            try:
                h = league_hwnd()
                if det.get("save"):
                    det["save"] = False
                    img = grab(h) if h else None
                    if img:
                        learner.learned = (learner.learned + [img])[-4:]; save_sigs(learner.learned)
                        write_png(os.path.join(DIAG_DIR, f"shop_saved_{len(learner.learned)}.png"), img)
                        journal(f"Ctrl+Alt+S: shop saved ({len(learner.learned)}/4)")
                        UI["flash"], UI["flash_until"] = T("ui.shop_saved", n=len(learner.learned)), time.time() + 4
                    else:
                        journal("Ctrl+Alt+S: game window not found")
                        UI["flash"], UI["flash_until"] = T("ui.shop_need_game"), time.time() + 5
                if h:
                    img = grab(h)
                    now = time.time()
                    learner.add_frame(now, img)
                    if UI["purchase_at"] > det["purchase_seen"] and now - UI["purchase_at"] >= 0.1:
                        det["purchase_seen"] = UI["purchase_at"]
                        res = learner.on_purchase(UI["purchase_at"])
                        journal(f"purchase -> {res}")
                        if res in ("learned", "known"):
                            det["fresh"] = False            # this game's shop is known now
                        if res == "learned":
                            save_sigs(learner.learned)
                            if not learner.defaults or not det.get("told"):
                                UI["flash"], UI["flash_until"] = T("ui.shop_learned"), now + 4
                                det["told"] = True
                            write_png(os.path.join(DIAG_DIR, "shop_learned.png"), learner.learned[-1])
                    refs = learner.refs()
                    sim = max(similarity(img, x) for x in refs) if (img and refs) else 0.0
                    UI["sim"] = sim
                    if refs:
                        if not UI["shop"]:
                            det["closed"].append(sim)       # usual level with the shop closed (last ~90 s)
                        lows = sorted(det["closed"])
                        base = lows[len(lows) // 4] if len(lows) >= 20 else 0.25
                        gt = STATE.get("time", -1) if STATE.get("status") == "ok" else -1
                        if gt < 0 or gt < det["gt"] - 5:
                            det["fresh"] = True             # no game, or a new game started
                        det["gt"] = gt
                        early = det["fresh"] and 0 <= gt < SHOP_EARLY
                        want = sim >= SHOP_THRESHOLD or (early and sim >= SHOP_MIN and sim - base >= SHOP_JUMP)
                        det["votes"] = det["votes"] + 1 if want != UI["shop"] else 0
                        if det["votes"] >= 2:
                            UI["shop"], det["votes"] = want, 0
                    det["n"] = det.get("n", 0) + 1
                    if det["n"] % 4 == 0:      # once per second
                        journal(f"similarity {sim:.2f}  base {base if refs else 0:.2f}  shop={'YES' if UI['shop'] else 'no'}  learned={len(learner.learned)}")
                    if img and det["n"] % 8 == 0:
                        write_png(os.path.join(DIAG_DIR, "capture_actuelle.png"), img)
                else:
                    UI["shop"] = False
            except Exception as e:
                journal("detection error: " + repr(e))
        root.after(250, detect)

    def place(width, height):
        x = y = None
        try:
            u = win["u"]
            h = league_hwnd()
            if h:
                r = wt.RECT(); u.GetWindowRect(h, ctypes.byref(r))
                x, y = r.right - width - OX, r.top + OY
            else:
                x, y = u.GetSystemMetrics(76) + u.GetSystemMetrics(78) - width - OX, OY
        except Exception:
            x, y = root.winfo_screenwidth() - width - OX, OY
        root.geometry(f"{width}x{height}+{x}+{y}")

    visible = {"on": True}
    frame_key = {"k": None}
    alpha_now = {"a": ALPHA}
    ready = {"id": None, "short": False, "until": 0.0}   # glow when you can finally afford the item

    def refresh():
        s = STATE
        ok = s.get("status") == "ok"
        n = s.get("next") if ok else None
        thr = s.get("threat") if ok else None
        danger = T("ui.danger", champ=thr["champ"], kda=thr["kda"], gold=thr["gold"]) if thr else ""
        if danger and s.get("demo"):
            danger = T("ui.demo_prefix") + danger
        shop = UI["shop"] or time.time() < UI["recall_until"] or "--shop" in ARGS
        if time.time() < UI["flash_until"]:
            danger = UI["flash"]

        if shop:
            if not ok:
                set_icon("")
                fx.config(text="")
                head.config(text=head_txt(T("ui.app_title")))
                name.config(text=T("ui.waiting"))
                money.config(text="")
                set_lower([])
            else:
                head.config(text=head_txt(T("ui.buy_header", gold=s["gold"]) + ("   ·   DEMO" if s.get("demo") else "")))
                if not n:
                    set_icon(""); fx.config(text=""); name.config(text=T("ui.inv_full_done" if s.get("inv_full") else "ui.build_done")); money.config(text="")
                else:
                    set_icon(icon_for(n.get("id")))
                    name.config(text=n["name"])
                    fx.config(text=n.get("fx", ""))
                    if n["missing"]:
                        money.config(text=T("ui.price_missing_parts" if n.get("full", 0) > n["price"] else "ui.price_missing",
                                             price=n["price"], full=n.get("full", 0), missing=n["missing"]), fg=GOLD)
                    else:
                        money.config(text="✓ " + T("ui.can_buy", price=n["price"]), fg=TEAL)
                parts.config(fg=RED if n and n.get("sell") else MUTE)
                set_lower([
                    (why, ("💡 " + n["why"]) if n else "", (0, 4)),
                    (act, T("ui.active", name=n["act"][0], txt=n["act"][1]) if n and n.get("act") else "", (0, 4)),
                    (set_pico(n["sell"]["id"]) or parts, T("ui.sell", item=n["sell"]["name"]), (0, 2)) if n and n.get("sell") else
                    (set_pico(n["parts"][0].get("id") if n and n["missing"] and n["parts"] else None) or parts, T("ui.parts_fx" if n["parts"][0].get("fx") else "ui.parts", item=n["parts"][0]["name"], price=n["parts"][0]["price"], fx=n["parts"][0].get("fx", "")) if n and n["missing"] and n["parts"] else "", (0, 2)),
                ])
            full.pack(fill="x", before=warn if warn.winfo_manager() else None)
        else:
            full.pack_forget()

        if danger:
            warn.config(text=danger, wraplength=(OW - 2 * PX) if shop else int(420 * SC))
            warn.config(padx=0 if shop else int(4 * SC))
            warn.pack(fill="x", pady=(int(6 * SC), 0) if shop else 0)
        else:
            warn.pack_forget()

        mini_on = bool(n) and not shop             # shop open: the full panel already shows the item
        now = time.time()
        if not n or shop:
            ready["until"] = 0.0
        elif n["missing"] == 0 and ready["short"] and ready["id"] == n.get("id"):
            ready["until"] = now + 8                   # just reached the price: glow for 8 s
        ready["id"], ready["short"] = (n.get("id"), n["missing"] > 0) if n else (None, False)
        glowing = mini_on and n["missing"] == 0 and now < ready["until"]
        glow = (1 + int(now * 2) % 2) if glowing else 0     # 1 = bright, 2 = dim
        if mini_on:
            img = icon_for(n.get("id"), small=True)
            if img:
                mini_ico.config(image=img)
                mini_b.pack(side="left", padx=(int(4 * SC), int(7 * SC)), before=mini_name)
            else:
                mini_b.pack_forget()
            mini_name.config(text=n["name"])
            if n["missing"]:
                mini_gold.config(text=T("ui.mini_missing", missing=n["missing"]), fg=GOLD)
            else:
                mini_gold.config(text=T("ui.mini_recall" if glowing else "ui.mini_ready"), fg=TEAL)
            mini.pack(fill="x", pady=(int(5 * SC) if danger else 0, 0))
        else:
            mini.pack_forget()

        show = shop or bool(danger) or mini_on
        a = max(ALPHA, 0.9) if glowing else ALPHA if shop else ALPHA_MINI          # more discreet while playing
        if a != alpha_now["a"]:
            alpha_now["a"] = a
            try:
                root.attributes("-alpha", a)
            except tk.TclError:
                pass
        if show and not visible["on"]:
            root.deiconify(); visible["on"] = True; root.after(50, win_tweaks)
        elif not show and visible["on"]:
            root.withdraw(); visible["on"] = False
        if show:
            root.update_idletasks()
            w = OW if shop else box.winfo_reqwidth() + 2 * PX
            cv.itemconfig(box_id, width=w - 2 * PX)
            root.update_idletasks()
            h = box.winfo_reqheight() + (PT + PB if shop else 2 * int(9 * SC))
            cv.coords(box_id, PX, PT if shop else int(9 * SC))
            cv.config(width=w, height=h)
            if (w, h, shop, bool(danger), glow) != frame_key["k"]:
                frame_key["k"] = (w, h, shop, bool(danger), glow)
                draw_frame(w, h, shop, bool(danger), glow)
            place(w, h)
        root.after(250 if glow else 300 if shop else 700, refresh)

    root.after(150, win_tweaks)
    watch_keys()
    detect()
    refresh()
    root.mainloop()


# ---------- Shortcut with an icon (Windows) ----------
def ensure_icon():
    """icon.ico did not exist before 1.8.0: an older version that updates itself skips it."""
    dst = os.path.join(HERE, "icon.ico")
    if DEMO or "--no-update" in ARGS or not CONFIG.get("auto_update", True) or os.path.exists(dst):
        return
    try:
        data = fetch_raw("icon.ico")
        with open(dst, "wb") as out:
            out.write(data)
    except Exception:
        pass


def make_shortcut():
    """A .bat file cannot have its own icon: creates a shortcut to Start.bat that has one."""
    lnk, ico = os.path.join(HERE, "LoL Shop Advisor.lnk"), os.path.join(HERE, "icon.ico")
    if not os.path.exists(ico):
        return
    try:
        if os.path.exists(lnk):
            with open(lnk, "rb") as f:
                if ico.encode("utf-16-le") in f.read():
                    return                            # already there, and the folder has not moved
        import subprocess
        ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:LSA_LNK);"
              "$s.TargetPath=$env:LSA_BAT;$s.WorkingDirectory=$env:LSA_DIR;$s.IconLocation=$env:LSA_ICO+',0';$s.Save()")
        env = dict(os.environ, LSA_LNK=lnk, LSA_BAT=os.path.join(HERE, "Start.bat"), LSA_DIR=HERE, LSA_ICO=ico)
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], env=env, timeout=20,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except Exception:
        pass
    print("LoL Shop Advisor v" + VERSION)
    self_update()
    if os.name == "nt":
        ensure_icon()
        make_shortcut()
    load_data()
    load_builds()
    threading.Thread(target=poll, daemon=True).start()
    srv = None
    for attempt in range(6):
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
            break
        except OSError:
            if attempt == 0:
                print(T("console.old_running"))
                try:
                    urllib.request.urlopen(f"http://127.0.0.1:{PORT}/quit", timeout=2).read()
                except Exception:
                    pass
            time.sleep(1)
    if srv:
        threading.Thread(target=srv.serve_forever, daemon=True).start()
    else:
        print(T("console.cant_close"))
    url = f"http://localhost:{PORT}"
    print("=" * 60)
    print("  " + (T("console.mode_demo") if DEMO else T("console.mode_real")))
    print("=" * 60)
    print(T("console.started", url=url, lang=LANG))
    print(T("console.keep_open"))
    if "--browser" in ARGS:
        webbrowser.open(url)
    if "--no-overlay" in ARGS:
        threading.Event().wait()
    try:
        overlay()
    except Exception as e:
        print(T("console.no_overlay", err=e, url=url))
        webbrowser.open(url)
        threading.Event().wait()
