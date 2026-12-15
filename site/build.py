"""Build the download site (GitHub Pages) into docs/: English at /, French at /fr/.

    python site/build.py --url https://<github-user>.github.io/PhotoVault

Sources: site/page.html (template), site/site.css and the texts below. Generated: the two pages, sitemap.xml,
robots.txt, llms.txt, social preview images and icons. The "photos" are drawn as SVG scenes (no image files).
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

from PIL import Image, ImageDraw, ImageFont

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
        "countries": {"japan": "Japan", "france": "France", "morocco": "Morocco", "norway": "Norway"},
        "photos": "photos",
        "sim_h2": "Twelve shots of the same sunset?",
        "sim_lead": "Keep the best. The others are set aside, never deleted.",
        "sim_best": "★ Best", "sim_aside": "Set aside",
        "priv_h2": "Your photos never leave your PC.",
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
        "toast": "Read in English →",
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
        "countries": {"japan": "Japon", "france": "France", "morocco": "Maroc", "norway": "Norvège"},
        "photos": "photos",
        "sim_h2": "Douze photos du même coucher de soleil ?",
        "sim_lead": "Gardez la plus belle. Les autres sont mises de côté, jamais supprimées.",
        "sim_best": "★ La meilleure", "sim_aside": "Mise de côté",
        "priv_h2": "Vos photos ne quittent jamais votre PC.",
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
        "toast": "Lire en français →",
        "og_lines": ("Des milliers de photos.", "Enfin rangées."),
        "og_small": "PhotoVault · Gratuit pour Windows",
    },
}

# ------------------------------------------------------------------ icons

LOGO = ('<svg viewBox="0 0 64 64" aria-hidden="true"><defs><linearGradient id="lg-logo" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#8b7cff"/><stop offset="1" stop-color="#3ec5ff"/></linearGradient></defs>'
        '<rect width="64" height="64" rx="15" fill="url(#lg-logo)"/><path d="M16 25h8l4-6h8l4 6h8v22H16z" fill="none" '
        'stroke="#fff" stroke-width="4.5" stroke-linejoin="round"/><circle cx="32" cy="35" r="6.5" fill="none" stroke="#fff" '
        'stroke-width="4.5"/></svg>')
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

# ------------------------------------------------------------------ drawn "photos" (SVG scenes, 160 x 120)

SCENES = ["sunset", "alps", "city", "forest", "desert", "beach", "aurora", "lavender", "kyoto"]
PLACE = {"sunset": "Biarritz", "alps": "Zermatt", "city": "Tokyo", "forest": "Vosges", "desert": "Merzouga",
         "beach": "Bali", "aurora": "Tromsø", "lavender": "Valensole", "kyoto": "Kyoto"}
CROPS = ["0 0 160 120", "10 6 140 105", "20 2 136 102", "0 12 140 105", "16 14 128 96", "4 0 148 111"]


def sprite() -> str:
    R = random.Random(11)
    grads, s = [], {}

    def lg(gid, stops, horizontal=False):
        st = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
        x2, y2 = ("1", "0") if horizontal else ("0", "1")
        grads.append(f'<linearGradient id="{gid}" x1="0" y1="0" x2="{x2}" y2="{y2}">{st}</linearGradient>')

    lg("g-sun-sky", [(0, "#2b2257"), (.55, "#c2457a"), (.9, "#ff9d5c")])
    lg("g-sun-sea", [(0, "#4a2d63"), (1, "#120f2a")])
    refl = "".join(f'<rect x="{80 - w / 2}" y="{y}" width="{w}" height="1.6" rx=".8" fill="#ffc08a" opacity="{o}"/>'
                   for y, w, o in [(82, 34, .75), (87, 26, .6), (93, 18, .5), (100, 12, .4), (108, 7, .3)])
    s["sunset"] = ('<rect width="160" height="80" fill="url(#g-sun-sky)"/><circle cx="80" cy="76" r="15" fill="#ffd9a0"/>'
                   f'<rect y="78" width="160" height="42" fill="url(#g-sun-sea)"/>{refl}')

    lg("g-alp-sky", [(0, "#4d9cf5"), (1, "#d6ecff")])
    lg("g-alp-lake", [(0, "#3d6e9e"), (1, "#1a3352")])
    s["alps"] = ('<rect width="160" height="120" fill="url(#g-alp-sky)"/>'
                 '<path d="M0 78 28 50l18 14 32-34 26 28 24-18 32 22v58H0Z" fill="#a3c1e0"/>'
                 '<path d="m78 30-7 9 4-1 4 4 4-5 3 2zm50 10-6 7 4-1 4 3 3-4z" fill="#fff"/>'
                 '<path d="M0 98 34 66l24 20 34-30 30 28 38-18v54H0Z" fill="#46688f"/>'
                 '<rect y="100" width="160" height="20" fill="url(#g-alp-lake)"/>'
                 '<rect x="30" y="104" width="40" height="1.2" fill="#fff" opacity=".35"/>'
                 '<rect x="90" y="110" width="30" height="1.2" fill="#fff" opacity=".25"/>')

    lg("g-city-sky", [(0, "#060a22"), (1, "#2c1c60")])
    city = ['<rect width="160" height="120" fill="url(#g-city-sky)"/>',
            '<circle cx="128" cy="24" r="16" fill="#f4efdc" opacity=".08"/><circle cx="128" cy="24" r="8" fill="#f4efdc"/>']
    x = -2
    while x < 160:
        w, h = R.randint(10, 22), R.randint(34, 82)
        city.append(f'<rect x="{x}" y="{120 - h}" width="{w}" height="{h}" fill="{R.choice(["#0d1027", "#131736", "#0a0c1f"])}"/>')
        for wy in range(120 - h + 5, 116, 6):
            for wx in range(x + 3, x + w - 3, 5):
                if R.random() < .33:
                    city.append(f'<rect x="{wx}" y="{wy}" width="2" height="2.6" fill="#ffd27a" opacity="{R.uniform(.45, .95):.2f}"/>')
        x += w + R.randint(0, 2)
    s["city"] = "".join(city)

    lg("g-for-sky", [(0, "#eef6f0"), (1, "#a9d0bb")])
    forest = ['<rect width="160" height="120" fill="url(#g-for-sky)"/>']
    for base, color, size in [(72, "#8db5a1", 14), (90, "#55836b", 19), (112, "#1f4536", 26)]:
        x = -size / 2 + R.uniform(0, size / 2)
        while x < 170:
            hgt = size * R.uniform(1.4, 2)
            forest.append(f'<path d="M{x - size / 2:.1f} {base}L{x:.1f} {base - hgt:.1f}L{x + size / 2:.1f} {base}Z" fill="{color}"/>')
            x += size * R.uniform(.55, .85)
        forest.append(f'<rect y="{base - .5}" width="160" height="{121 - base}" fill="{color}"/>')
        if base == 72:
            forest.append('<rect y="58" width="160" height="16" fill="#fff" opacity=".22"/>')
    s["forest"] = "".join(forest)

    lg("g-des-sky", [(0, "#ffe6b8"), (1, "#ffad6b")])
    s["desert"] = ('<rect width="160" height="120" fill="url(#g-des-sky)"/><circle cx="42" cy="40" r="12" fill="#fff3d6"/>'
                   '<path d="M0 86Q40 64 80 82T160 76V120H0Z" fill="#eea055"/>'
                   '<path d="M0 100Q50 80 100 98T160 94V120H0Z" fill="#cf7634"/>'
                   '<path d="M0 113Q60 98 120 111T160 108V120H0Z" fill="#a85a26"/>')

    lg("g-bea-sky", [(0, "#5cc9ff"), (1, "#c9f1ff")])
    lg("g-bea-sea", [(0, "#1aa7c4"), (1, "#62e0cf")])
    leaves = "".join(f'<ellipse cx="13" cy="0" rx="14" ry="3.4" fill="{c}" transform="rotate({a})"/>'
                     for a, c in [(200, "#1f7d4d"), (235, "#2a9a5e"), (290, "#1f7d4d"), (330, "#2a9a5e"), (20, "#1f7d4d")])
    s["beach"] = ('<rect width="160" height="64" fill="url(#g-bea-sky)"/><rect y="62" width="160" height="26" fill="url(#g-bea-sea)"/>'
                  '<path d="M0 84Q80 76 160 86V120H0Z" fill="#f4dcaa"/>'
                  '<path d="M0 84Q80 76 160 86" fill="none" stroke="#fff" stroke-width="1.6" opacity=".8"/>'
                  '<path d="M122 114Q124 86 134 62" fill="none" stroke="#6b4528" stroke-width="3.2" stroke-linecap="round"/>'
                  f'<g transform="translate(134 62)">{leaves}</g>')

    lg("g-aur-sky", [(0, "#020a17"), (1, "#0b2a44")])
    lg("g-aur-band", [(0, "#3dffb0"), (.6, "#36e6c8"), (1, "#8b7cff")], horizontal=True)
    stars = "".join(f'<circle cx="{R.uniform(0, 160):.1f}" cy="{R.uniform(0, 70):.1f}" r="{R.uniform(.3, .8):.2f}" '
                    f'fill="#fff" opacity="{R.uniform(.4, 1):.2f}"/>' for _ in range(46))
    pines = "".join(f'<path d="M{x - 4} {y}L{x} {y - 13}L{x + 4} {y}Z" fill="#081624"/>'
                    for x, y in [(18, 96), (26, 95), (112, 97), (121, 98), (140, 99)])
    s["aurora"] = ('<rect width="160" height="120" fill="url(#g-aur-sky)"/>' + stars +
                   '<path d="M-10 54C30 18 70 50 100 28S150 18 170 32" fill="none" stroke="url(#g-aur-band)" stroke-width="18" opacity=".32"/>'
                   '<path d="M-10 54C30 18 70 50 100 28S150 18 170 32" fill="none" stroke="url(#g-aur-band)" stroke-width="5" opacity=".7"/>'
                   '<path d="M-10 66C40 40 80 62 120 46S160 44 170 50" fill="none" stroke="url(#g-aur-band)" stroke-width="9" opacity=".22"/>'
                   '<path d="M0 94Q70 84 160 96V120H0Z" fill="#dde8f4"/>' + pines)

    lg("g-lav-sky", [(0, "#8fb8ff"), (.85, "#ffd3e2")])
    rows = "".join(f'<path d="M{80 + i * 1.3:.1f} 70h.7L{80 + i * 22 + 6} 120h-12Z" fill="#a98de6" opacity=".9"/>' for i in range(-9, 10))
    s["lavender"] = ('<rect width="160" height="72" fill="url(#g-lav-sky)"/><circle cx="120" cy="52" r="10" fill="#fff0d8" opacity=".9"/>'
                     '<path d="M0 72Q50 62 100 68T160 66V74H0Z" fill="#6f8f6a"/>'
                     '<rect y="70" width="160" height="50" fill="#5d3f9c"/>' + rows)

    lg("g-kyo-sky", [(0, "#ffc3d3"), (1, "#fff0e8")])
    pagoda = []
    for i in range(5):
        w, y = 46 - 8 * i, 108 - i * 16
        bw = w * .6  # body of the floor, under its roof
        pagoda.append(f'<rect x="{104 - bw / 2:.1f}" y="{y - 12}" width="{bw:.1f}" height="12" fill="#4a2a3b"/>')
        pagoda.append(f'<path d="M{104 - w / 2} {y - 12}l5-5h{w - 10}l5 5Z" fill="#3a1f2e"/>')
    pagoda.append('<rect x="103" y="18" width="2" height="16" fill="#3a1f2e"/>')
    bloss = "".join(f'<circle cx="{cx + R.uniform(-14, 14):.1f}" cy="{cy + R.uniform(-9, 9):.1f}" r="{R.uniform(1.6, 3.6):.1f}" '
                    f'fill="{R.choice(["#ff9fbd", "#ffc2d4", "#ff7fa6"])}" opacity=".95"/>'
                    for cx, cy in [(18, 16), (44, 12), (8, 34), (150, 20)] for _ in range(12))
    s["kyoto"] = ('<rect width="160" height="120" fill="url(#g-kyo-sky)"/><circle cx="46" cy="50" r="18" fill="#ff8fa8" opacity=".5"/>'
                  + "".join(pagoda) + '<rect y="108" width="160" height="12" fill="#3a1f2e"/>'
                  '<path d="M0 20Q30 24 58 10M0 36Q12 30 22 34" fill="none" stroke="#3a1f2e" stroke-width="2"/>' + bloss)

    groups = "".join(f'<g id="s-{k}">{v}</g>' for k, v in s.items())
    return (f'<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false">'
            f'<defs>{"".join(grads)}{groups}</defs></svg>')


def pic(scene: str, cls: str = "r43", cap: str = "", flip: bool = False, crop: str = CROPS[0], attrs: str = "") -> str:
    st = ' style="transform:scaleX(-1)"' if flip else ""
    return (f'<figure class="ph {cls}"{attrs}><svg viewBox="{crop}" preserveAspectRatio="xMidYMid slice" aria-hidden="true"{st}>'
            f'<use href="#s-{scene}"/></svg>{f"<figcaption>{cap}</figcaption>" if cap else ""}</figure>')


# ------------------------------------------------------------------ page blocks

def mosaic() -> str:
    R = random.Random(3)
    cols, prev = [], None
    for _ in range(5):
        tiles = []
        for _ in range(7):
            sc = R.choice([x for x in SCENES if x != prev])
            prev = sc
            cap = f"{PIN}{PLACE[sc]} · {R.choice([2019, 2021, 2022, 2023, 2024, 2025])}" if R.random() < .3 else ""
            tiles.append(pic(sc, R.choice(["r43", "r34", "r11", "r43"]), cap, R.random() < .5, R.choice(CROPS)))
        cols.append('<div class="col">' + "".join(tiles) * 2 + "</div>")
    return "".join(cols)


def before() -> str:
    R = random.Random(5)

    def fname() -> str:
        y, m, d = R.choice([2021, 2022, 2023, 2024, 2025]), R.randint(1, 12), R.randint(1, 28)
        t = f"{R.randint(7, 22):02}{R.randint(0, 59):02}{R.randint(0, 59):02}"
        return R.choice([f"IMG_{y}{m:02}{d:02}_{t}.jpg", f"PXL_{y}{m:02}{d:02}_{t}412.jpg", f"IMG-{y}{m:02}{d:02}-WA{R.randint(0, 999):04}.jpg",
                         f"DSC0{R.randint(1000, 9999)}.JPG", f"IMG_{R.randint(1000, 9999)}.HEIC", f"Screenshot_{y}{m:02}{d:02}-{t}.png",
                         f"IMG_{y}{m:02}{d:02}_{t} (1).jpg", f"VID_{y}{m:02}{d:02}_{t}.mp4"])

    tiles = [pic(R.choice(SCENES), "r43", html.escape(fname()), R.random() < .5, R.choice(CROPS),
                 f' style="--r:{R.uniform(-7, 7):.1f}deg;--x:{R.uniform(-6, 6):.0f}px;--y:{R.uniform(-6, 6):.0f}px"')
             for _ in range(32)]
    return f'<div class="mess">{"".join(tiles)}</div>'


FOLDERS = [("2024", "japan", "Kyoto", "kyoto", 214), ("2024", "france", "Valensole", "lavender", 96),
           ("2023", "morocco", "Merzouga", "desert", 58), ("2023", "norway", "Tromsø", "aurora", 131)]


def after(t: dict) -> str:
    out = []
    for i, (year, country, city, sc, n) in enumerate(FOLDERS):
        thumbs = "".join(pic(sc, "r43", "", k % 2 == 1, CROPS[(k + i) % len(CROPS)]) for k in range(8))
        out.append(f'<div class="folder"><header>{FOLDER}<b>{year}</b>›<span>{t["countries"][country]}</span>›<b>{city}</b>'
                   f'<span class="cnt">{n} {t["photos"]}</span></header><div class="thumbs">{thumbs}</div></div>')
    return f'<div class="vault">{"".join(out)}</div>'


def fan(t: dict) -> str:
    cards = [("kyoto", "japan", "Kyoto", 214, -12, "20%", "52%"), ("lavender", "france", "Valensole", 96, -4, "40%", "42%"),
             ("aurora", "norway", "Tromsø", 131, 5, "60%", "55%"), ("desert", "morocco", "Merzouga", 58, 12, "80%", "45%")]
    return "".join(
        f'<figure class="polaroid" style="--r:{r}deg;--x:{x};--y:{y}">{pic(sc, "r11", crop=CROPS[1])}'
        f'<figcaption>{city}<small>{t["countries"][c]} · {n}</small></figcaption></figure>'
        for sc, c, city, n, r, x, y in cards)


def similar(t: dict) -> str:
    out = []
    for i, crop in enumerate(["6 4 150 112", "0 0 160 120", "12 8 146 110", "2 10 148 111"]):  # one burst, slightly reframed
        best = i == 1
        out.append(f'<figure class="ph r34 {"best" if best else "aside"}"><svg viewBox="{crop}" preserveAspectRatio="xMidYMid slice" '
                   f'aria-hidden="true"><use href="#s-sunset"/></svg>'
                   f'<span class="chip">{t["sim_best"] if best else t["sim_aside"]}</span></figure>')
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
    palettes = [((43, 34, 87), (255, 157, 92)), ((77, 156, 245), (214, 236, 255)), ((6, 10, 34), (44, 28, 96)),
                ((238, 246, 240), (85, 131, 107)), ((255, 230, 184), (207, 118, 52)), ((92, 201, 255), (26, 167, 196)),
                ((2, 10, 23), (61, 255, 176)), ((143, 184, 255), (93, 63, 156)), ((255, 195, 211), (58, 31, 46))]
    R = random.Random(2)
    for c in range(4):
        y = -R.randint(0, 120)
        while y < 1000:
            h = R.choice([140, 180, 220])
            top, bot = R.choice(palettes)
            x0 = 20 + c * 185
            for k in range(h):
                f = k / h
                td.line([(x0, y + k), (x0 + 165, y + k)], fill=tuple(int(top[i] + (bot[i] - top[i]) * f) for i in range(3)) + (255,))
            y += h + 18
    tiles = tiles.rotate(9, resample=Image.BICUBIC, expand=True)
    img.paste(tiles, (560, -260), tiles)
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
    shared = {"sprite": sprite(), "mosaic": mosaic(), "before": before(), "logo": LOGO, "icon_dl": ICON_DL,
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
                  "toast": T[other]["toast"], "after": after(t), "fan": fan(t), "similar": similar(t), "faq": faq_html(t),
                  "gps_to": f'{t["countries"]["japan"]} › Kyoto',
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
    (OUT / "favicon.svg").write_text(LOGO.replace(' aria-hidden="true"', ' xmlns="http://www.w3.org/2000/svg"'), encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    print(f"built {OUT} for {base}  (version {version})")


if __name__ == "__main__":
    main()
