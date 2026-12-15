/* Interface language. English strings are the keys; French translations below.
   t("Copy {files}", { files: "3 files" }) -> "Copier 3 fichiers". Unknown strings are returned as-is. */

export let lang = "en";
export const LANGS = [["en", "English"], ["fr", "Français"]];

export function setLang(l) {
  lang = l === "fr" ? "fr" : "en";
  document.documentElement.lang = lang;
}

export const locale = () => (lang === "fr" ? "fr-FR" : "en-US");

export function t(s, vars) {
  if (s == null) return "";
  let out = s;
  if (lang === "fr") {
    if (FR[s] !== undefined) out = FR[s];
    else for (const [rx, rep] of FR_PATTERNS) if (rx.test(s)) { out = s.replace(rx, rep); break; }
  }
  return vars ? out.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? vars[k] : m)) : out;
}

const WORDS = {
  file: ["file", "files", "fichier", "fichiers"],
  folder: ["folder", "folders", "dossier", "dossiers"],
  "small city": ["small city", "small cities", "petite ville", "petites villes"],
  group: ["group", "groups", "groupe", "groupes"],
  favorite: ["favorite", "favorites", "favori", "favoris"],
  photo: ["photo", "photos", "photo", "photos"],
  page: ["page", "pages", "page", "pages"],
};

export const num = n => (n ?? 0).toLocaleString(locale());

export function plural(n, w) {
  const f = WORDS[w] || [w, w + "s", w, w + "s"];
  const fr = lang === "fr";
  const one = fr ? n <= 1 : n === 1;
  return `${num(n)} ${f[(fr ? 2 : 0) + (one ? 0 : 1)]}`;
}

export function bytes(b) {
  const u = lang === "fr" ? ["o", "Ko", "Mo", "Go", "To"] : ["B", "KB", "MB", "GB", "TB"];
  if (!b) return `0 ${u[0]}`;
  let i = 0;
  while (b >= 1024 && i < u.length - 1) { b /= 1024; i++; }
  return `${b.toLocaleString(locale(), { maximumFractionDigits: b < 10 && i ? 1 : 0 })} ${u[i]}`;
}

/* Messages coming from the server (progress, errors, reasons) */
const FR_PATTERNS = [
  [/^Listing (.*)$/, "Liste de $1"],
  [/^([\d\s,. ]+) files known from previous scans$/, "$1 fichiers déjà connus (analyses précédentes)"],
];

const FR = {
  // shell
  "Smart photo organizer": "Organiseur de photos intelligent",
  "Import": "Importer", "Reorganize": "Réorganiser", "Vault": "Photothèque", "Settings": "Paramètres",
  "Checking…": "Vérification…",
  "ADB not found": "ADB introuvable", "Set it in Settings": "À configurer dans Paramètres",
  "Connected": "Connecté", "Allow USB debugging": "Autorisez le débogage USB",
  "No phone": "Aucun téléphone", "Plug in via USB": "Branchez-le en USB",
  "ADB error": "Erreur ADB", "Retrying…": "Nouvel essai…",
  "Could not start: {e}": "Démarrage impossible : {e}",

  // options
  "Year / Country / Region / City": "Année / Pays / Région / Ville",
  "Year / Country / City": "Année / Pays / Ville",
  "Year / Month / Country / City": "Année / Mois / Pays / Ville",
  "Year / Month": "Année / Mois",
  "Same content already in vault (recommended)": "Même contenu déjà dans la photothèque (recommandé)",
  "Same name & size at destination (fast)": "Même nom et taille à destination (rapide)",
  "Copy everything": "Tout copier",
  "2024_08_15_Photo_143012.jpg (date, source, time)": "2024_08_15_Photo_143012.jpg (date, source, heure)",
  "IMG_1234.jpg (keep original)": "IMG_1234.jpg (nom d'origine)",
  "Folder layout": "Organisation des dossiers",
  "Min photos for a city folder:": "Photos min. pour un dossier ville :",
  "Smaller cities stay grouped in their region folder": "Les petites villes restent regroupées dans le dossier de leur région",
  "File names": "Noms de fichiers",
  "Skip files already in the vault": "Ignorer les fichiers déjà dans la photothèque",
  "Borrow GPS from photos taken within:": "Emprunter le GPS des photos prises à moins de :",
  "Places photos without GPS (e.g. some videos, photos shot indoors). 0 = off": "Localise les photos sans GPS (certaines vidéos, photos en intérieur). 0 = désactivé",
  "Place names": "Noms de lieux",
  "Offline (private, instant)": "Hors ligne (privé, instantané)",
  "Online — OpenStreetMap (more precise)": "En ligne — OpenStreetMap (plus précis)",
  "Keep screenshots and app files apart": "Séparer captures d'écran et fichiers d'applis",
  "WhatsApp, Instagram, downloads… → 2024/Media/Pictures|Videos. Screenshots → 2024/Screenshots. No places, named like 2024_12_05_Screenshot_125420.png.":
    "WhatsApp, Instagram, téléchargements… → 2024/Media/Pictures|Videos. Captures → 2024/Screenshots. Sans lieux, nommés comme 2024_12_05_Screenshot_125420.png.",
  "Edit the list": "Modifier la liste",
  "Copy favorites to a Favorites folder": "Copier les favoris dans un dossier Favorites",
  "Extra copies, inside each year: your phone albums → 2025/Favorites/&lt;album&gt;, starred in Google Photos / Gallery → 2025/Favorites/Starred. Originals still go to their normal folder.":
    "Copies en plus, dans chaque année : vos albums du téléphone → 2025/Favorites/&lt;album&gt;, les photos étoilées dans Google Photos / Galerie → 2025/Favorites/Starred. Les originaux vont toujours dans leur dossier habituel.",
  "Use file date when nothing better": "Utiliser la date du fichier à défaut",
  "Otherwise those files go to Unknown_Date": "Sinon ces fichiers vont dans Unknown_Date",
  "Skip exact duplicates within the source": "Ignorer les doublons exacts dans la source",
  "Only one copy is imported, others are listed": "Une seule copie est importée, les autres sont listées",
  "Include videos": "Inclure les vidéos",
  "MP4 / MOV dated from their container metadata": "MP4 / MOV datés grâce à leurs métadonnées",
  "Find visually similar photos": "Repérer les photos visuellement similaires",
  "Slower; flags resized / edited copies (never deletes)": "Plus lent ; signale les copies redimensionnées / retouchées (ne supprime jamais)",
  "Options": "Options",
  "min {n}/city": "min {n}/ville",
  "profile “{name}”": "profil « {name} »",
  "Profile": "Profil",
  "Each vault / phone can keep its own rules": "Chaque photothèque / téléphone peut garder ses propres règles",
  "Nothing is written during the scan. You'll get a <b>preview</b> of the folder tree, can tweak these settings live, and choose city folders manually for each country found, before applying.":
    "Rien n'est écrit pendant l'analyse. Vous obtenez un <b>aperçu</b> de l'arborescence, pouvez ajuster ces réglages en direct et choisir les dossiers de villes de chaque pays trouvé, avant d'appliquer.",

  // import
  "Import photos": "Importer des photos",
  "From your phone or any folder, into a clean vault organized by date and place.": "Depuis votre téléphone ou n'importe quel dossier, vers une photothèque propre, classée par date et par lieu.",
  "Source": "Source", "Phone": "Téléphone", "Folder": "Dossier",
  "Vault (destination)": "Photothèque (destination)",
  "Browse": "Parcourir", "Scan &amp; preview": "Analyser et prévisualiser",
  "Choose the vault folder": "Choisir le dossier de la photothèque",
  "Any folder, SD card or external drive. Subfolders are included.": "N'importe quel dossier, carte SD ou disque externe. Les sous-dossiers sont inclus.",
  "Choose the folder to import": "Choisir le dossier à importer",
  "Browse phone": "Parcourir le téléphone",
  "Camera": "Appareil photo", "All of DCIM": "Tout DCIM", "Pictures": "Images", "Screenshots": "Captures d'écran",
  "Downloads": "Téléchargements", "Whole storage": "Tout le stockage",
  "Connect your phone first": "Connectez d'abord votre téléphone",
  "Choose a folder on the phone": "Choisir un dossier sur le téléphone",
  "ADB (Android platform-tools) wasn't found.": "ADB (Android platform-tools) est introuvable.",
  "Download “SDK Platform-Tools for Windows” from developer.android.com, unzip it, then set the folder in <a href=\"#\" id=\"toSettings\">Settings</a>.":
    "Téléchargez « SDK Platform-Tools for Windows » sur developer.android.com, décompressez-le, puis indiquez le dossier dans <a href=\"#\" id=\"toSettings\">Paramètres</a>.",
  "Connect your phone with a USB cable": "Branchez votre téléphone avec un câble USB",
  "On the phone: Settings › About phone › tap <b>Build number</b> 7 times": "Sur le téléphone : Paramètres › À propos du téléphone › touchez 7 fois <b>Numéro de build</b>",
  "Settings › System › Developer options › enable <b>USB debugging</b>": "Paramètres › Système › Options pour les développeurs › activez <b>Débogage USB</b>",
  "Plug the cable, unlock the phone and tap <b>Allow</b> on the prompt": "Branchez le câble, déverrouillez le téléphone et touchez <b>Autoriser</b>",
  "<b>Unlock your phone and tap “Allow USB debugging”.</b>": "<b>Déverrouillez votre téléphone et touchez « Autoriser le débogage USB ».</b>",
  "Phone state: <b>{state}</b>": "État du téléphone : <b>{state}</b>",
  "Photos will be organized inside this folder. Existing files are never overwritten.": "Les photos seront organisées dans ce dossier. Les fichiers existants ne sont jamais écrasés.",
  "Existing vault — {files}, {size}. Files already there will be skipped.": "Photothèque existante — {files}, {size}. Les fichiers déjà présents seront ignorés.",
  "This folder will be created.": "Ce dossier sera créé.",
  "Folder exists — it will become a vault. Files already inside are detected and skipped.": "Le dossier existe — il deviendra une photothèque. Les fichiers déjà présents sont détectés et ignorés.",
  "Choose a source": "Choisissez une source",
  "Choose a destination vault folder": "Choisissez le dossier de destination",
  "No phone connected": "Aucun téléphone connecté",

  // reorganize
  "Reorganize a folder": "Réorganiser un dossier",
  "Restructure an existing folder (or an old vault) with the current rules. Always previewed first, always undoable.":
    "Restructurez un dossier existant (ou une ancienne photothèque) avec les règles actuelles. Toujours prévisualisé, toujours annulable.",
  "Folder to reorganize": "Dossier à réorganiser",
  "Where": "Où", "In place": "Sur place", "Into a new vault": "Vers une nouvelle photothèque",
  "Files are <b>moved</b> inside this folder. Files already in the right place are left untouched, empty folders are removed, and every move is journaled so you can undo it from the Vault page.":
    "Les fichiers sont <b>déplacés</b> dans ce dossier. Ceux déjà bien placés ne bougent pas, les dossiers vides sont supprimés, et chaque déplacement est journalisé pour pouvoir l'annuler depuis la page Photothèque.",
  "New vault folder": "Dossier de la nouvelle photothèque",
  "Files are <b>copied</b>; the original folder is not modified.": "Les fichiers sont <b>copiés</b> ; le dossier d'origine n'est pas modifié.",
  "Choose a folder": "Choisissez un dossier",
  "Choose the new vault folder": "Choisissez le dossier de la nouvelle photothèque",

  // jobs & progress
  "Something went wrong": "Une erreur est survenue", "Cancelled": "Annulé",
  "List files": "Lister", "Check vault": "Vérifier la photothèque", "Read metadata": "Lire les métadonnées",
  "Find places": "Trouver les lieux", "Build preview": "Préparer l'aperçu",
  "Fetch from phone": "Récupérer du téléphone", "Write files": "Écrire les fichiers", "Done": "Terminé",
  "Starting…": "Démarrage…", "Listing files": "Liste des fichiers",
  "Checking what's already in the vault": "Vérification du contenu de la photothèque",
  "Reading photos & metadata": "Lecture des photos et métadonnées", "Resolving places": "Recherche des lieux",
  "Building the preview": "Préparation de l'aperçu", "Fetching files from the phone": "Récupération des fichiers du téléphone",
  "Organizing your photos": "Organisation de vos photos",
  "Cancel": "Annuler", "Applying": "Application",
  "Reorganize · scan": "Réorganisation · analyse", "Import from phone · scan": "Import depuis le téléphone · analyse",
  "Import from folder · scan": "Import depuis un dossier · analyse",
  "~{t} left": "~{t} restant", "{t} elapsed": "{t} écoulé",
  "Checking vault contents": "Vérification du contenu de la photothèque",

  // preview
  "to organize": "à organiser", "to Media & Screenshots": "vers Media et Screenshots", "copied to Favorites": "copiés dans Favorites",
  "already in vault": "déjà dans la photothèque", "duplicates": "doublons", "similar groups": "groupes similaires",
  "no date": "sans date", "no location": "sans lieu", "errors": "erreurs", "stickers & caches ignored": "stickers et caches ignorés",
  "folders": "dossiers",
  "Preview": "Aperçu", "Export tree": "Exporter l'arborescence", "Export plan (JSON)": "Exporter le plan (JSON)",
  "Vault architecture": "Architecture de la photothèque", "Expand / collapse": "Déplier / replier", "Live settings": "Réglages en direct",
  "Copy (keep originals)": "Copier (garder les originaux)", "Move (remove from source)": "Déplacer (retirer de la source)",
  "Verify checksums": "Vérifier les sommes de contrôle", "Discard": "Abandonner",
  "Discard this preview?": "Abandonner cet aperçu ?",
  "Nothing has been written. Files fetched from the phone for the preview will be cleaned up.": "Rien n'a été écrit. Les fichiers récupérés du téléphone pour l'aperçu seront nettoyés.",
  "Move {files}": "Déplacer {files}", "Copy {files}": "Copier {files}", "Nothing to do": "Rien à faire",
  "to write into {folders}": "à écrire dans {folders}", "{n} kept at region level": "{n} gardées au niveau de la région",
  "{n} already in place": "{n} déjà en place",
  "Nothing new to organize.": "Rien de nouveau à organiser.", "Merge into another city": "Fusionner avec une autre ville",
  "kept here": "gardées ici", "Merge with a nearby city": "Fusionner avec une ville proche",
  "Choose the city folders for {c}": "Choisir les dossiers de villes pour {c}",
  "Manual cities": "Villes manuelles", "Choose cities…": "Choisir les villes…",
  "Copied to Favorites": "Copiés dans Favorites",
  "Media & Screenshots: screenshots, messaging apps & downloads": "Media et Screenshots : captures, messageries et téléchargements",
  "Already in the vault (skipped)": "Déjà dans la photothèque (ignorés)", "Exact duplicates": "Doublons exacts",
  "Visually similar photos": "Photos visuellement similaires", "Without a reliable date": "Sans date fiable",
  "Without location": "Sans lieu", "Errors": "Erreurs", "All files": "Tous les fichiers", "{a} of {b}": "{a} sur {b}",
  "No files here.": "Aucun fichier ici.",
  "in vault": "déjà là", "duplicate": "doublon", "in place": "en place", "error": "erreur", "group {n}": "groupe {n}",
  "Date from file modification time": "Date de modification du fichier", "file date": "date fichier",
  "Also copied to {x}": "Aussi copié dans {x}", "Location borrowed from a nearby photo": "Lieu emprunté à une photo proche",
  "≈ place": "≈ lieu", "same as {x}": "identique à {x}", "(not written)": "(non écrit)",
  "Merged cities": "Villes fusionnées",
  "Use {icon} on a city in the tree to group nearby places into one folder.": "Utilisez {icon} sur une ville de l'arborescence pour regrouper des lieux proches dans un même dossier.",

  // reasons (server)
  "already in vault (same content)": "déjà dans la photothèque (même contenu)",
  "exact duplicate in this batch": "doublon exact dans cet import",
  "same name and size already in vault": "même nom et taille déjà dans la photothèque",
  "already in place": "déjà en place", "favorite copy": "copie favorite",
  "could not read file from source": "lecture du fichier source impossible",
  "source file is no longer available": "le fichier source n'est plus disponible",
  "verification failed (checksum mismatch)": "échec de la vérification (somme de contrôle différente)",
  // errors (server)
  "No photos or videos found in the selected source.": "Aucune photo ni vidéo trouvée dans la source choisie.",
  "Phone not connected. Plug it in with USB debugging enabled.": "Téléphone non connecté. Branchez-le avec le débogage USB activé.",
  "Phone is locked or not authorized: unlock it and accept the 'Allow USB debugging' prompt.": "Téléphone verrouillé ou non autorisé : déverrouillez-le et acceptez « Autoriser le débogage USB ».",
  "adb.exe not found. Install Android platform-tools or set its path in Settings.": "adb.exe introuvable. Installez Android platform-tools ou indiquez son chemin dans Paramètres.",
  "Nothing to apply — run a preview first": "Rien à appliquer — lancez d'abord un aperçu",
  "Destination is the same as the folder to reorganize — use 'in place' instead.": "La destination est le dossier à réorganiser — utilisez « Sur place ».",

  // media sources dialog
  "Media sources": "Sources Media",
  "Files from these source folders (or with these names) go to their <b>vault folder</b> by year (<span class=\"mono\">Media</span> is split into Pictures and Videos), without location, named <span class=\"mono\">Year_Month_Day_<b>Name</b>_Time</span>. Folder names are matched anywhere in the source path; <span class=\"mono\">*</span> is a wildcard.":
    "Les fichiers de ces dossiers source (ou portant ces noms) vont dans leur <b>dossier de la photothèque</b>, par année (<span class=\"mono\">Media</span> est séparé en Pictures et Videos), sans lieu, nommés <span class=\"mono\">Année_Mois_Jour_<b>Nom</b>_Heure</span>. Les noms de dossiers sont reconnus n'importe où dans le chemin ; <span class=\"mono\">*</span> est un joker.",
  "Add a folder type": "Ajouter un type de dossier",
  "Ignored folders — never imported, never copied from the phone": "Dossiers ignorés — jamais importés, jamais copiés du téléphone",
  "e.g. WhatsApp Stickers, cache": "ex. WhatsApp Stickers, cache",
  "Order matters: the first match wins (“App” is the catch-all for /Android). Ignored folders apply at the next scan.":
    "L'ordre compte : la première correspondance l'emporte (« App » attrape tout /Android). Les dossiers ignorés s'appliquent à la prochaine analyse.",
  "Save": "Enregistrer", "Reset to defaults": "Valeurs par défaut",
  "Name in file": "Nom dans le fichier", "Used in file names (letters only)": "Utilisé dans les noms de fichiers (lettres uniquement)",
  "Vault folder": "Dossier de la photothèque", "Top folder in the vault": "Dossier principal dans la photothèque",
  "Source folder names, comma separated": "Noms des dossiers source, séparés par des virgules",
  "Also matches file names: {rx}": "Reconnaît aussi les noms de fichiers : {rx}",

  // favorites
  "Favorites": "Favoris", "Copied in addition to their normal folder.": "Copiés en plus de leur dossier habituel.",
  "{n} already copied earlier.": "{n} déjà copiés auparavant.",
  "★ Starred in Google Photos / Gallery": "★ Étoilées dans Google Photos / Galerie",
  "album → &lt;year&gt;/Favorites/{a}": "album → &lt;année&gt;/Favorites/{a}",
  "→ &lt;year&gt;/Favorites/Starred": "→ &lt;année&gt;/Favorites/Starred",

  // countries & merges
  "City folders per country": "Dossiers de villes par pays",
  "Automatic uses regions and cities. Or choose the main cities yourself: each photo goes to the nearest one.":
    "Automatique utilise régions et villes. Ou choisissez vous-même les villes principales : chaque photo va dans la plus proche.",
  "Automatic": "Automatique", "Edit": "Modifier", "Back to automatic": "Revenir en automatique",
  "City folders for {c}": "Dossiers de villes : {c}",
  "For this import, photos taken in <b>{c}</b> go into the folder of the <b>nearest</b> city you choose (<span class=\"mono\">Year/{c}/City/…</span>), whatever their size, with no region level.":
    "Pour cet import, les photos prises dans ce pays (<b>{c}</b>) vont dans le dossier de la ville choisie <b>la plus proche</b> (<span class=\"mono\">Année/{c}/Ville/…</span>), quelle que soit sa taille, sans niveau région.",
  "Chosen cities": "Villes choisies", "Detected in this import — click to add": "Détectées dans cet import — cliquez pour ajouter",
  "Search any city in {c}": "Chercher une ville ({c})", "e.g. Chengdu": "ex. Chengdu", "Distance limit": "Distance maximale",
  "km — 0 = always the nearest city; farther photos go to “Other”.": "km — 0 = toujours la ville la plus proche ; les photos plus lointaines vont dans « Other ».",
  "No city yet — add some below.": "Aucune ville — ajoutez-en ci-dessous.", "Remove": "Retirer", "All added.": "Toutes ajoutées.",
  "{n} people": "{n} hab.", "No match": "Aucun résultat",
  "Merge “{c}” into…": "Fusionner « {c} » avec…",
  "Photos from <b>{c}</b> will go into the chosen city's folder. Saved in this profile, applied to future imports too.":
    "Les photos de <b>{c}</b> iront dans le dossier de la ville choisie. Enregistré dans ce profil, appliqué aussi aux prochains imports.",
  "No other city at this level — type a name below.": "Aucune autre ville à ce niveau — tapez un nom ci-dessous.",
  "…or type a city name": "…ou tapez un nom de ville", "Merge": "Fusionner",

  // apply & report
  "{files} will be moved and renamed inside {vault}. You can undo this from the Vault page.":
    "{files} seront déplacés et renommés dans {vault}. Vous pourrez annuler depuis la page Photothèque.",
  "{files} ({size}) will be copied into {vault}.": "{files} ({size}) seront copiés dans {vault}.",
  "{files} ({size}) will be moved into {vault}.": "{files} ({size}) seront déplacés dans {vault}.",
  " Photos on the phone are not modified.": " Les photos du téléphone ne sont pas modifiées.",
  "Move {files}?": "Déplacer {files} ?", "Copy {files}?": "Copier {files} ?", "Apply": "Appliquer",
  "Stopped": "Interrompu", "Your vault is organized": "Votre photothèque est organisée",
  "{files} moved into {vault} in {t}": "{files} déplacés dans {vault} en {t}",
  "{files} written into {vault} in {t}": "{files} écrits dans {vault} en {t}",
  "moved": "déplacés", "imported": "importés", "duplicates (never deleted)": "doublons (jamais supprimés)",
  "copied to Favorites ": "copiés dans Favorites",
  "Open vault folder": "Ouvrir la photothèque", "Undo this reorganization": "Annuler cette réorganisation",
  "Undo this import": "Annuler cet import", "New reorganization": "Nouvelle réorganisation", "New import": "Nouvel import",
  "Files with errors": "Fichiers en erreur", "File": "Fichier", "Destination": "Destination", "Error": "Erreur",
  "{groups} of visually similar photos were found — they were kept. Review them in the preview's “similar” filter next time.":
    "{groups} de photos visuellement similaires trouvés — ils ont été conservés. Consultez-les via le filtre « similaires » de l'aperçu la prochaine fois.",
  "Undo this operation?": "Annuler cette opération ?",
  "Imported copies are deleted (only if unchanged) and moved files go back to their original place.":
    "Les copies importées sont supprimées (si inchangées) et les fichiers déplacés retournent à leur place d'origine.",
  "Undo": "Annuler", "Undoing…": "Annulation…",
  "Undone: {r} restored, {d} removed": "Annulé : {r} restaurés, {d} supprimés", ", {k} kept": ", {k} conservés",
  "Index up to date: {n} files ({h} hashed)": "Index à jour : {n} fichiers ({h} analysés)",

  // vault page
  "History of imports and reorganizations — undo any of them.": "Historique des imports et réorganisations — chacun peut être annulé.",
  "Load": "Charger", "Choose a vault": "Choisir une photothèque",
  "Rebuild index": "Reconstruire l'index", "Index this folder": "Indexer ce dossier", "Folder not found.": "Dossier introuvable.",
  "This folder isn't a vault yet. Indexing it lets future imports skip files already inside.":
    "Ce dossier n'est pas encore une photothèque. L'indexer permet aux prochains imports d'ignorer les fichiers déjà présents.",
  "files": "fichiers", "total size": "taille totale", "oldest photo": "photo la plus ancienne", "newest photo": "photo la plus récente",
  "History": "Historique", "Open": "Ouvrir", "When": "Quand", "Type": "Type", "Files": "Fichiers",
  "reorganize": "réorganisation", "reorganize → copy": "réorganisation → copie", "import": "import", "undone": "annulé",
  "No operations yet.": "Aucune opération pour l'instant.", "Indexing vault…": "Indexation de la photothèque…",

  // settings
  "Phone connection, profiles, language and appearance.": "Connexion du téléphone, profils, langue et apparence.",
  "Android connection (ADB)": "Connexion Android (ADB)", "ready": "prêt", "not found": "introuvable",
  "Folder containing adb.exe (platform-tools)": "Dossier contenant adb.exe (platform-tools)",
  "Get “SDK Platform-Tools for Windows” from developer.android.com and unzip it anywhere.":
    "Téléchargez « SDK Platform-Tools for Windows » sur developer.android.com et décompressez-le où vous voulez.",
  "Works with any Android 8+ phone (tested for Pixel). Photos on the phone are never modified.":
    "Compatible avec tout téléphone Android 8+ (testé sur Pixel). Les photos du téléphone ne sont jamais modifiées.",
  "Profiles": "Profils", "Save current as…": "Enregistrer sous…", "Delete": "Supprimer",
  "A profile stores the folder layout, naming, merges and options. Active: <b>{n}</b>":
    "Un profil mémorise l'organisation, le nommage, les fusions et les options. Actif : <b>{n}</b>",
  "Language": "Langue",
  "Interface language. Vault folder names (Media, Favorites, countries…) stay the same.":
    "Langue de l'interface. Les noms des dossiers de la photothèque (Media, Favorites, pays…) ne changent pas.",
  "Appearance": "Apparence", "Dark": "Sombre", "Light": "Clair",
  "PhotoVault {v} · local-first: your photos never leave this PC (unless you enable online place names).":
    "PhotoVault {v} · local : vos photos ne quittent jamais ce PC (sauf si vous activez les noms de lieux en ligne).",
  "Folder containing adb.exe": "Dossier contenant adb.exe", "ADB found": "ADB trouvé",
  "Save profile as": "Enregistrer le profil sous", "e.g. Pixel 8 – Family vault": "ex. Pixel 8 – Photothèque famille",
  "Profile “{n}” saved": "Profil « {n} » enregistré", "Delete profile “{n}”?": "Supprimer le profil « {n} » ?",
  "Your vaults are not affected.": "Vos photothèques ne sont pas modifiées.",

  // modals & browser
  "OK": "OK", "Continue": "Continuer",
  "This PC": "Ce PC", "Places": "Emplacements", "Drives": "Lecteurs", "{free} free of {total}": "{free} libres sur {total}",
  "This folder is a PhotoVault vault.": "Ce dossier est une photothèque PhotoVault.", "No subfolders": "Aucun sous-dossier",
  "Select this folder": "Choisir ce dossier", "New folder": "Nouveau dossier", "Open a drive first": "Ouvrez d'abord un lecteur",
  "Folder name": "Nom du dossier", "Create": "Créer",

  // options by topic
  "Folders": "Dossiers", "Names": "Noms", "Location": "Lieux", "Apps & screenshots": "Applis et captures", "Duplicates": "Doublons",
  "With the photos": "Avec les photos", "Separate in each year": "Séparées dans chaque année", "Videos subfolder": "Sous-dossier Videos",
  "Videos": "Vidéos", "Video folders only appear where there are videos.": "Les dossiers vidéo n'apparaissent que là où il y a des vidéos.",
  "Example": "Exemple",
  "City folder from": "Dossier de ville dès", "min": "min", "Offline": "Hors ligne", "Online · OpenStreetMap": "En ligne · OpenStreetMap",
  "Offline is private and instant, online is more precise.": "Hors ligne : privé et instantané. En ligne : plus précis.",
  "Borrow GPS within": "Emprunter le GPS à moins de",
  "WhatsApp, Instagram, downloads… and screenshots get their own folders in each year, without places.":
    "WhatsApp, Instagram, téléchargements… et captures d'écran ont leurs propres dossiers dans chaque année, sans lieux.",
  "Extra copies of your phone albums and starred photos. Originals still go to their normal folder.":
    "Copies en plus de vos albums du téléphone et des photos étoilées. Les originaux vont toujours dans leur dossier habituel.",
  "Nothing is written during the scan: you can still change all of this in the preview.":
    "Rien n'est écrit pendant l'analyse : vous pourrez encore tout modifier dans l'aperçu.",
  "Screenshots and app files are always named like 2024_12_05_Screenshot_125420.png. Files taken the same second get _1, _2…":
    "Les captures et fichiers d'applis sont toujours nommés comme 2024_12_05_Screenshot_125420.png. Les fichiers pris à la même seconde reçoivent _1, _2…",
  "In the preview, you can choose the city folders of each country and merge nearby towns.":
    "Dans l'aperçu, vous pourrez choisir les dossiers de villes de chaque pays et fusionner les villes proches.",
  "Edit the list of apps and folders": "Modifier la liste des applis et dossiers",
  "Similar photos (bursts, edited or resized copies) can be compared and chosen in the preview, before anything is copied.":
    "Les photos similaires (rafales, copies retouchées ou redimensionnées) peuvent être comparées et choisies dans l'aperçu, avant toute copie.",
  "Found in this import": "Trouvés dans cet import",

  // similar photos
  "Strict": "Stricte", "Normal": "Normale", "Loose": "Large",
  "Similar photos": "Photos similaires", "Similar photos…": "Photos similaires…",
  "Bursts, re-saved or edited versions of the same picture. Compare them side by side and choose which to keep — nothing is deleted.":
    "Rafales, versions réenregistrées ou retouchées d'une même photo. Comparez-les côte à côte et choisissez lesquelles garder — rien n'est supprimé.",
  "Sensitivity": "Sensibilité", "{g} · {n} set aside": "{g} · {n} mises de côté", "No similar photos found": "Aucune photo similaire trouvée",
  "Review": "Comparer", "Search again": "Relancer", "Find similar photos": "Chercher les photos similaires",
  "Keep the suggested photo of each group on this page": "Garder la photo suggérée de chaque groupe de cette page", "Keep all on this page": "Tout garder sur cette page",
  "Set similar photos aside": "Mettre de côté les photos similaires", "Off: all photos are kept": "Désactivé : toutes les photos sont gardées",
  "{g} · off: all photos are kept": "{g} · désactivé : toutes les photos sont gardées",
  "{n} not opened (all kept)": "{n} non ouvertes (tout est gardé)", "Reviewed": "Vérifiée",
  "Not opened yet: all photos kept": "Pas encore ouverte : toutes les photos sont gardées",
  "Setting similar photos aside is off: every photo will be kept. Your choices below are saved and come back when you turn it on.":
    "La mise de côté des photos similaires est désactivée : toutes les photos seront gardées. Vos choix ci-dessous sont conservés et reviennent quand vous la réactivez.",
  "Photos set aside are moved to Set_Aside/ in the vault. Nothing is deleted.": "Les photos mises de côté sont déplacées dans Set_Aside/ de la photothèque. Rien n'est supprimé.",
  "Photos set aside are not imported. Nothing is deleted from the source.": "Les photos mises de côté ne sont pas importées. Rien n'est supprimé de la source.",
  "Back to preview": "Retour à l'aperçu", "Apply choices": "Appliquer les choix",
  "{g} · {p}. On each page you open, the suggested photo of each group (best resolution and sharpness) is kept; click photos to change. Pages you don't open keep all their photos.":
    "{g} · {p}. Sur chaque page ouverte, la photo suggérée de chaque groupe (meilleure résolution et netteté) est gardée ; cliquez sur les photos pour changer. Les pages non ouvertes gardent toutes leurs photos.",
  "{k} kept · {a} set aside": "{k} gardées · {a} mises de côté", "Zoom": "Agrandir", "Suggested": "Suggérée",
  "Set aside": "Mise de côté", "Keep": "Gardée", "sharpness {n}%": "netteté {n} %", "Group {n}": "Groupe {n}",
  "Compare photos": "Comparer les photos", "Update preview": "Mettre à jour l'aperçu", "Comparing photos": "Comparaison des photos",
  "similar set aside": "similaires mises de côté", "Similar photos set aside": "Photos similaires mises de côté", "set aside": "mise de côté",
  "{n} similar photos were moved to Set_Aside/.": "{n} photos similaires ont été déplacées dans Set_Aside/.",
  "{n} similar photos were not imported (they are still in the source).": "{n} photos similaires n'ont pas été importées (elles restent dans la source).",
  "set aside: similar to a photo you kept": "mise de côté : similaire à une photo gardée", "set aside earlier": "mise de côté auparavant",
  "Run a preview first": "Lancez d'abord un aperçu",
};
