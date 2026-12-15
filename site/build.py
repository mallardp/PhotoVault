"""Build the download site (GitHub Pages) into docs/: English at /, French at /fr/.

    python site/build.py --url https://<github-user>.github.io/PhotoVault

Sources: site/page.html (template), site/site.css and the texts below. Generated: the two pages, sitemap.xml,
robots.txt, llms.txt, social preview images and icons. Photos: docs/assets/photos/*.webp (source files, kept as they are).
Run it again after changing a text or the version (photovault/__init__.py), then commit docs/.
"""
from __future__ import annotations

import argparse
import html
import json
import random
import re
import shutil
from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
OUT = ROOT / "docs"
DEFAULT_URL = "https://USERNAME.github.io/PhotoVault"
PLATFORM_TOOLS = "https://developer.android.com/tools/releases/platform-tools"

# ------------------------------------------------------------------ texts

T = {
    "en": {
        "lang": "en", "locale": "en_US", "locale_alt": "fr_FR", "name": "English",
        "title": "PhotoVault – Free photo organizer for Windows: sort photos by year, country and city",
        "desc": "Free Windows app that sorts thousands of phone photos into Year / Country / City folders. "
                "Offline and private, with a preview, duplicate detection and undo.",
        "og_title": "PhotoVault – Thousands of photos. Finally in place.",
        "subcat": "Photo organizer",
        "nav_how": "How it works", "nav_faq": "Questions", "nav_dl": "Download",
        "eyebrow": "Free photo organizer for Windows",
        "h1": "Thousands of photos.<br><em class=\"grad\">Finally in place.</em>",
        "sub": "Year, country, city — sorted automatically, right on your PC.",
        "cta": "Download for Windows",
        "meta": "Free · Windows 10 &amp; 11 · Version {v}",
        "ba_h2": "From camera-roll chaos<br>to a vault you’ll love.",
        "ba_lead": "Drag the slider.",
        "ba_before": "Before", "ba_before_sub": "DCIM/Camera · 12,847 files",
        "ba_after": "After", "ba_after_sub": "Your vault",
        "ba_aria": "Drag to compare before and after",
        "stats": [("0", "duplicates. Already imported? Skipped."), ("100%", "offline. Nothing leaves your PC."),
                  ("1 click", "to undo any import."), ("Free", "No account. No subscription.")],
        "places_h2": "Every trip finds its folder.",
        "places_lead": "Each photo’s GPS position becomes Country › City. Automatically, offline.",
        "countries": {"china": "China", "france": "France", "norway": "Norway", "usa": "USA", "taiwan": "Taiwan"},
        "photos": "photos",
        "sim_h2": "Twelve shots of the same sunset?",
        "sim_lead": "Keep the best. The others are set aside, never deleted.",
        "sim_best": "★ Best", "sim_aside": "Set aside",
        "priv_h2": "Your photos never leave <br>your PC.",
        "pills": ["No account", "No cloud", "No upload"],
        "dl_h2": "Your vault is one click away.",
        "dl_lead": "One small installer. Ready in a minute.",
        "steps": [("Download", "No admin rights needed."),
                  ("Run anyway", "Windows hesitates? <i>More info</i> › <i>Run anyway</i>."),
                  ("Sort", "Pick your phone or a folder. Preview. Apply.")],
        "dl_note": "PhotoVault is made by an independent developer and isn’t signed with a paid certificate, "
                   "hence the Windows warning. Its code is public on <a href=\"{repo}\">GitHub</a>.",
        "dl_phone": "Importing straight from an Android phone uses Google’s free "
                    f"<a href=\"{PLATFORM_TOOLS}\">Platform-Tools</a>.",
        "faq_h2": "Questions",
        "faq": [
            ("What is PhotoVault?",
             "PhotoVault is a free Windows app that sorts the photos and videos from an Android phone, a folder, an SD card "
             "or a drive into Year / Country / Region / City folders, using the date and GPS position stored in each file."),
            ("Are my photos uploaded anywhere?",
             "No. PhotoVault runs entirely on your PC, without an account. Places are found offline; an optional, more precise "
             "online lookup (OpenStreetMap) sends only GPS coordinates, never photos."),
            ("Will it delete or change my originals?",
             "No. Importing copies your photos and leaves the phone or folder untouched. Duplicates are skipped, similar photos "
             "are only set aside, and every import can be undone."),
            ("Which phones and formats are supported?",
             "Any Android phone (Android 8 or later) over USB, plus any folder, SD card or drive, including iPhone photos "
             "copied to the PC. Formats: JPG, HEIC, PNG, WEBP, DNG, GIF, MP4, MOV and 3GP."),
            ("What about WhatsApp images and screenshots?",
             "They get their own Media and Screenshots folders inside each year, named by date and app, so they never mix "
             "with your camera photos."),
            ("Is PhotoVault really free?",
             "Yes: free, with no account, no subscription and no ads. It runs on Windows 10 and 11 (64-bit), in English and French."),
        ],
        "features": ["Sorts photos and videos into Year / Country / Region / City folders",
                     "Imports from Android phones over USB, folders, SD cards and drives",
                     "Offline place names from GPS", "Preview before anything is copied",
                     "Skips photos already in the vault and exact duplicates",
                     "Groups similar photos to keep the best one", "Separate folders for app images and screenshots",
                     "Copies phone albums and starred photos to Favorites", "Full undo"],
        "foot_tag": "Thousands of photos. Finally in place.",
        "foot_versions": "All versions",
        "credits": "Place names © <a href=\"https://www.geonames.org/\">GeoNames</a> (CC BY 4.0) and "
                   "© <a href=\"https://www.openstreetmap.org/copyright\">OpenStreetMap</a> contributors.",
        "og_lines": ("Thousands of photos.", "Finally in place."),
        "og_small": "PhotoVault · Free for Windows",
    },
    "fr": {
        "lang": "fr", "locale": "fr_FR", "locale_alt": "en_US", "name": "Français",
        "title": "PhotoVault – Organiseur de photos gratuit pour Windows : classez vos photos par année, pays et ville",
        "desc": "Application Windows gratuite qui range des milliers de photos de téléphone en dossiers Année / Pays / Ville. "
                "Hors ligne et privée, avec aperçu, détection des doublons et annulation.",
        "og_title": "PhotoVault – Des milliers de photos. Enfin rangées.",
        "subcat": "Organiseur de photos",
        "nav_how": "Comment ça marche", "nav_faq": "Questions", "nav_dl": "Télécharger",
        "eyebrow": "Organiseur de photos gratuit pour Windows",
        "h1": "Des milliers de photos.<br><em class=\"grad\">Enfin rangées.</em>",
        "sub": "Année, pays, ville : tout se range tout seul, sur votre PC.",
        "cta": "Télécharger pour Windows",
        "meta": "Gratuit · Windows 10 et 11 · Version {v}",
        "ba_h2": "Du chaos de la pellicule<br>à une photothèque qu’on aime parcourir.",
        "ba_lead": "Faites glisser le curseur.",
        "ba_before": "Avant", "ba_before_sub": "DCIM/Camera · 12 847 fichiers",
        "ba_after": "Après", "ba_after_sub": "Votre photothèque",
        "ba_aria": "Faites glisser pour comparer avant et après",
        "stats": [("0", "doublon. Déjà importée ? Ignorée."), ("100 %", "hors ligne. Rien ne quitte votre PC."),
                  ("1 clic", "pour annuler un import."), ("Gratuit", "Sans compte. Sans abonnement.")],
        "places_h2": "Chaque voyage trouve son dossier.",
        "places_lead": "La position GPS de chaque photo devient Pays › Ville. Automatiquement, hors ligne.",
        "countries": {"china": "Chine", "france": "France", "norway": "Norvège", "usa": "États-Unis", "taiwan": "Taïwan"},
        "photos": "photos",
        "sim_h2": "Douze photos du même coucher de soleil ?",
        "sim_lead": "Gardez la plus belle. Les autres sont mises de côté, jamais supprimées.",
        "sim_best": "★ La meilleure", "sim_aside": "Mise de côté",
        "priv_h2": "Vos photos ne quittent <br>jamais votre PC.",
        "pills": ["Pas de compte", "Pas de cloud", "Aucun envoi"],
        "dl_h2": "Votre photothèque est à un clic.",
        "dl_lead": "Un petit installateur. Prêt en une minute.",
        "steps": [("Téléchargez", "Sans droits administrateur."),
                  ("Exécutez", "Windows hésite ? <i>Informations complémentaires</i> › <i>Exécuter quand même</i>."),
                  ("Rangez", "Choisissez votre téléphone ou un dossier. Aperçu. Appliquer.")],
        "dl_note": "PhotoVault est créée par un développeur indépendant et n’est pas signée par un certificat payant : "
                   "d’où l’avertissement de Windows. Son code est public sur <a href=\"{repo}\">GitHub</a>.",
        "dl_phone": "L’import direct depuis un téléphone Android utilise les "
                    f"<a href=\"{PLATFORM_TOOLS}\">Platform-Tools</a> gratuits de Google.",
        "faq_h2": "Questions",
        "faq": [
            ("Qu’est-ce que PhotoVault ?",
             "PhotoVault est une application Windows gratuite qui range les photos et vidéos d’un téléphone Android, d’un "
             "dossier, d’une carte SD ou d’un disque en dossiers Année / Pays / Région / Ville, grâce à la date et à la "
             "position GPS enregistrées dans chaque fichier."),
            ("Mes photos sont-elles envoyées quelque part ?",
             "Non. PhotoVault fonctionne entièrement sur votre PC, sans compte. Les lieux sont trouvés hors ligne ; une "
             "recherche en ligne facultative, plus précise (OpenStreetMap), n’envoie que des coordonnées GPS, jamais de photos."),
            ("Mes originaux sont-ils supprimés ou modifiés ?",
             "Non. L’import copie vos photos et laisse le téléphone ou le dossier intact. Les doublons sont ignorés, les photos "
             "similaires seulement mises de côté, et chaque import peut être annulé."),
            ("Quels téléphones et formats ?",
             "Tout téléphone Android (Android 8 ou plus récent) en USB, ainsi que n’importe quel dossier, carte SD ou disque, "
             "y compris des photos d’iPhone copiées sur le PC. Formats : JPG, HEIC, PNG, WEBP, DNG, GIF, MP4, MOV et 3GP."),
            ("Et les images WhatsApp, les captures d’écran ?",
             "Elles ont leurs propres dossiers Media et Screenshots dans chaque année, nommées par date et par appli : elles "
             "ne se mélangent jamais à vos photos."),
            ("PhotoVault est-elle vraiment gratuite ?",
             "Oui : gratuite, sans compte, sans abonnement et sans publicité. Elle fonctionne sous Windows 10 et 11 (64 bits), "
             "en français et en anglais."),
        ],
        "features": ["Range photos et vidéos en dossiers Année / Pays / Région / Ville",
                     "Importe depuis un téléphone Android en USB, un dossier, une carte SD ou un disque",
                     "Noms de lieux hors ligne à partir du GPS", "Aperçu avant toute copie",
                     "Ignore les photos déjà dans la photothèque et les doublons exacts",
                     "Regroupe les photos similaires pour garder la meilleure",
                     "Dossiers à part pour les images d’applis et les captures d’écran",
                     "Copie les albums du téléphone et les photos étoilées dans Favorites", "Annulation complète"],
        "foot_tag": "Des milliers de photos. Enfin rangées.",
        "foot_versions": "Toutes les versions",
        "credits": "Noms de lieux © <a href=\"https://www.geonames.org/\">GeoNames</a> (CC BY 4.0) et "
                   "© contributeurs <a href=\"https://www.openstreetmap.org/copyright\">OpenStreetMap</a>.",
        "og_lines": ("Des milliers de photos.", "Enfin rangées."),
        "og_small": "PhotoVault · Gratuit pour Windows",
    },
}

# ------------------------------------------------------------------ icons

# a vault's combination dial around a photo (same drawing as assets/make_icon.py and the app's web/index.html)
LOGO = ('<svg viewBox="0 0 64 64" aria-hidden="true"><defs><linearGradient id="lg-logo" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#8b7cff"/><stop offset="1" stop-color="#3ec5ff"/></linearGradient>'
        '<linearGradient id="lg-logo-m" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7a6cf5"/>'
        '<stop offset="1" stop-color="#4a3fc4"/></linearGradient><clipPath id="lg-logo-c"><circle cx="32" cy="32" r="14"/></clipPath></defs>'
        '<rect width="64" height="64" rx="15" fill="url(#lg-logo)"/>'
        '<circle cx="32" cy="32" r="19" fill="none" stroke="#fff" stroke-width="4.5"/>'
        + "".join(f'<rect x="31" y="8.5" width="2" height="4" rx="1" fill="#fff" transform="rotate({a} 32 32)"/>' for a in range(0, 360, 45))
        + '<g clip-path="url(#lg-logo-c)"><rect x="18" y="18" width="28" height="28" fill="#fff"/>'
        '<path d="M14 46l12-13 7 7 5-5 12 11z" fill="url(#lg-logo-m)"/><circle cx="38" cy="26" r="3.2" fill="#3ec5ff"/></g></svg>')
ICON_DL = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" '
           'stroke-linejoin="round" aria-hidden="true"><path d="M12 4v12m0 0-5-5m5 5 5-5M5 20h14"/></svg>')
ICON_DRAG = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" '
             'stroke-linejoin="round" aria-hidden="true"><path d="m9 6-6 6 6 6M15 6l6 6-6 6"/></svg>')
ICON_ARROW = ('<svg viewBox="0 0 24 24" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
              '<path d="M4 12h15m-5-5 5 5-5 5"/></svg>')
ICON_CHECK = '<svg viewBox="0 0 24 24" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12 5 5 9-10"/></svg>'
PIN = ('<svg class="pin" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s-7-6.2-7-11a7 7 0 1 1 14 0c0 4.8-7 11-7 11z"/>'
       '<circle cx="12" cy="10" r="2.5"/></svg>')
FOLDER = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6.5A1.5 1.5 0 0 1 4.5 5h4.6l2 2.2h8.4A1.5 1.5 0 0 1 21 8.7v9.8a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 18.5z"/></svg>'

# ------------------------------------------------------------------ photos (docs/assets/photos/<key>.webp)

# The WebP files are the only copy of the photos: the build reads them in place (to add one, drop <key>.webp there,
# at most ~1100 px wide, and list it below). The page crops each frame itself (object-fit), so they stay uncropped.
PHOTO_DIR = OUT / "assets" / "photos"
# key: (city shown on captions or None, country key or None, tone)
# tone drives where a photo goes: "night" / "violet" / "blue" sit with the site's dark violet-to-blue palette
PHOTOS = {
    "chongqing-pagoda": ("Chongqing", "china", "night"),
    "chongqing-rain": ("Chongqing", "china", "night"),
    "chongqing-bridge": ("Chongqing", "china", "night"),
    "chongqing-hotpot": ("Chongqing", "china", "warm"),
    "china-lanterns": (None, "china", "night"),
    "china-beijing": ("Beijing", "china", "warm"),
    "china-watertown": (None, "china", "blue"),
    "china-alley": (None, "china", "warm"),
    "valensole-field": ("Valensole", "france", "violet"),
    "valensole-hat": ("Valensole", "france", "violet"),
    "valensole-village": ("Valensole", "france", "blue"),
    "tromso-harbour": ("Tromsø", "norway", "night"),
    "tromso-boats": ("Tromsø", "norway", "night"),
    "tromso-bridge": ("Tromsø", "norway", "night"),
    "tromso-fjord": ("Tromsø", "norway", "night"),
    "annecy-pier": ("Annecy", "france", "blue"),
    "annecy-lake": ("Annecy", "france", "blue"),
    "alps": (None, "france", "blue"),
    "corsica-islands": ("Ajaccio", "france", "blue"),
    "corsica-bonifacio": ("Bonifacio", "france", "blue"),
    "forest": (None, None, "green"),
    "paris-eiffel": ("Paris", "france", "blue"),
    "paris-bridge": ("Paris", "france", "warm"),
    "toulouse": ("Toulouse", "france", "warm"),
    "toulouse-sunset": ("Toulouse", "france", "warm"),
    "grand-canyon": ("Grand Canyon", "usa", "warm"),
    "new-york": ("New York", "usa", "warm"),
    "taipei": ("Taipei", "taiwan", "night"),
}
BAND = "night_panel"  # Chongqing by night, behind "Your photos never leave your PC"
PORTRAIT: set[str] = set()  # filled by check_photos()


def check_photos() -> None:
    """Every listed photo must exist; note the portrait ones (they get tall tiles)."""
    missing = [k for k in [*PHOTOS, BAND] if not (PHOTO_DIR / f"{k}.webp").exists()]
    if missing:
        raise SystemExit(f"missing photos in {PHOTO_DIR}: {', '.join(missing)}")
    for key in PHOTOS:
        with Image.open(PHOTO_DIR / f"{key}.webp") as img:
            if img.height > img.width:
                PORTRAIT.add(key)


def pic(key: str, root: str, cls: str = "r43", cap: str = "", pos: str = "50% 50%", zoom: float = 1,
        attrs: str = "", lazy: bool = True) -> str:
    style = f"object-position:{pos}" + (f";transform:scale({zoom})" if zoom != 1 else "")
    load = 'loading="lazy" ' if lazy else ""
    return (f'<figure class="ph {cls}"{attrs}><img src="{root}assets/photos/{key}.webp" alt="" '
            f'{load}decoding="async" style="{style}">'
            f'{f"<figcaption>{cap}</figcaption>" if cap else ""}</figure>')


# a few framings of the same photo, so repeated thumbnails read as different shots
FRAMES = [("50% 50%", 1), ("30% 40%", 1.15), ("70% 60%", 1.2), ("45% 70%", 1.1), ("60% 30%", 1.25), ("20% 55%", 1.1)]

CLOSE_UPS = [("25% 75%", 1.8), ("75% 30%", 1.7), ("35% 40%", 1.9), ("65% 70%", 1.75)]

# ------------------------------------------------------------------ page blocks


def mosaic(root: str) -> str:
    """Hero wall: mostly night, violet and blue photos, in tune with the page; warm ones for contrast."""
    R = random.Random(3)
    weight = {"night": 4, "violet": 4, "blue": 3, "warm": 1, "green": 1}
    place = lambda k: PHOTOS[k][0] or k  # Tromsø's four auroras count as one look

    def column(banned: set[str], seen: set[str]) -> list[str]:
        """7 different photos, none from a place in the column beside it nor already in the one after, never the same
        place twice in a row (the column loops, so its last tile also touches its first)."""
        while True:
            pool, picked = [k for k in PHOTOS if place(k) not in banned and k not in seen], []
            while len(picked) < 7 and pool:
                ok = [k for k in pool if not picked or place(k) != place(picked[-1])]
                if not ok:
                    break
                k = R.choices(ok, [weight[PHOTOS[x][2]] for x in ok])[0]
                picked.append(k)
                pool.remove(k)
            if len(picked) == 7 and place(picked[0]) != place(picked[-1]):
                return picked

    cols, picked = [], []
    for c in range(5):  # neighbouring columns share no place, and a photo comes back at most every third column
        keys = column({place(k) for k in picked[c - 1]} if c else set(), set(picked[c - 2]) if c > 1 else set())
        picked.append(keys)
        tiles = []
        for k in keys:
            city = PHOTOS[k][0]
            cap = f"{PIN}{city} · {R.choice([2019, 2021, 2022, 2023, 2024, 2025])}" if city and R.random() < .3 else ""
            cls = "r34" if k in PORTRAIT else R.choice(["r43", "r11", "r43"])
            tiles.append(pic(k, root, cls, cap, lazy=False))
        cols.append('<div class="col">' + "".join(tiles) * 2 + "</div>")
    return "".join(cols)


def before(root: str) -> str:
    R = random.Random(5)

    def fname() -> str:
        y, m, d = R.choice([2021, 2022, 2023, 2024, 2025]), R.randint(1, 12), R.randint(1, 28)
        t = f"{R.randint(7, 22):02}{R.randint(0, 59):02}{R.randint(0, 59):02}"
        return R.choice([f"IMG_{y}{m:02}{d:02}_{t}.jpg", f"PXL_{y}{m:02}{d:02}_{t}412.jpg", f"IMG-{y}{m:02}{d:02}-WA{R.randint(0, 999):04}.jpg",
                         f"DSC0{R.randint(1000, 9999)}.JPG", f"IMG_{R.randint(1000, 9999)}.HEIC", f"Screenshot_{y}{m:02}{d:02}-{t}.png",
                         f"IMG_{y}{m:02}{d:02}_{t} (1).jpg", f"VID_{y}{m:02}{d:02}_{t}.mp4"])

    keys = list(PHOTOS)
    R.shuffle(keys)
    tiles = [pic(keys[i % len(keys)], root, "r43", html.escape(fname()), *FRAMES[i // len(keys) * 2 % len(FRAMES)],
                 attrs=f' style="--r:{R.uniform(-7, 7):.1f}deg;--x:{R.uniform(-6, 6):.0f}px;--y:{R.uniform(-6, 6):.0f}px"')
             for i in range(32)]
    return f'<div class="mess">{"".join(tiles)}</div>'


# same cities as the polaroids and the GPS example: one folder per trip, its own photos inside
FOLDERS = [("2025", "china", "Chongqing", ["chongqing-pagoda", "chongqing-bridge", "chongqing-rain", "chongqing-hotpot"], 214),
           ("2024", "france", "Valensole", ["valensole-field", "valensole-hat", "valensole-village"], 96),
           ("2023", "france", "Annecy", ["annecy-pier", "annecy-lake", "alps"], 58),
           ("2023", "norway", "Tromsø", ["tromso-fjord", "tromso-harbour", "tromso-bridge", "tromso-boats"], 131)]


def after(t: dict, root: str) -> str:
    out = []
    for year, country, city, keys, n in FOLDERS:
        thumbs = ""
        for k in range(8):  # few photos per city: repeats come in another order, as close-ups of another part
            i, again = k % len(keys), k // len(keys)
            key = (keys if again % 2 == 0 else keys[::-1])[i]
            thumbs += pic(key, root, "r43", "", *(("50% 50%", 1) if not again else CLOSE_UPS[(i + again) % len(CLOSE_UPS)]))
        out.append(f'<div class="folder"><header>{FOLDER}<b>{year}</b>›<span>{t["countries"][country]}</span>›<b>{city}</b>'
                   f'<span class="cnt">{n} {t["photos"]}</span></header><div class="thumbs">{thumbs}</div></div>')
    return f'<div class="vault">{"".join(out)}</div>'


def fan(t: dict, root: str) -> str:
    cards = [("chongqing-pagoda", "50% 45%", 214, -12, "20%", "52%"), ("valensole-field", "50% 60%", 96, -4, "40%", "42%"),
             ("tromso-harbour", "50% 30%", 131, 5, "60%", "55%"), ("grand-canyon", "40% 50%", 58, 12, "80%", "45%")]
    out = []
    for key, pos, n, r, x, y in cards:
        city, c, _ = PHOTOS[key]
        out.append(f'<figure class="polaroid" style="--r:{r}deg;--x:{x};--y:{y}">{pic(key, root, "r11", pos=pos)}'
                   f'<figcaption>{city}<small>{t["countries"][c]} · {n}</small></figcaption></figure>')
    return "".join(out)


def similar(t: dict, root: str) -> str:
    out = []
    # one burst at sunset in Toulouse, slightly reframed from shot to shot
    for i, (pos, zoom) in enumerate([("44% 52%", 1.06), ("50% 50%", 1), ("56% 46%", 1.1), ("48% 58%", 1.08)]):
        best = i == 1
        out.append(pic("toulouse-sunset", root, f'r34 {"best" if best else "aside"}', pos=pos, zoom=zoom)
                   .replace("</figure>", f'<span class="chip">{t["sim_best"] if best else t["sim_aside"]}</span></figure>'))
    return "".join(out)


def faq_html(t: dict) -> str:
    return "".join(f"<details><summary>{html.escape(q)}</summary><p>{html.escape(a)}</p></details>" for q, a in t["faq"])


def jsonld(t: dict, url: str, dl: str, og: str, version: str) -> str:
    data = [
        {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": "PhotoVault", "url": url,
         "description": t["desc"], "applicationCategory": "MultimediaApplication", "applicationSubCategory": t["subcat"],
         "operatingSystem": "Windows 10, Windows 11", "softwareVersion": version, "downloadUrl": dl, "installUrl": dl,
         "isAccessibleForFree": True, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
         "inLanguage": t["lang"], "featureList": t["features"], "image": og},
        {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": t["lang"],
         "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in t["faq"]]},
    ]
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


# ------------------------------------------------------------------ images

def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(f"C:/Windows/Fonts/{name}", size)
    except OSError:
        return ImageFont.load_default(size)


def app_icon(size: int) -> Image.Image:
    icon = Image.open(ROOT / "assets" / "photovault.ico")
    icon.size = max(icon.ico.sizes())  # the largest picture in the .ico
    return icon.convert("RGBA").resize((size, size), Image.LANCZOS)


def og_image(t: dict, path: Path) -> None:
    W, H = 1200, 630
    img = Image.new("RGB", (W, H), (10, 11, 15))
    d = ImageDraw.Draw(img)
    # a tilted wall of "photos" on the right
    tiles = Image.new("RGBA", (760, 1000), (0, 0, 0, 0))
    td = ImageDraw.Draw(tiles)
    R = random.Random(2)
    keys = [k for k in PHOTOS if PHOTOS[k][2] in ("night", "violet", "blue")]
    R.shuffle(keys)
    i = 0
    for c in range(4):
        y = -R.randint(0, 120)
        while y < 1000:
            h = R.choice([140, 180, 220])
            src = Image.open(PHOTO_DIR / f"{keys[i % len(keys)]}.webp").convert("RGB")
            tiles.paste(ImageOps.fit(src, (165, h), Image.LANCZOS), (20 + c * 185, y))
            i += 1
            y += h + 18
    tiles = tiles.rotate(9, resample=Image.BICUBIC, expand=True)
    img.paste(tiles, (620, -260), tiles)
    # fade the wall into the background on the left
    fade = Image.new("L", (W, H), 0)
    fd = ImageDraw.Draw(fade)
    for x in range(W):
        fd.line([(x, 0), (x, H)], fill=max(0, min(255, int(255 * (1 - (x - 380) / 420)))))
    img.paste(Image.new("RGB", (W, H), (10, 11, 15)), (0, 0), fade)
    d = ImageDraw.Draw(img)
    l1, l2 = t["og_lines"]
    d.text((72, 200), l1, font=font("pala.ttf", 64), fill=(238, 240, 245))
    d.text((72, 282), l2, font=font("palai.ttf", 64), fill=(150, 140, 255))
    logo = app_icon(56)
    img.paste(logo, (72, 450), logo)
    d.text((146, 458), t["og_small"], font=font("segoeuib.ttf", 30), fill=(238, 240, 245))
    img.save(path, optimize=True)


# ------------------------------------------------------------------ build

def render(template: str, values: dict) -> str:
    def sub(m: re.Match) -> str:
        if m.group(1) not in values:
            raise KeyError(f"no value for {{{{{m.group(1)}}}}}")
        return str(values[m.group(1)])
    return re.sub(r"\{\{(\w+)\}\}", sub, template)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", default=DEFAULT_URL, help="public address of the site, e.g. https://you.github.io/PhotoVault")
    base = ap.parse_args().url.rstrip("/")
    m = re.match(r"https://([^.]+)\.github\.io/([^/]+)$", base)
    repo = f"https://github.com/{m.group(1)}/{m.group(2)}" if m else "https://github.com/USERNAME/PhotoVault"
    dl = f"{repo}/releases/latest/download/PhotoVault-Setup.exe"
    version = re.search(r'__version__\s*=\s*"([^"]+)"', (ROOT / "photovault" / "__init__.py").read_text()).group(1)
    urls = {"en": f"{base}/", "fr": f"{base}/fr/"}

    (OUT / "assets").mkdir(parents=True, exist_ok=True)
    (OUT / "fr").mkdir(exist_ok=True)
    shutil.copy(SRC / "site.css", OUT / "assets" / "site.css")
    template = (SRC / "page.html").read_text(encoding="utf-8")
    check_photos()
    shared = {"logo": LOGO, "icon_dl": ICON_DL,
              "icon_drag": ICON_DRAG, "icon_arrow": ICON_ARROW, "version": version, "dl": dl, "repo": repo,
              "url_en": urls["en"], "url_fr": urls["fr"]}

    for lang, t in T.items():
        other = "fr" if lang == "en" else "en"
        root = "" if lang == "en" else "../"
        og = f"{base}/assets/og-{lang}.png"
        og_image(t, OUT / "assets" / f"og-{lang}.png")
        switch = "".join(f'<span aria-current="true">{k.upper()}</span>' if k == lang else
                         f'<a href="{root}{"" if k == "en" else "fr/"}" hreflang="{k}" lang="{k}">{k.upper()}</a>' for k in ("en", "fr"))
        values = {**shared, **{k: v for k, v in t.items() if isinstance(v, str)},
                  "url": urls[lang], "root": root, "home": f"{root}{'' if lang == 'en' else 'fr/'}", "og_image": og,
                  "meta": t["meta"].format(v=version), "lang_switch": switch,
                  "other_url": f"{root}{'' if other == 'en' else 'fr/'}", "other_lang": other, "other_name": T[other]["name"],
                  "mosaic": mosaic(root), "before": before(root), "after": after(t, root),
                  "fan": fan(t, root), "similar": similar(t, root), "faq": faq_html(t),
                  "band": f'<img src="{root}assets/photos/{BAND}.webp" alt="" loading="lazy" decoding="async">',
                  "gps_to": f'{t["countries"]["china"]} › Chongqing',
                  "stats": "".join(f'<div class="stat"><b class="grad">{b}</b><span>{s}</span></div>' for b, s in t["stats"]),
                  "pills": "".join(f"<span>{ICON_CHECK}{p}</span>" for p in t["pills"]),
                  "steps": "".join(f'<div class="step"><b>{a}</b><span>{b}</span></div>' for a, b in t["steps"]),
                  "dl_note": t["dl_note"].format(repo=repo), "jsonld": jsonld(t, urls[lang], dl, og, version)}
        out = OUT / ("index.html" if lang == "en" else "fr/index.html")
        out.write_text(render(template, values), encoding="utf-8")

    today = date.today().isoformat()
    alts = "".join(f'<xhtml:link rel="alternate" hreflang="{k}" href="{u}"/>' for k, u in urls.items())
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "".join(f"  <url><loc>{u}</loc><lastmod>{today}</lastmod>{alts}</url>\n" for u in urls.values()) + "</urlset>\n",
        encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {base}/sitemap.xml\n", encoding="utf-8")
    en = T["en"]
    (OUT / "llms.txt").write_text(
        f"# PhotoVault\n\n> {en['desc']}\n\n"
        f"- Download (Windows 10/11, 64-bit, free): {dl}\n- Website: {urls['en']} (French: {urls['fr']})\n"
        f"- Source code and releases: {repo}\n- Current version: {version}\n\n## Features\n\n"
        + "".join(f"- {f}\n" for f in en["features"]) + "\n## FAQ\n\n"
        + "".join(f"### {q}\n\n{a}\n\n" for q, a in en["faq"]), encoding="utf-8")

    app_icon(180).save(OUT / "apple-touch-icon.png")
    shutil.copy(ROOT / "assets" / "photovault.ico", OUT / "favicon.ico")
    logo_file = LOGO.replace(' aria-hidden="true"', ' xmlns="http://www.w3.org/2000/svg"')
    (OUT / "favicon.svg").write_text(logo_file, encoding="utf-8")
    (ROOT / "web" / "logo.svg").write_text(logo_file, encoding="utf-8")  # the app shows the same logo
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    print(f"built {OUT} for {base}  (version {version})")


if __name__ == "__main__":
    main()
