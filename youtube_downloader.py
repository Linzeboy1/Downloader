"""
Downloader - YouTube & Spotify naar MP3 of MP4
- Zijbalk met pagina's: Downloaden, Geschiedenis, Instellingen (en Dev als dev mode aan staat)
- Kies zelf de kwaliteit, afspeellijsten, samenvoegen tot 1 bestand
- Start gemaximaliseerd; F11 = volledig scherm aan/uit, Esc = volledig scherm uit
- Dev mode: Ctrl+Shift+D (of via Instellingen)

Start met:  py youtube_downloader.py
"""

import hashlib
import importlib
import json
import io
import itertools
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import urllib.error
import urllib.request
from urllib.parse import quote, urlparse
import webbrowser
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

APP_VERSION = "2.6.1.3"
# Waar de app naar updates zoekt: GitHub "gebruiker/repo" of een https-link naar een update.json.
# Je kunt dit ook in de app invullen onder Instellingen > Updates.
DEFAULT_UPDATE_SOURCE = "Linzeboy1/Downloader"
REPORT_URL = "https://github.com/" + DEFAULT_UPDATE_SOURCE + "/issues/new"
ARCHIVE_DIR = Path.home() / ".downloader_archive"
COOKIE_BROWSERS = [("", "Geen"), ("firefox", "Firefox"), ("chrome", "Chrome"), ("edge", "Edge"),
                   ("brave", "Brave"), ("opera", "Opera"), ("vivaldi", "Vivaldi")]
CONFIG = Path.home() / ".youtube_downloader.json"
ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
FROZEN = getattr(sys, "frozen", False)  # True als dit een .exe is
# ---------------------------------------------------------------- talen
LANGS = [("nl", "Nederlands"), ("en", "English"), ("de", "Deutsch"), ("fr", "Fran\u00e7ais"), ("es", "Espa\u00f1ol")]
LANG_INDEX = {"en": 0, "de": 1, "fr": 2, "es": 3}
LANG = "nl"

# Vertalingen: sleutel = Nederlandse brontekst; waarde = (Engels, Duits, Frans, Spaans)
TR = {
    # ---- site / voorbeeld
    "Andere link (wordt geprobeerd)": ("Other link (will be tried)", "Anderer Link (wird versucht)", "Autre lien (sera essayé)", "Otro enlace (se intentará)"),
    "Herkend: {name}": ("Recognized: {name}", "Erkannt: {name}", "Reconnu : {name}", "Reconocido: {name}"),
    "Afspeellijst": ("Playlist", "Playlist", "Liste de lecture", "Lista de reproducción"),
    "Afspeellijst  ·  {n}{more} items": ("Playlist  ·  {n}{more} items", "Playlist  ·  {n}{more} Einträge", "Liste de lecture  ·  {n}{more} éléments", "Lista de reproducción  ·  {n}{more} elementos"),
    "LIVE  ·  livestreams worden niet ondersteund": ("LIVE  ·  livestreams are not supported", "LIVE  ·  Livestreams werden nicht unterstützt", "EN DIRECT  ·  les livestreams ne sont pas pris en charge", "EN DIRECTO  ·  los directos no son compatibles"),
    "Nummer": ("Track", "Titel", "Titre", "Canción"),
    "Album": ("Album", "Album", "Album", "Álbum"),
    "Artiest": ("Artist", "Künstler", "Artiste", "Artista"),
    "via Spotify": ("via Spotify", "über Spotify", "via Spotify", "vía Spotify"),
    "Geen informatie gevonden.": ("No information found.", "Keine Informationen gefunden.", "Aucune information trouvée.", "No se encontró información."),
    "Voorbeeld laden...": ("Loading preview...", "Vorschau wird geladen...", "Chargement de l'aperçu...", "Cargando vista previa..."),
    "Geen voorbeeld beschikbaar": ("No preview available", "Keine Vorschau verfügbar", "Aucun aperçu disponible", "Vista previa no disponible"),
    "Geen\nminiatuur": ("No\nthumbnail", "Kein\nVorschaubild", "Pas de\nminiature", "Sin\nminiatura"),
    "onbekende fout": ("unknown error", "unbekannter Fehler", "erreur inconnue", "error desconocido"),
    # ---- zijbalk, navigatie, pagina's
    "Plak een link en klik op Downloaden.": ("Paste a link and click Download.", "Füge einen Link ein und klicke auf Herunterladen.", "Collez un lien et cliquez sur Télécharger.", "Pega un enlace y haz clic en Descargar."),
    "Update beschikbaar": ("Update available", "Update verfügbar", "Mise à jour disponible", "Actualización disponible"),
    "Volledig scherm  (F11)": ("Full screen  (F11)", "Vollbild  (F11)", "Plein écran  (F11)", "Pantalla completa  (F11)"),
    "Versie {v}": ("Version {v}", "Version {v}", "Version {v}", "Versión {v}"),
    "Downloaden": ("Download", "Herunterladen", "Télécharger", "Descargar"),
    "Geschiedenis": ("History", "Verlauf", "Historique", "Historial"),
    "Instellingen": ("Settings", "Einstellungen", "Paramètres", "Ajustes"),
    "Dev mode": ("Dev mode", "Dev-Modus", "Mode développeur", "Modo desarrollador"),
    "Nieuwe download": ("New download", "Neuer Download", "Nouveau téléchargement", "Nueva descarga"),
    "YouTube, Spotify, TikTok & Twitch naar MP3 of MP4": ("YouTube, Spotify, TikTok & Twitch to MP3 or MP4", "YouTube, Spotify, TikTok & Twitch als MP3 oder MP4", "YouTube, Spotify, TikTok et Twitch en MP3 ou MP4", "YouTube, Spotify, TikTok y Twitch a MP3 o MP4"),
    "Je laatste downloads": ("Your recent downloads", "Deine letzten Downloads", "Vos derniers téléchargements", "Tus últimas descargas"),
    "Pas de app aan": ("Customize the app", "Passe die App an", "Personnalisez l'application", "Personaliza la aplicación"),
    "Live log en testtools": ("Live log and test tools", "Live-Log und Testwerkzeuge", "Journal en direct et outils de test", "Registro en vivo y herramientas de prueba"),
    # ---- downloadpagina
    "LINK": ("LINK", "LINK", "LIEN", "ENLACE"),
    "Plakken": ("Paste", "Einfügen", "Coller", "Pegar"),
    "FORMAAT": ("FORMAT", "FORMAT", "FORMAT", "FORMATO"),
    "MP3  audio": ("MP3  audio", "MP3  Audio", "MP3  audio", "MP3  audio"),
    "MP4  video": ("MP4  video", "MP4  Video", "MP4  vidéo", "MP4  vídeo"),
    "KWALITEIT": ("QUALITY", "QUALITÄT", "QUALITÉ", "CALIDAD"),
    "Hele afspeellijst downloaden": ("Download the whole playlist", "Gesamte Playlist herunterladen", "Télécharger toute la liste de lecture", "Descargar toda la lista de reproducción"),
    "Afspeellijst samenvoegen tot 1 bestand": ("Merge the playlist into 1 file", "Playlist zu 1 Datei zusammenfügen", "Fusionner la liste de lecture en 1 fichier", "Unir la lista de reproducción en 1 archivo"),
    "OPSLAAN IN": ("SAVE TO", "SPEICHERN IN", "ENREGISTRER DANS", "GUARDAR EN"),
    "Kies map": ("Choose folder", "Ordner wählen", "Choisir le dossier", "Elegir carpeta"),
    "SNELHEID": ("SPEED", "GESCHWINDIGKEIT", "VITESSE", "VELOCIDAD"),
    "GEDOWNLOAD": ("DOWNLOADED", "HERUNTERGELADEN", "TÉLÉCHARGÉ", "DESCARGADO"),
    "VERSTREKEN": ("ELAPSED", "VERSTRICHEN", "ÉCOULÉ", "TRANSCURRIDO"),
    "ETA (HELE LIJST)": ("ETA (WHOLE LIST)", "ETA (GESAMTE LISTE)", "ETA (LISTE ENTIÈRE)", "ETA (LISTA COMPLETA)"),
    "Bezig...": ("Working...", "Läuft...", "En cours...", "En curso..."),
    "converteren...": ("converting...", "konvertiere...", "conversion...", "convirtiendo..."),
    "bezig met converteren...": ("converting...", "wird konvertiert...", "conversion en cours...", "convirtiendo..."),
    "samenvoegen...": ("merging...", "zusammenfügen...", "fusion...", "uniendo..."),
    "klaar": ("done", "fertig", "terminé", "listo"),
    "Klaar!": ("Done!", "Fertig!", "Terminé !", "¡Listo!"),
    "Video {idx} van {n}: ": ("Video {idx} of {n}: ", "Video {idx} von {n}: ", "Vidéo {idx} sur {n} : ", "Vídeo {idx} de {n}: "),
    "downloaden... {pct}%": ("downloading... {pct}%", "wird heruntergeladen... {pct}%", "téléchargement... {pct}%", "descargando... {pct}%"),
    "Eerste keer: benodigde onderdelen worden geinstalleerd...": ("First time: installing required components...", "Erster Start: Benötigte Komponenten werden installiert...", "Premier lancement : installation des composants nécessaires...", "Primera vez: instalando los componentes necesarios..."),
    "Er ging iets mis.": ("Something went wrong.", "Etwas ist schiefgelaufen.", "Une erreur s'est produite.", "Algo salió mal."),
    "Fout": ("Error", "Fehler", "Erreur", "Error"),
    "Geen link": ("No link", "Kein Link", "Aucun lien", "Sin enlace"),
    "Plak eerst een link.": ("Paste a link first.", "Füge zuerst einen Link ein.", "Collez d'abord un lien.", "Pega primero un enlace."),
    "Geen map": ("No folder", "Kein Ordner", "Aucun dossier", "Sin carpeta"),
    "Kies eerst een map.": ("Choose a folder first.", "Wähle zuerst einen Ordner.", "Choisissez d'abord un dossier.", "Elige primero una carpeta."),
    "Live stream": ("Live stream", "Livestream", "Livestream", "Directo"),
    "Dit is een live stream. Live streams worden niet ondersteund. Probeer het opnieuw als de uitzending klaar is (dan staat hij als video online).": ("This is a live stream. Live streams are not supported. Try again when the broadcast has ended (it will then be online as a video).", "Das ist ein Livestream. Livestreams werden nicht unterstützt. Versuche es erneut, wenn die Übertragung beendet ist (dann ist sie als Video online).", "Il s'agit d'un livestream. Les livestreams ne sont pas pris en charge. Réessayez une fois la diffusion terminée (elle sera alors en ligne sous forme de vidéo).", "Esto es un directo. Los directos no son compatibles. Inténtalo de nuevo cuando termine la emisión (quedará en línea como vídeo)."),
    "\n\nTip: installeer een JavaScript-runtime met 'winget install DenoLand.Deno' en start opnieuw.": ("\n\nTip: install a JavaScript runtime with 'winget install DenoLand.Deno' and restart.", "\n\nTipp: Installiere eine JavaScript-Laufzeit mit 'winget install DenoLand.Deno' und starte neu.", "\n\nAstuce : installez un environnement JavaScript avec « winget install DenoLand.Deno » puis redémarrez.", "\n\nConsejo: instala un entorno de JavaScript con 'winget install DenoLand.Deno' y reinicia."),
    "\n\nTip: Spotify/YouTube blokkeert tijdelijk te veel verzoeken. Wacht een paar minuten.": ("\n\nTip: Spotify/YouTube is temporarily blocking too many requests. Wait a few minutes.", "\n\nTipp: Spotify/YouTube blockiert vorübergehend zu viele Anfragen. Warte ein paar Minuten.", "\n\nAstuce : Spotify/YouTube bloque temporairement trop de requêtes. Patientez quelques minutes.", "\n\nConsejo: Spotify/YouTube bloquea temporalmente demasiadas solicitudes. Espera unos minutos."),
    "\n\nTip: ": ("\n\nTip: ", "\n\nTipp: ", "\n\nAstuce : ", "\n\nConsejo: "),
    "bouw de app opnieuw met build_installer.bat (die haalt de nieuwste versies binnen).": ("rebuild the app with build_installer.bat (it fetches the newest versions).", "baue die App mit build_installer.bat neu (das holt die neuesten Versionen).", "reconstruisez l'application avec build_installer.bat (qui récupère les dernières versions).", "vuelve a compilar la aplicación con build_installer.bat (descarga las últimas versiones)."),
    "voer 'py -m pip install -U yt-dlp spotdl' uit en start de app opnieuw.": ("run 'py -m pip install -U yt-dlp spotdl' and restart the app.", "führe 'py -m pip install -U yt-dlp spotdl' aus und starte die App neu.", "exécutez « py -m pip install -U yt-dlp spotdl » puis redémarrez l'application.", "ejecuta 'py -m pip install -U yt-dlp spotdl' y reinicia la aplicación."),
    "'{package}' zit niet in deze app. Bouw de app opnieuw met build_installer.bat.": ("'{package}' is not included in this app. Rebuild the app with build_installer.bat.", "'{package}' ist nicht in dieser App enthalten. Baue die App mit build_installer.bat neu.", "« {package} » n'est pas inclus dans cette application. Reconstruisez-la avec build_installer.bat.", "'{package}' no está incluido en esta aplicación. Vuelve a compilarla con build_installer.bat."),
    "Installeren van '{package}' is mislukt:\n{detail}": ("Installing '{package}' failed:\n{detail}", "Installation von '{package}' fehlgeschlagen:\n{detail}", "L'installation de « {package} » a échoué :\n{detail}", "Error al instalar '{package}':\n{detail}"),
    "Samenvoegen mislukt:\n": ("Merging failed:\n", "Zusammenfügen fehlgeschlagen:\n", "Échec de la fusion :\n", "Error al unir:\n"),
    "Er zijn geen bestanden gedownload om samen te voegen.": ("No files were downloaded to merge.", "Es wurden keine Dateien zum Zusammenfügen heruntergeladen.", "Aucun fichier n'a été téléchargé pour la fusion.", "No se descargó ningún archivo para unir."),
    "{n} bestanden samenvoegen tot 1 bestand... dit kan even duren.": ("Merging {n} files into 1 file... this may take a while.", "{n} Dateien werden zu 1 Datei zusammengefügt... das kann etwas dauern.", "Fusion de {n} fichiers en 1 fichier... cela peut prendre un moment.", "Uniendo {n} archivos en 1... esto puede tardar un poco."),
    "Spotify kan alleen als MP3, dit wordt MP3.": ("Spotify only works as MP3, so this becomes MP3.", "Spotify funktioniert nur als MP3, daher wird es MP3.", "Spotify ne fonctionne qu'en MP3, ce sera donc du MP3.", "Spotify solo funciona como MP3, así que será MP3."),
    "Nummers zoeken en downloaden...": ("Finding and downloading tracks...", "Titel werden gesucht und heruntergeladen...", "Recherche et téléchargement des titres...", "Buscando y descargando canciones..."),
    "Nummer {done} van {total} klaar...": ("Track {done} of {total} done...", "Titel {done} von {total} fertig...", "Titre {done} sur {total} terminé...", "Canción {done} de {total} lista..."),
    "Nummer {done} klaar...": ("Track {done} done...", "Titel {done} fertig...", "Titre {done} terminé...", "Canción {done} lista..."),
    "{rate} nrs/min": ("{rate} tracks/min", "{rate} Titel/Min.", "{rate} titres/min", "{rate} canc./min"),
    "{done} / {total} nummers": ("{done} / {total} tracks", "{done} / {total} Titel", "{done} / {total} titres", "{done} / {total} canciones"),
    "spotDL gaf een fout:\n": ("spotDL reported an error:\n", "spotDL meldete einen Fehler:\n", "spotDL a signalé une erreur :\n", "spotDL informó de un error:\n"),
    "{n} nummers samenvoegen tot 1 bestand...": ("Merging {n} tracks into 1 file...", "{n} Titel werden zu 1 Datei zusammengefügt...", "Fusion de {n} titres en 1 fichier...", "Uniendo {n} canciones en 1 archivo..."),
    "Onverwachte fout": ("Unexpected error", "Unerwarteter Fehler", "Erreur inattendue", "Error inesperado"),
    "\n\nOok opgeslagen in:\n{path}": ("\n\nAlso saved in:\n{path}", "\n\nAuch gespeichert in:\n{path}", "\n\nÉgalement enregistré dans :\n{path}", "\n\nTambién guardado en:\n{path}"),
    # ---- geschiedenis
    "Opnieuw gebruiken": ("Use again", "Erneut verwenden", "Réutiliser", "Usar de nuevo"),
    "Open map": ("Open folder", "Ordner öffnen", "Ouvrir le dossier", "Abrir carpeta"),
    "Geschiedenis wissen": ("Clear history", "Verlauf löschen", "Effacer l'historique", "Borrar historial"),
    "Tijd": ("Time", "Zeit", "Heure", "Hora"),
    "Titel of link": ("Title or link", "Titel oder Link", "Titre ou lien", "Título o enlace"),
    "Formaat": ("Format", "Format", "Format", "Formato"),
    "Resultaat": ("Result", "Ergebnis", "Résultat", "Resultado"),
    "Klaar": ("Done", "Fertig", "Terminé", "Listo"),
    "Mislukt": ("Failed", "Fehlgeschlagen", "Échec", "Error"),
    "Alle items uit de geschiedenis verwijderen?\n(Je gedownloade bestanden blijven staan.)": ("Remove all items from the history?\n(Your downloaded files will be kept.)", "Alle Einträge aus dem Verlauf löschen?\n(Deine heruntergeladenen Dateien bleiben erhalten.)", "Supprimer tous les éléments de l'historique ?\n(Vos fichiers téléchargés sont conservés.)", "¿Eliminar todos los elementos del historial?\n(Tus archivos descargados se conservarán.)"),
    # ---- instellingen
    "STANDAARD OPSLAAN IN": ("DEFAULT SAVE LOCATION", "STANDARD-SPEICHERORT", "DOSSIER D'ENREGISTREMENT PAR DÉFAUT", "CARPETA PREDETERMINADA"),
    "Map openen als een download klaar is": ("Open the folder when a download finishes", "Ordner öffnen, wenn ein Download fertig ist", "Ouvrir le dossier à la fin d'un téléchargement", "Abrir la carpeta al terminar una descarga"),
    "OPSTARTEN": ("STARTUP", "START", "DÉMARRAGE", "INICIO"),
    "Tip: F11 = volledig scherm, Esc = terug.": ("Tip: F11 = full screen, Esc = back.", "Tipp: F11 = Vollbild, Esc = zurück.", "Astuce : F11 = plein écran, Échap = retour.", "Consejo: F11 = pantalla completa, Esc = volver."),
    "TAAL": ("LANGUAGE", "SPRACHE", "LANGUE", "IDIOMA"),
    "Taal": ("Language", "Sprache", "Langue", "Idioma"),
    "De app moet opnieuw starten om de taal te wijzigen. Nu opnieuw starten?": ("The app needs to restart to change the language. Restart now?", "Die App muss neu gestartet werden, um die Sprache zu ändern. Jetzt neu starten?", "L'application doit redémarrer pour changer de langue. Redémarrer maintenant ?", "La aplicación debe reiniciarse para cambiar el idioma. ¿Reiniciar ahora?"),
    "Kon de app niet opnieuw starten:\n{err}": ("Could not restart the app:\n{err}", "Die App konnte nicht neu gestartet werden:\n{err}", "Impossible de redémarrer l'application :\n{err}", "No se pudo reiniciar la aplicación:\n{err}"),
    "ONTWIKKELAAR": ("DEVELOPER", "ENTWICKLER", "DÉVELOPPEUR", "DESARROLLADOR"),
    "Dev mode (extra tab met live log en tools)": ("Dev mode (live log and tools)", "Dev-Modus (Live-Log und Werkzeuge)", "Mode développeur (journal et outils)", "Modo desarrollador (registro y herramientas)"),
    "Snelkoppeling: Ctrl+Shift+D": ("Shortcut: Ctrl+Shift+D", "Tastenkürzel: Strg+Umschalt+D", "Raccourci : Ctrl+Maj+D", "Atajo: Ctrl+Mayús+D"),
    "UPDATES": ("UPDATES", "UPDATES", "MISES À JOUR", "ACTUALIZACIONES"),
    "Huidige versie: {v}": ("Current version: {v}", "Aktuelle Version: {v}", "Version actuelle : {v}", "Versión actual: {v}"),
    "Controleer op updates": ("Check for updates", "Nach Updates suchen", "Rechercher des mises à jour", "Buscar actualizaciones"),
    "Automatisch controleren bij het opstarten": ("Check automatically at startup", "Beim Start automatisch prüfen", "Vérifier automatiquement au démarrage", "Buscar automáticamente al iniciar"),
    "UPDATE-BRON": ("UPDATE SOURCE", "UPDATE-QUELLE", "SOURCE DES MISES À JOUR", "ORIGEN DE ACTUALIZACIONES"),
    "Standaard": ("Default", "Standard", "Par défaut", "Predeterminado"),
    "Updates komen van GitHub: {src}": ("Updates come from GitHub: {src}", "Updates kommen von GitHub: {src}", "Les mises à jour viennent de GitHub : {src}", "Las actualizaciones vienen de GitHub: {src}"),
    "GitHub-link of 'gebruiker/repo', of een https-link naar update.json": ("GitHub link or 'user/repo', or an https link to update.json", "GitHub-Link oder 'Benutzer/Repo' oder ein https-Link zu update.json", "Lien GitHub ou « utilisateur/dépôt », ou lien https vers update.json", "Enlace de GitHub o 'usuario/repo', o enlace https a update.json"),
    "Gemaximaliseerd": ("Maximized", "Maximiert", "Agrandie", "Maximizada"),
    "Volledig scherm": ("Full screen", "Vollbild", "Plein écran", "Pantalla completa"),
    "Normaal venster": ("Normal window", "Normales Fenster", "Fenêtre normale", "Ventana normal"),
    "128 kbps (klein)": ("128 kbps (small)", "128 kbps (klein)", "128 kbps (petit)", "128 kbps (pequeño)"),
    "192 kbps (standaard)": ("192 kbps (standard)", "192 kbps (Standard)", "192 kbps (standard)", "192 kbps (estándar)"),
    "256 kbps (goed)": ("256 kbps (good)", "256 kbps (gut)", "256 kbps (bon)", "256 kbps (bueno)"),
    "320 kbps (beste)": ("320 kbps (best)", "320 kbps (beste)", "320 kbps (meilleur)", "320 kbps (mejor)"),
    "Beste beschikbaar": ("Best available", "Beste verfügbare", "Meilleure disponible", "Mejor disponible"),
    "360p (klein)": ("360p (small)", "360p (klein)", "360p (petit)", "360p (pequeño)"),
    # ---- dev
    "Systeeminfo": ("System info", "Systeminfo", "Infos système", "Info del sistema"),
    "Test ffmpeg": ("Test ffmpeg", "ffmpeg testen", "Tester ffmpeg", "Probar ffmpeg"),
    "Config tonen": ("Show config", "Konfiguration anzeigen", "Afficher la config", "Mostrar configuración"),
    "Update yt-dlp": ("Update yt-dlp", "yt-dlp aktualisieren", "Mettre à jour yt-dlp", "Actualizar yt-dlp"),
    "Kopieer log": ("Copy log", "Log kopieren", "Copier le journal", "Copiar registro"),
    "Log opslaan": ("Save log", "Log speichern", "Enregistrer le journal", "Guardar registro"),
    "Wis log": ("Clear log", "Log leeren", "Effacer le journal", "Borrar registro"),
    "Uitgebreide log (verbose)": ("Detailed log (verbose)", "Ausführliches Log (verbose)", "Journal détaillé (verbose)", "Registro detallado (verbose)"),
    "Simulatie (niet echt downloaden)": ("Simulation (no real download)", "Simulation (kein echter Download)", "Simulation (pas de vrai téléchargement)", "Simulación (sin descarga real)"),
    "Automatisch scrollen": ("Auto-scroll", "Automatisch scrollen", "Défilement automatique", "Desplazamiento automático"),
    # ---- updates
    "De update-bron moet een https-link zijn.": ("The update source must be an https link.", "Die Update-Quelle muss ein https-Link sein.", "La source de mise à jour doit être un lien https.", "El origen de las actualizaciones debe ser un enlace https."),
    "Gebruik de vorm gebruiker/repo (bijvoorbeeld jouwnaam/downloader).": ("Use the form user/repo (for example yourname/downloader).", "Verwende die Form Benutzer/Repo (zum Beispiel deinname/downloader).", "Utilisez la forme utilisateur/dépôt (par exemple votrenom/downloader).", "Usa el formato usuario/repo (por ejemplo tunombre/downloader)."),
    "In de nieuwste release zit geen Setup.exe.": ("The latest release does not contain a Setup.exe.", "Die neueste Version enthält keine Setup.exe.", "La dernière version ne contient pas de Setup.exe.", "La última versión no contiene un Setup.exe."),
    "Geen update-bron ingesteld. Vul hierboven 'gebruiker/repo' van GitHub in.": ("No update source set. Enter the GitHub 'user/repo' above.", "Keine Update-Quelle festgelegt. Gib oben das GitHub-'Benutzer/Repo' ein.", "Aucune source de mise à jour définie. Saisissez ci-dessus le « utilisateur/dépôt » GitHub.", "No hay origen de actualizaciones. Introduce arriba el 'usuario/repo' de GitHub."),
    "Controleren op updates...": ("Checking for updates...", "Suche nach Updates...", "Recherche de mises à jour...", "Buscando actualizaciones..."),
    "Niets gevonden (404). Is er al een release gepubliceerd?": ("Nothing found (404). Has a release been published yet?", "Nichts gefunden (404). Wurde schon ein Release veröffentlicht?", "Rien trouvé (404). Une version a-t-elle déjà été publiée ?", "No se encontró nada (404). ¿Ya se publicó una versión?"),
    "De server gaf fout {code}.": ("The server returned error {code}.", "Der Server meldete Fehler {code}.", "Le serveur a renvoyé l'erreur {code}.", "El servidor devolvió el error {code}."),
    "Geen verbinding. Controleer je internet.": ("No connection. Check your internet.", "Keine Verbindung. Prüfe dein Internet.", "Pas de connexion. Vérifiez votre accès internet.", "Sin conexión. Comprueba tu internet."),
    "Controleren mislukt: {err}": ("Check failed: {err}", "Prüfung fehlgeschlagen: {err}", "Échec de la vérification : {err}", "Falló la comprobación: {err}"),
    "Je hebt de nieuwste versie (v{v}).": ("You have the latest version (v{v}).", "Du hast die neueste Version (v{v}).", "Vous avez la dernière version (v{v}).", "Tienes la última versión (v{v})."),
    "Nieuwe versie beschikbaar: v{v}": ("New version available: v{v}", "Neue Version verfügbar: v{v}", "Nouvelle version disponible : v{v}", "Nueva versión disponible: v{v}"),
    "\n\nWat is nieuw:\n": ("\n\nWhat's new:\n", "\n\nNeuigkeiten:\n", "\n\nNouveautés :\n", "\n\nNovedades:\n"),
    "Versie {v} is beschikbaar (jij hebt {cur}).": ("Version {v} is available (you have {cur}).", "Version {v} ist verfügbar (du hast {cur}).", "La version {v} est disponible (vous avez {cur}).", "La versión {v} está disponible (tienes la {cur})."),
    "Je draait het script, dus de app kan zichzelf niet bijwerken.\nHet downloaden openen in je browser?": ("You are running the script, so the app cannot update itself.\nOpen the download in your browser?", "Du führst das Skript aus, daher kann sich die App nicht selbst aktualisieren.\nDen Download im Browser öffnen?", "Vous exécutez le script, l'application ne peut donc pas se mettre à jour elle-même.\nOuvrir le téléchargement dans votre navigateur ?", "Estás ejecutando el script, así que la aplicación no puede actualizarse sola.\n¿Abrir la descarga en tu navegador?"),
    "Nu downloaden en installeren? De app sluit en start daarna zelf opnieuw.": ("Download and install now? The app will close and restart itself afterwards.", "Jetzt herunterladen und installieren? Die App schließt sich und startet danach selbst neu.", "Télécharger et installer maintenant ? L'application se fermera puis redémarrera d'elle-même.", "¿Descargar e instalar ahora? La aplicación se cerrará y se reiniciará sola."),
    "Alleen https-downloads zijn toegestaan.": ("Only https downloads are allowed.", "Nur https-Downloads sind erlaubt.", "Seuls les téléchargements https sont autorisés.", "Solo se permiten descargas https."),
    "Update": ("Update", "Update", "Mise à jour", "Actualización"),
    "Update downloaden": ("Downloading update", "Update wird heruntergeladen", "Téléchargement de la mise à jour", "Descargando actualización"),
    "Versie {v} wordt gedownload...": ("Downloading version {v}...", "Version {v} wird heruntergeladen...", "Téléchargement de la version {v}...", "Descargando la versión {v}..."),
    "Starten...": ("Starting...", "Wird gestartet...", "Démarrage...", "Iniciando..."),
    "Bezig met annuleren...": ("Cancelling...", "Wird abgebrochen...", "Annulation en cours...", "Cancelando..."),
    "Download geannuleerd.": ("Download cancelled.", "Download abgebrochen.", "Téléchargement annulé.", "Descarga cancelada."),
    "Geannuleerd": ("Cancelled", "Abgebrochen", "Annulé", "Cancelado"),
    "Annuleren": ("Cancel", "Abbrechen", "Annuler", "Cancelar"),
    "De controlesom van het bestand klopt niet. Update afgebroken.": ("The file's checksum does not match. Update aborted.", "Die Prüfsumme der Datei stimmt nicht. Update abgebrochen.", "La somme de contrôle du fichier ne correspond pas. Mise à jour annulée.", "La suma de verificación del archivo no coincide. Actualización cancelada."),
    "Update mislukt": ("Update failed", "Update fehlgeschlagen", "Échec de la mise à jour", "Error en la actualización"),
    "Kon de installer niet starten:\n{err}\n\nHet bestand staat hier:\n{path}": ("Could not start the installer:\n{err}\n\nThe file is here:\n{path}", "Der Installer konnte nicht gestartet werden:\n{err}\n\nDie Datei befindet sich hier:\n{path}", "Impossible de lancer l'installateur :\n{err}\n\nLe fichier se trouve ici :\n{path}", "No se pudo iniciar el instalador:\n{err}\n\nEl archivo está aquí:\n{path}"),
    # ---- wachtrij, schatting, extra opties
    "\n\nTip: sluit je browser en probeer het opnieuw, of kies Firefox bij Instellingen > Cookies.": ("\n\nTip: close your browser and try again, or choose Firefox under Settings > Cookies.", "\n\nTipp: Schließe deinen Browser und versuche es erneut, oder wähle Firefox unter Einstellungen > Cookies.", "\n\nAstuce : fermez votre navigateur et réessayez, ou choisissez Firefox dans Paramètres > Cookies.", "\n\nConsejo: cierra tu navegador y vuelve a intentarlo, o elige Firefox en Ajustes > Cookies."),
    "\n\nTip: zet bij Instellingen > Cookies je browser aan (Firefox werkt het betrouwbaarst).": ("\n\nTip: turn on your browser under Settings > Cookies (Firefox works most reliably).", "\n\nTipp: Aktiviere unter Einstellungen > Cookies deinen Browser (Firefox funktioniert am zuverlässigsten).", "\n\nAstuce : activez votre navigateur dans Paramètres > Cookies (Firefox est le plus fiable).", "\n\nConsejo: activa tu navegador en Ajustes > Cookies (Firefox es el más fiable)."),
    "\n\nTip: zet bij Instellingen het vinkje 'Titel, artiest en hoesje in de MP3 zetten' uit en probeer opnieuw.": ("\n\nTip: turn off 'Add title, artist and cover to the MP3' under Settings and try again.", "\n\nTipp: Deaktiviere unter Einstellungen 'Titel, Künstler und Cover in die MP3 schreiben' und versuche es erneut.", "\n\nAstuce : désactivez « Ajouter titre, artiste et pochette au MP3 » dans Paramètres et réessayez.", "\n\nConsejo: desactiva 'Añadir título, artista y portada al MP3' en Ajustes e inténtalo de nuevo."),
    "ALLEEN EEN DEEL (OPTIONEEL)": ("ONLY A PART (OPTIONAL)", "NUR EIN TEIL (OPTIONAL)", "SEULEMENT UNE PARTIE (FACULTATIF)", "SOLO UNA PARTE (OPCIONAL)"),
    "Alles": ("All", "Alle", "Tout", "Todo"),
    "Alles stoppen": ("Stop all", "Alle stoppen", "Tout arrêter", "Detener todo"),
    "Bezig": ("Working", "Läuft", "En cours", "En curso"),
    "COOKIES VAN BROWSER": ("BROWSER COOKIES", "BROWSER-COOKIES", "COOKIES DU NAVIGATEUR", "COOKIES DEL NAVEGADOR"),
    "Geen": ("None", "Keine", "Aucun", "Ninguno"),
    "Deels gelukt": ("Partly done", "Teilweise fertig", "Partiellement terminé", "Parcialmente listo"),
    "Downloads die wachten of bezig zijn": ("Downloads that are waiting or running", "Downloads, die warten oder laufen", "Téléchargements en attente ou en cours", "Descargas en espera o en curso"),
    "Er is niets gedownload. De video's zijn overgeslagen of niet beschikbaar (bijvoorbeeld privé, alleen voor abonnees of beperkt in jouw land).": ("Nothing was downloaded. The videos were skipped or are unavailable (for example private, subscribers only or restricted in your country).", "Es wurde nichts heruntergeladen. Die Videos wurden übersprungen oder sind nicht verfügbar (zum Beispiel privat, nur für Abonnenten oder in deinem Land eingeschränkt).", "Rien n'a été téléchargé. Les vidéos ont été ignorées ou sont indisponibles (par exemple privées, réservées aux abonnés ou restreintes dans votre pays).", "No se descargó nada. Los vídeos se omitieron o no están disponibles (por ejemplo privados, solo para suscriptores o restringidos en tu país)."),
    "Gebruik Downloader alleen voor video's en muziek waarvoor je toestemming hebt of die je zelf hebt gemaakt.": ("Only use Downloader for videos and music you have permission to download or that you made yourself.", "Verwende Downloader nur für Videos und Musik, für die du die Erlaubnis hast oder die du selbst gemacht hast.", "N'utilisez Downloader que pour des vidéos et de la musique pour lesquelles vous avez l'autorisation ou que vous avez créées vous-même.", "Usa Downloader solo para vídeos y música para los que tengas permiso o que hayas creado tú."),
    "Gebruikte onderdelen:": ("Components used:", "Verwendete Komponenten:", "Composants utilisés :", "Componentes utilizados:"),
    "Geluid afspelen als alles klaar is": ("Play a sound when everything is done", "Ton abspielen, wenn alles fertig ist", "Émettre un son quand tout est terminé", "Reproducir un sonido cuando todo termine"),
    "Geschatte grootte: {size}": ("Estimated size: {size}", "Geschätzte Größe: {size}", "Taille estimée : {size}", "Tamaño estimado: {size}"),
    "Geselecteerd: {n} van {total}": ("Selected: {n} of {total}", "Ausgewählt: {n} von {total}", "Sélectionnés : {n} sur {total}", "Seleccionados: {n} de {total}"),
    "Grootte": ("Size", "Größe", "Taille", "Tamaño"),
    "Handig voor video's met leeftijdsbeperking of als YouTube vraagt of je geen robot bent. Firefox werkt het betrouwbaarst. De cookies blijven op je pc.": ("Useful for age-restricted videos or when YouTube asks whether you are a robot. Firefox works most reliably. The cookies stay on your PC.", "Nützlich für Videos mit Altersbeschränkung oder wenn YouTube fragt, ob du ein Roboter bist. Firefox funktioniert am zuverlässigsten. Die Cookies bleiben auf deinem PC.", "Utile pour les vidéos soumises à une limite d'âge ou quand YouTube demande si vous êtes un robot. Firefox est le plus fiable. Les cookies restent sur votre PC.", "Útil para vídeos con restricción de edad o cuando YouTube pregunta si eres un robot. Firefox es el más fiable. Las cookies se quedan en tu PC."),
    "Het rapport is gekopieerd naar je klembord. Het bevat je logboek (zonder je gebruikersnaam). Controleer het en plak het in het bericht dat nu opent.": ("The report has been copied to your clipboard. It contains your log (without your user name). Check it and paste it into the message that opens now.", "Der Bericht wurde in die Zwischenablage kopiert. Er enthält dein Protokoll (ohne deinen Benutzernamen). Prüfe ihn und füge ihn in die Nachricht ein, die sich jetzt öffnet.", "Le rapport a été copié dans le presse-papiers. Il contient votre journal (sans votre nom d'utilisateur). Vérifiez-le et collez-le dans le message qui s'ouvre maintenant.", "El informe se ha copiado al portapapeles. Contiene tu registro (sin tu nombre de usuario). Revísalo y pégalo en el mensaje que se abre ahora."),
    "Kies items": ("Choose items", "Einträge wählen", "Choisir les éléments", "Elegir elementos"),
    "Kies items...": ("Choose items...", "Einträge wählen...", "Choisir les éléments...", "Elegir elementos..."),
    "Kies minstens één item.": ("Choose at least one item.", "Wähle mindestens einen Eintrag.", "Choisissez au moins un élément.", "Elige al menos un elemento."),
    "Klaar, maar {n} item(s) mislukt. Je kunt het opnieuw proberen via de geschiedenis.": ("Done, but {n} item(s) failed. You can try again from the history.", "Fertig, aber {n} Eintrag/Einträge fehlgeschlagen. Du kannst es im Verlauf erneut versuchen.", "Terminé, mais {n} élément(s) ont échoué. Vous pouvez réessayer depuis l'historique.", "Listo, pero {n} elemento(s) fallaron. Puedes volver a intentarlo desde el historial."),
    "Niets": ("None", "Keine", "Aucun", "Ninguno"),
    "OPTIES": ("OPTIONS", "OPTIONEN", "OPTIONS", "OPCIONES"),
    "OVER & HULP": ("ABOUT & HELP", "ÜBER & HILFE", "À PROPOS & AIDE", "ACERCA DE & AYUDA"),
    "Ongeldige tijd": ("Invalid time", "Ungültige Zeit", "Heure invalide", "Hora no válida"),
    "Ongeldige tijd. Gebruik bijvoorbeeld 1:30 of 0:45.": ("Invalid time. Use for example 1:30 or 0:45.", "Ungültige Zeit. Verwende zum Beispiel 1:30 oder 0:45.", "Heure invalide. Utilisez par exemple 1:30 ou 0:45.", "Hora no válida. Usa por ejemplo 1:30 o 0:45."),
    "Opnieuw proberen": ("Try again", "Erneut versuchen", "Réessayer", "Reintentar"),
    "Over & licenties": ("About & licenses", "Über & Lizenzen", "À propos & licences", "Acerca de & licencias"),
    "Over Downloader": ("About Downloader", "Über Downloader", "À propos de Downloader", "Acerca de Downloader"),
    "Probleem melden": ("Report a problem", "Problem melden", "Signaler un problème", "Informar de un problema"),
    "Sluiten": ("Close", "Schließen", "Fermer", "Cerrar"),
    "Status": ("Status", "Status", "Statut", "Estado"),
    "Titel, artiest en hoesje in de MP3 zetten": ("Add title, artist and cover to the MP3", "Titel, Künstler und Cover in die MP3 schreiben", "Ajouter titre, artiste et pochette au MP3", "Añadir título, artista y portada al MP3"),
    "Tot": ("To", "Bis", "À", "Hasta"),
    "Van": ("From", "Von", "De", "Desde"),
    "Verwijderen": ("Remove", "Entfernen", "Supprimer", "Quitar"),
    "Voltooide wissen": ("Clear finished", "Fertige entfernen", "Effacer les terminés", "Borrar terminados"),
    "Wachten": ("Waiting", "Wartet", "En attente", "En espera"),
    "Wachtrij": ("Queue", "Warteschlange", "File d'attente", "Cola"),
    "Wachtrij klaar: {ok} gelukt, {fail} mislukt": ("Queue finished: {ok} succeeded, {fail} failed", "Warteschlange fertig: {ok} erfolgreich, {fail} fehlgeschlagen", "File terminée : {ok} réussis, {fail} échoués", "Cola terminada: {ok} correctas, {fail} con error"),
    "bijv. 1:30": ("e.g. 1:30", "z. B. 1:30", "p. ex. 1:30", "p. ej. 1:30"),
    "ca. {size}": ("approx. {size}", "ca. {size}", "env. {size}", "aprox. {size}"),
    "ca. {size} of meer": ("approx. {size} or more", "ca. {size} oder mehr", "env. {size} ou plus", "aprox. {size} o más"),
    "{n} in de wachtrij": ("{n} in the queue", "{n} in der Warteschlange", "{n} dans la file d'attente", "{n} en la cola"),
}


def tr(text, **kw):
    """Vertaalt een Nederlandse tekst naar de gekozen taal (Nederlands = de tekst zelf)."""
    t = text
    if LANG != "nl":
        row, i = TR.get(text), LANG_INDEX.get(LANG)
        if row and i is not None and i < len(row) and row[i]:
            t = row[i]
    if kw:
        try:
            return t.format(**kw)
        except (KeyError, IndexError, ValueError):
            return text.format(**kw)
    return t


def set_language(code):
    global LANG
    LANG = code if code in dict(LANGS) else "nl"


def detect_language():
    """Kiest de taal van Windows als die wordt ondersteund, anders Engels."""
    try:
        code = None
        if os.name == "nt":
            import ctypes
            lid = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0xFF
            code = {0x13: "nl", 0x09: "en", 0x07: "de", 0x0C: "fr", 0x0A: "es"}.get(lid)
        if not code:
            import locale
            loc = (locale.getlocale()[0] or os.environ.get("LANG", "") or "")[:2].lower()
            code = loc if loc in dict(LANGS) else None
        return code or "en"
    except Exception:
        return "en"


def update_tip():
    return (tr("bouw de app opnieuw met build_installer.bat (die haalt de nieuwste versies binnen).")
            if FROZEN else tr("voer 'py -m pip install -U yt-dlp spotdl' uit en start de app opnieuw."))

ICON_B64 = "iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAI5ElEQVR42u2bf4xcVRXHP+fe+2Zmd7a7ZU1sCJQ0Af4yNggxEgMu5YcREiIIbYixImITQ0QxSPzDP4Y1QTEVETH8qkWwNJJWILWmYkKzXX4YRasJxKBiwvIrWkJLW3Z+vnvv8Y830253l3anu/PcNt7kZCez782753vP73OeMMuqVNTcPooKopWKmlMjq4Aro8YLUVYoMswiXILuQ5gwYp4Dtv/bMDY6KlFRub2CjI5KnHnPtLVltdo1WyUA3Pcdf70x9mZVzksSCAFChBh1MfKPMYI1YC2kKYiwO8Zw7013uEen8zYrAJWKutFR8T+4rXH2YLG4oVRgJPXQTCNAEEVUEEFEF93pg6IqiqqggC0mhsRBo8X4wWZz3bfXl17t8DgDgM4/7r41vajU555wluF6I3jAiIjhBFyqGoHYV7LOB/Y16v6ab96V7JoKgnR0fnRU4j23tUaSgt0Bpj9NgxcjDuXEXgIa1SeJdRBraStc8Y31hfEOz5J9QH9yKytMIfxVxA6l3gcRsZxES1VD4pxVDQdiy37s63cxUamQibYqRBM2JdYOpS3vBbGq2fcnCwli05b3ibVD0YRNqlNswI+/5b/Q3283VaveixGns7mHE10COoYyqi+XnavVwtpbfugeky2r1b55hv9LqeA+2kzTKJxcoj8TCA3FJDGNln95+RvuXPf6aY2RxBRWNlpeBbHKyb7ENlperTErXz+tMeIEc3ViDT74SE6nbz7AqcaYmxTExDrrU3O1U5ELfAAiojkovgjUqqBx5vfFvuyvas8REB9ARS5woCt8iChIL32+tA2RT2Hl+YbhZcKh5wm8/57y8h8iUcHYnoMgPkRAVzgiSyOdoKiHTzXQqsPFn7Ocf9nsmnb6mcL2R33mnHsMQAweYKnJwwfTPvnyIJx7oUU1S6xibFP780c+bvjQMiFtdYKX3pPTLEroLeKS6byYjFmRzBCKTI/WQIyiUVF6rAZtnp3Sc3EDzR6h8egRVscAdpjXHu8JwGlOjn+uDCkz1aeXy5EbAoDKlKD0aEh1xCAHAHKVgDmKQK4SkC8AOmegcgRAcwRA5nCdtumklAAWnwTkawS7dBn/l4A8AMixIjNnAMhNAHCaR5NDDqe/xwRB26FwPBklYI7XRc1TAnJ1g3O5Lmc3uFAwZ5nc7EGuTKG5JGlHu7aTVIksmAQskJobSJs6a11PBIIHVzj27zQbSqOe/c5sexOBQklmlNT+dyogoAEKCay5pY/+AclyfjPz6KyDYkkOMTLbWnNTiVZj5v2dskWMypMbGuzfpzg3fzWZvwS0a3jVg8ru8ZQv3to3r59bfubRC9NPPdzg3T2RUp8sSBV5QYxgCFDog93PtjBW+fzN/Ydswgz9PkafWeNM6x8jOAfbf9Fg17Ymg6cIIejiMoLBw+Cw8KddKQNDDa66oUQMmXR0a0tkGrjOwa5fN9n5ZMZ8DIs0FA4pLBkSxrY1KS8RLru2SAjZxMbxSpa18OJYi22PNCgPCiEsbICw4HFACFBeAjs21ykPCp/8dOG4QIjte/7255Qt99co9UkWIR7qci7WSLAdwhX7hV89VGNgSFj5iaQrdYgxu3biH55Nd9cwRkDarbMFrmCbw5HXwlFniMo52PSjKq+94jF2br2/GLOS+TtvRzbeWcW3FOsgBkVZ+L2aI1KvhaK2vzYWNCo/+/4k77wdMOboIKhmzL+/X9nwvUkmD0SSAgSvRyYUC0g96wzR7v64RKhNKvePTnLwvYgxzBrFdUxR2lQeumOSPW8Fin2CD7PXCRaKeqICHUKVEJRCCfbuCTzw3UkaNUXMkRGcTpGcjXdO8torKX3l9sn3cH+qSi69weChr194/Z+ejXdOEvyRp94JmjbfU+WlP6aUlwjB59MbNHkNKXkP5UHh5RdbPHbP5KE2WAyZ3m97pMbzv20wMCh4n9/wVG71AMg6xEuWCr//XZOBIcM1X+kHYOdTDXb8ss7gUsH7fId0ch+EDG0Qnn68xvCHDUPDhi0PVBnoQZQ3p9D7lqvfzX8uqh3MxCmFjRyGInqQC0zpdYp0WaURsGZaBDnHieSprna+keH8QuEp05bNumYi3CV+HMf+jYFiX3ukaf4FkfnLXauhLD/LMbjUkMeUaa2qTPw9xSUy74c5VNA2jNLl4RsD9apy+XX9XHVDecEKlXNZY9vqPH7fJKX+7uuDh4fTBBdj2G/ELVVCp+w2Z/ntuLXPXJe5M+/B9BgEbdcTV322j/Hf1PnPW4FCoevaoApWovr9DtUJsck5wXsV6eIMNdtIs6bsfzdy6hkW5/KTgNqkUj3Yzi267CGoqjqXCD6dcFF5PiE5B613bQ3EZGXsn68/yLXrBhg8xfRcDVShXo1s31Tlvb2Rvv7jKI4qakhIleflq5e/ebGz5Z0htvR42g0i0Gpm0BWKQnd6dHzi71Ml+LYn0OOD0ZqC+FC9xOwdOH08DelLzpShbQi6yadjzBhPCnKomRF7RNp+nnVCsVMW72Kvbd6CM2XSkL60d+D0cbN1qwRVXW9MUUJ7QrHblDeG9mfyIW0/k67Tcwga1ZiiqOr6rVslmEpFzYNPL9tcb+59oegGXdSs/jK9T39Myvs1mG73BkQNvugGXb2594UHn162uVLRbHI/azmxNvX1A1ZKToOGThPypCBAgwYrJZf6+oEYWStTo9HOK2TrLn1jxNqBHaD9Pja9iOTo2HrpOdQ7U3QgtRAmr9jwzBmHX5vrXFQZGXOj46v8jZe8eVHiyk8YKQy3wkGvemK/OClCLNhBF7W1L/XVazbuXL6rw+uM6HdkZMyNj6/yX/rUv84ulJZuSOzASIgN0lAFldCOHkWyeg6L592ybC+KajuuV0RtYstYUyINk+Otxv51jzx71qsdHqcnZIfW6tVb7NatawLAjZfsud6IvRn0PGuKRE2J6lENi/LERSxGHEYSQmwCsjtquHfjzmWPTuftAwE4bBNQEIWK+fKlX1tllCuVcKEqKyAOL06hN/tEmBDsc1HY/vAzPx2D0QgqlQ94ff6/yA5oTxb1W/4AAAAASUVORK5CYII="

# kleuren
SIDE, SIDE_HOVER, SIDE_ACTIVE = "#0d0f14", "#171a23", "#1d2130"
BG, CARD, CARD2, BORDER = "#13151b", "#1c1f29", "#272b39", "#343950"
FG, MUTED = "#eceef4", "#8d93a8"
ACCENT, ACCENT_H = "#7c5cff", "#9277ff"
LOGBG = "#0b0d12"

# (label, waarde): MP3 = kbps, MP4 = hoogte in pixels (0 = beste)
MP3_Q = [("128 kbps (klein)", 128), ("192 kbps (standaard)", 192),
         ("256 kbps (goed)", 256), ("320 kbps (beste)", 320)]
MP4_Q = [("Beste beschikbaar", 0), ("1080p (Full HD)", 1080), ("720p (HD)", 720),
         ("480p", 480), ("360p (klein)", 360)]
STARTS = [("Gemaximaliseerd", "max"), ("Volledig scherm", "full"), ("Normaal venster", "normal")]

DEFAULT_CFG = {"folder": "", "start_mode": "max", "open_after": True,
               "dev": False, "verbose": False, "history": [],
               "update_source": DEFAULT_UPDATE_SOURCE, "auto_update": True, "language": "",
               "tags": True, "sound": True, "cookies_browser": ""}


# ---------------------------------------------------------------- hulpfuncties
def resource_path(name):
    base = getattr(sys, "_MEIPASS", None) or str(Path(__file__).resolve().parent)
    return str(Path(base) / name)


def hide_console():
    """Verbergt het zwarte consolevenster van de exe (alleen als de exe het zelf opende)."""
    if os.name != "nt":
        return
    try:
        import ctypes
        arr = (ctypes.c_uint * 4)()
        if ctypes.windll.kernel32.GetConsoleProcessList(arr, 4) <= 1:
            hwnd = ctypes.windll.kernel32.GetConsoleWindow()
            if hwnd:
                ctypes.windll.user32.ShowWindow(hwnd, 0)
    except Exception:
        pass


def _wrap_popen_init(orig, flag):
    def init(self, *args, **kwargs):
        kwargs["creationflags"] = kwargs.get("creationflags", 0) | flag
        orig(self, *args, **kwargs)
    return init


def install_no_console_popen():
    """Zorgt dat programma's die wij of onze onderdelen starten (ffmpeg, spotDL) geen zwart venster openen."""
    if os.name == "nt" and NOWIN:
        subprocess.Popen.__init__ = _wrap_popen_init(subprocess.Popen.__init__, NOWIN)


def fix_streams(reopen_fds=False):
    """In een exe zonder console zijn stdout/stderr leeg (None). Herstel ze zodat niets crasht."""
    for name, fd, mode in (("stdout", 1, "w"), ("stderr", 2, "w"), ("stdin", 0, "r")):
        if getattr(sys, name, None) is None:
            stream = None
            if reopen_fds:
                try:  # gebruik de pijp die de hoofdapp heeft doorgegeven
                    stream = open(fd, mode, encoding="utf-8", errors="replace", closefd=False,
                                  **({"buffering": 1} if mode == "w" else {}))
                except (OSError, ValueError):
                    stream = None
            setattr(sys, name, stream or open(os.devnull, mode, encoding="utf-8"))


def crash_log(err):
    try:
        path = Path.home() / "downloader-crash.log"
        path.write_text(time.strftime("%Y-%m-%d %H:%M:%S") + "\n" + err, encoding="utf-8")
        return path
    except Exception:
        return None


def open_path(p):
    try:
        if os.name == "nt":
            os.startfile(str(p))
        elif sys.platform == "darwin":
            subprocess.run(["open", str(p)])
        else:
            subprocess.run(["xdg-open", str(p)])
    except Exception:
        pass


def downloads_folder() -> Path:
    """Geeft de echte Downloads-map terug, op elke pc."""
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes

            class GUID(ctypes.Structure):
                _fields_ = [("a", wintypes.DWORD), ("b", wintypes.WORD),
                            ("c", wintypes.WORD), ("d", ctypes.c_ubyte * 8)]

            guid = GUID(0x374DE290, 0x123F, 0x4565,
                        (ctypes.c_ubyte * 8)(0x91, 0x64, 0x39, 0xC4, 0x92, 0x5E, 0x46, 0x7B))
            buf = ctypes.c_wchar_p()
            if ctypes.windll.shell32.SHGetKnownFolderPath(
                    ctypes.byref(guid), 0, None, ctypes.byref(buf)) == 0:
                return Path(buf.value)
        except Exception:
            pass
    return Path.home() / "Downloads"


def load_cfg():
    cfg = dict(DEFAULT_CFG)
    cfg["history"] = []
    try:
        data = json.loads(CONFIG.read_text(encoding="utf-8"))
        cfg.update({k: v for k, v in data.items() if k in DEFAULT_CFG})
    except Exception:
        pass
    if not cfg["folder"] or not Path(cfg["folder"]).exists():
        cfg["folder"] = str(downloads_folder())
    if not str(cfg.get("update_source") or "").strip():
        cfg["update_source"] = DEFAULT_UPDATE_SOURCE
    if cfg.get("language") not in dict(LANGS):
        cfg["language"] = detect_language()
    return cfg


def save_cfg(cfg):
    try:
        CONFIG.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def ensure(module, package):
    """Importeer een module; installeer het pakket eerst als het ontbreekt."""
    try:
        return importlib.import_module(module)
    except ImportError:
        if FROZEN:
            raise RuntimeError(tr("'{package}' zit niet in deze app. Bouw de app opnieuw met build_installer.bat.", package=package))
        r = subprocess.run(
            [sys.executable, "-m", "pip", "install", "-U", package],
            capture_output=True, text=True, creationflags=NOWIN,
        )
        importlib.invalidate_caches()
        try:
            return importlib.import_module(module)
        except ImportError:
            raise RuntimeError(tr("Installeren van '{package}' is mislukt:\n{detail}", package=package, detail=(r.stderr or r.stdout)[-600:]))


def is_spotify(url: str) -> bool:
    return "open.spotify.com" in url or url.startswith("spotify:")


def site_name(url: str) -> str:
    u = url.lower()
    if is_spotify(u):
        return "Spotify"
    host = urlparse(u if "://" in u else "https://" + u).netloc
    for key, name in (("youtube.com", "YouTube"), ("youtu.be", "YouTube"), ("tiktok.com", "TikTok"),
                      ("twitch.tv", "Twitch")):
        if host == key or host.endswith("." + key):
            return name
    return ""


def site_label(url: str) -> str:
    url = url.strip()
    if not url:
        return ""
    name = site_name(url)
    if name:
        return tr("Herkend: {name}", name=name)
    return tr("Andere link (wordt geprobeerd)") if url.lower().startswith("http") else ""


def looks_like_playlist(url: str) -> bool:
    """Is dit een link naar een lijst (afspeellijst, TikTok-profiel, Twitch-video's)?"""
    u = url.strip().lower()
    name = site_name(u)
    path = urlparse(u).path.rstrip("/")
    if name == "YouTube":
        return "list=" in u and "watch?v=" not in u and "youtu.be/" not in u
    if name == "TikTok":
        return "/@" in path and "/video/" not in path and "/photo/" not in path
    if name == "Twitch":
        return path.endswith("/videos") or "/collections" in path
    return False


def find_deno():
    """Zoekt deno (JavaScript-runtime die yt-dlp voor YouTube nodig heeft)."""
    bases = []
    if FROZEN:
        bases += [getattr(sys, "_MEIPASS", None), str(Path(sys.executable).parent)]
    bases.append(str(Path(__file__).resolve().parent))
    for b in bases:
        if b:
            for n in ("deno.exe", "deno"):
                cand = Path(b) / n
                if cand.is_file():
                    return str(cand)
    return shutil.which("deno")


def natural_key(p: Path):
    m = re.match(r"\s*(\d+)", p.name)
    return (int(m.group(1)) if m else 0, p.name)


def unique(path: Path) -> Path:
    p, i = Path(path), 2
    while p.exists():
        p = path.with_name(f"{path.stem} ({i}){path.suffix}")
        i += 1
    return p


def fmt_size(b):
    if b is None:
        return "\u2014"
    for unit in ("B", "KB", "MB", "GB"):
        if b < 1024 or unit == "GB":
            return f"{b:.0f} {unit}" if unit == "B" else f"{b:.1f} {unit}"
        b /= 1024


def fmt_speed(bps):
    return fmt_size(bps) + "/s" if bps else "\u2014"


def fmt_dur(sec):
    if sec is None:
        return "\u2014"
    sec = int(max(sec, 0))
    h, r = divmod(sec, 3600)
    m, s = divmod(r, 60)
    if h:
        return f"{h}{'u' if LANG == 'nl' else 'h'} {m:02d}m"
    return f"{m}m {s:02d}s" if m else f"{s}s"


class DownloadCancelled(BaseException):
    """Wordt gegooid als je op Annuleren klikt. Bewust geen Exception: yt-dlp mag dit niet 'opvangen en doorgaan'."""


def kill_tree(proc):
    """Stopt een proces en alles wat het zelf gestart heeft (zoals ffmpeg)."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, creationflags=NOWIN)
        else:
            proc.kill()
    except Exception:
        pass


def purge_partials(folder, since, extra=()):
    """Verwijdert onafgemaakte restbestanden van deze download (.part, .ytdl, losse deelbestanden).
    Alleen bestanden die tijdens deze download zijn gemaakt, en alleen in de map zelf en de mappen direct daarin."""
    removed = 0
    folder = Path(folder)
    try:
        for f in list(folder.glob("*")) + list(folder.glob("*/*")):
            try:
                if (f.is_file() and f.stat().st_mtime >= since - 2 and (
                        f.suffix.lower() in (".part", ".ytdl", ".temp", ".tmp")
                        or re.search(r"\.f(?:\d+|hls|http|dash)[\w-]*\.\w+$", f.name))):
                    f.unlink()
                    removed += 1
            except OSError:
                pass
    except OSError:
        pass
    for x in extra:
        try:
            if x and Path(x).is_file():
                Path(x).unlink()
                removed += 1
        except OSError:
            pass
    return removed


def merge_files(ffmpeg, files, out, fmt, workdir, quality, log=None, cancel=None, set_proc=None):
    """Voegt alle bestanden samen tot 1 bestand. quality: kbps (mp3) of hoogte (mp4, 0 = 1080)."""
    workdir = Path(workdir)
    names = []
    for i, f in enumerate(files):
        new = workdir / f"m{i:04d}{Path(f).suffix}"
        if Path(f) != new:
            Path(f).rename(new)
        names.append(new.name)
    n = len(names)
    if log:
        log(f"ffmpeg: {n} bestanden samenvoegen tot {Path(out).name} ({fmt}, kwaliteit {quality or 'beste'})")

    h = quality or 1080
    w = int(round(h * 16 / 9 / 2)) * 2
    parts = []
    for i in range(n):
        if fmt == "mp4":
            parts.append(
                f"[{i}:v:0]scale={w}:{h}:force_original_aspect_ratio=decrease,"
                f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p[v{i}]")
        parts.append(f"[{i}:a:0]aresample=44100,aformat=channel_layouts=stereo[a{i}]")
    if fmt == "mp4":
        chain = "".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]"
    else:
        chain = "".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[a]"
    (workdir / "fc.txt").write_text(";\n".join(parts + [chain]), encoding="utf-8")

    def build(option):
        cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error"]
        for nm in names:
            cmd += ["-i", nm]
        cmd += [option, "fc.txt"]
        if fmt == "mp4":
            cmd += ["-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "23", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"]
        else:
            cmd += ["-map", "[a]", "-c:a", "libmp3lame", "-b:a", f"{quality or 192}k"]
        cmd.append(str(out))
        return cmd

    # Nieuwe ffmpeg (7+) gebruikt -/filter_complex, oudere gebruiken -filter_complex_script.
    err = ""
    for option in ("-/filter_complex", "-filter_complex_script"):
        if log:
            log(f"ffmpeg optie: {option}", "debug")
        if cancel and cancel():
            raise DownloadCancelled()
        proc = subprocess.Popen(build(option), cwd=workdir, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, encoding="utf-8", errors="replace", creationflags=NOWIN)
        if set_proc:
            set_proc(proc)
        _out, err = proc.communicate()
        if set_proc:
            set_proc(None)
        if cancel and cancel():
            raise DownloadCancelled()
        if proc.returncode == 0:
            return
        err = err or ""
        if log:
            log(err[-500:], "error")
        if "unrecognized option" not in err.lower():
            break
    raise RuntimeError(tr("Samenvoegen mislukt:\n") + err[-700:])


def clean_notes(text):
    """Haalt de sha256-regel en opmaak uit de release notes en kiest het deel voor de taal van de app.
    Release notes mogen twee delen hebben, gescheiden door een regel met ---: eerst Nederlands, dan Engels."""
    text = re.sub(r"(?im)^[ \t]*(?:sha256\W+[0-9a-f]{64}|yt-dlp:\s*[\w.]+)[ \t]*$", "", text or "")
    parts = [p.strip() for p in re.split(r"(?m)^[ \t]*-{3,}[ \t]*$", text) if p.strip()]
    if not parts:
        return ""
    pick = parts[0] if (LANG == "nl" or len(parts) < 2) else parts[1]
    pick = re.sub(r"(?m)^#+\s*", "", pick).replace("**", "")
    return pick.strip()


def parse_ver(v):
    return tuple(int(x) for x in re.findall(r"\d+", str(v))[:4]) or (0,)


def is_https(u):
    return str(u).lower().startswith("https://")


def http_get(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": f"Downloader/{APP_VERSION}",
                                               "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def normalize_update_source(src):
    """Maakt van een GitHub-link (https://github.com/gebruiker/repo, ook met .git of /releases) 'gebruiker/repo'.
    Andere bronnen, zoals een https-link naar update.json, blijven zoals ze zijn."""
    s = (src or "").strip()
    m = re.match(r"(?i)^(?:https?://)?(?:www\.)?github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?"
                 r"((?:/(?:releases(?:/latest|/tag/[^/\s]+)?|tree/\S*|issues|pulls))?/?)$", s)
    return f"{m.group(1)}/{m.group(2)}" if m else s


def make_manifest(version, sha, base_url):
    """Maakt update.json voor een eigen website. Wordt aangeroepen door build_installer.bat."""
    m = re.search(r"https://[^\s\"']+", base_url or "")
    if not m:
        raise SystemExit("Het adres in website_url.txt moet met https:// beginnen.")
    base = m.group(0).rstrip("/")
    notes_file = Path(f"RELEASE_NOTES_v{version}.md")
    notes = notes_file.read_text(encoding="utf-8-sig") if notes_file.exists() else ""
    data = {"version": version, "url": f"{base}/Downloader-Setup.exe", "sha256": (sha or "").lower(), "notes": notes}
    Path("update.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"update.json gemaakt voor versie {version} ({base}/Downloader-Setup.exe)")


def fetch_update_info(source):
    """Zoekt de nieuwste versie. Geeft {version, url, notes, sha256} terug."""
    source = normalize_update_source(source)
    if source.lower().startswith("http"):
        if not is_https(source):
            raise RuntimeError(tr("De update-bron moet een https-link zijn."))
        data = json.loads(http_get(source).decode("utf-8-sig"))
        return {"version": str(data["version"]).lstrip("vV"), "url": data["url"],
                "notes": data.get("notes", ""), "sha256": (data.get("sha256") or "").lower()}
    repo = source.strip("/ ")
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise RuntimeError(tr("Gebruik de vorm gebruiker/repo (bijvoorbeeld jouwnaam/downloader)."))
    data = json.loads(http_get(f"https://api.github.com/repos/{repo}/releases/latest").decode("utf-8"))
    asset = next((a for a in data.get("assets", [])
                  if a["name"].lower().endswith(".exe") and "setup" in a["name"].lower()), None)
    if not asset:
        raise RuntimeError(tr("In de nieuwste release zit geen Setup.exe."))
    body = data.get("body") or ""
    m = re.search(r"sha256\W+([0-9a-fA-F]{64})", body)
    return {"version": str(data["tag_name"]).lstrip("vV"), "url": asset["browser_download_url"],
            "notes": body, "sha256": m.group(1).lower() if m else ""}


class UpdateCancelled(RuntimeError):
    pass


def download_file(url, dest, progress, cancelled):
    """Downloadt een bestand en geeft de SHA-256 terug."""
    req = urllib.request.Request(url, headers={"User-Agent": f"Downloader/{APP_VERSION}"})
    h = hashlib.sha256()
    with urllib.request.urlopen(req, timeout=30) as r, open(dest, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        got, t0 = 0, time.time()
        while True:
            if cancelled():
                raise UpdateCancelled()
            chunk = r.read(256 * 1024)
            if not chunk:
                break
            f.write(chunk)
            h.update(chunk)
            got += len(chunk)
            progress(got, total, got / max(time.time() - t0, 0.001))
    return h.hexdigest()


PLAT_COLORS = {"YouTube": "#e5322d", "TikTok": "#fe2c55", "Twitch": "#9146ff", "Spotify": "#1db954"}


def looks_like_url(u):
    return u.lower().startswith(("http://", "https://", "spotify:")) and len(u) > 12


def fmt_clock(sec):
    sec = int(sec or 0)
    h, r = divmod(sec, 3600)
    m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def pick_thumb(info):
    """Kiest een miniatuur van redelijke grootte uit de gegevens van yt-dlp."""
    if not info:
        return None
    if info.get("thumbnail"):
        return info["thumbnail"]
    thumbs = [x for x in (info.get("thumbnails") or []) if x.get("url")]
    if not thumbs:
        return None
    sized = [x for x in thumbs if x.get("width") and x["width"] <= 800]
    return (max(sized, key=lambda x: x["width"]) if sized else thumbs[-1])["url"]


def parse_clock(text):
    """"1:30" -> 90.0 ; leeg -> None ; ongeldig -> ValueError."""
    t = (text or "").strip()
    if not t:
        return None
    parts = t.split(":")
    if len(parts) > 3 or not all(re.fullmatch(r"\d+(\.\d+)?", x) for x in parts):
        raise ValueError(t)
    secs = 0.0
    for x in parts:
        secs = secs * 60 + float(x)
    return secs


def ranges_string(nums):
    """[1,2,3,7] -> "1-3,7" (de notatie die yt-dlp voor playlist_items gebruikt)."""
    nums, out, i = sorted(set(nums)), [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        out.append(str(nums[i]) if i == j else f"{nums[i]}-{nums[j]}")
        i = j + 1
    return ",".join(out)


VIDEO_BPS = {360: 0.75e6, 480: 1.2e6, 720: 2.5e6, 1080: 4.5e6, 1440: 9e6, 2160: 16e6}
AUDIO_BPS = 130e3


def compact_formats(info):
    """Houdt van de formaten van yt-dlp alleen over wat nodig is om de grootte te schatten."""
    dur, out = info.get("duration"), []
    for f in info.get("formats") or []:
        v = f.get("vcodec") not in (None, "none")
        a = f.get("acodec") not in (None, "none")
        if not (v or a):
            continue  # o.a. storyboards
        size, exact = f.get("filesize") or f.get("filesize_approx"), True
        if not size:
            tbr = f.get("tbr") or ((f.get("vbr") or 0) + (f.get("abr") or 0)) or 0
            size, exact = (tbr * 125.0 * dur if (tbr and dur) else None), False
        out.append({"h": f.get("height") or 0, "v": v, "a": a, "b": float(size) if size else None,
                    "x": exact, "tbr": f.get("tbr") or 0})
    return out


def heuristic_bytes(dur, fmt, quality):
    """Grove schatting als er geen formaten bekend zijn (bijvoorbeeld bij afspeellijsten)."""
    if not dur:
        return None
    if fmt == "mp3":
        return dur * quality * 125.0
    h = quality or 1080
    bps = VIDEO_BPS[min((k for k in sorted(VIDEO_BPS) if k >= h), default=2160)]
    return dur * (bps + AUDIO_BPS) / 8


def estimate_video(fmts, dur, fmt, quality):
    """Geschatte grootte in bytes van het bestand dat je krijgt: (bytes, nauwkeurig) of (None, False)."""
    if fmt == "mp3":
        return (dur * quality * 125.0, True) if dur else (None, False)
    limit = quality or 10 ** 6
    vids = [f for f in fmts if f["v"] and not f["a"]]
    vids = [f for f in vids if f["h"] <= limit] or vids
    auds = [f for f in fmts if f["a"] and not f["v"]]
    combos = [f for f in fmts if f["v"] and f["a"]]
    combos = [f for f in combos if f["h"] <= limit] or combos

    def best(lst, key):
        return max(lst, key=key) if lst else None
    bv = best(vids, lambda f: (f["h"], f["tbr"], f["b"] or 0))
    ba = best(auds, lambda f: (f["tbr"], f["b"] or 0))
    bc = best(combos, lambda f: (f["h"], f["tbr"], f["b"] or 0))
    parts = [bv, ba] if (bv and ba) else ([bc] if bc else ([bv] if bv else []))
    if parts and all(p["b"] for p in parts):
        return sum(p["b"] for p in parts), all(p["x"] for p in parts)
    return None, False


def estimate_total(pv, fmt, quality, selected=None, trim=None):
    """Schat de totale grootte voor een voorbeeld: (bytes, nauwkeurig, onvolledig) of None."""
    if not pv or pv.get("live") or pv.get("error"):
        return None
    if pv.get("kind") == "video":
        dur = pv.get("dur")
        b, exact = estimate_video(pv.get("fm") or [], dur, fmt, quality)
        if b is None:
            b, exact = heuristic_bytes(dur, fmt, quality), False
        if b is not None and trim and dur:
            start, end = trim
            eff = max(0.0, (min(end, dur) if end else dur) - (start or 0))
            b, exact = b * eff / dur, False
        return None if b is None else (b, exact, False)
    if pv.get("kind") == "playlist":
        total, missing = 0.0, 0
        for e in pv.get("entries") or []:
            if selected is not None and e["i"] not in selected:
                continue
            b = heuristic_bytes(e.get("dur"), fmt, quality)
            if b is None:
                missing += 1
            else:
                total += b
        beyond = selected is None and (pv.get("total") or 0) > len(pv.get("entries") or [])
        return (total, False, missing > 0 or beyond) if total else None
    return None


def size_text(est):
    if not est or est[0] is None:
        return ""
    b, exact, partial = est
    s_ = fmt_size(b)
    if partial:
        return tr("ca. {size} of meer", size=s_)
    return s_ if exact else tr("ca. {size}", size=s_)


def build_preview(info, url):
    """Maakt van de gegevens van yt-dlp een compact voorbeeld voor de voorbeeldkaart."""
    if not info:
        raise RuntimeError(tr("Geen informatie gevonden."))
    name = site_name(url) or (info.get("extractor_key") or "Website")
    color = PLAT_COLORS.get(name, ACCENT)
    who = info.get("uploader") or info.get("channel") or info.get("creator") or ""
    entries = info.get("entries")
    if entries is not None:
        listed = list(itertools.islice(entries, 100))
        items = [e for e in listed if e]
        pl_entries = [{"i": i, "title": (e.get("title") or e.get("id") or "?"), "dur": e.get("duration")}
                      for i, e in enumerate(listed, 1) if e]
        total = info.get("playlist_count")
        n = total or len(items)
        more = "+" if (not total and len(items) >= 100) else ""
        meta = tr("Afspeellijst  \u00b7  {n}{more} items", n=n, more=more) + (f"  \u00b7  {who}" if who else "")
        return {"kind": "playlist", "platform": name, "color": color, "live": False,
                "title": info.get("title") or tr("Afspeellijst"), "meta": meta,
                "entries": pl_entries, "total": total or len(pl_entries),
                "thumb": pick_thumb(info) or (pick_thumb(items[0]) if items else None)}
    live = bool(info.get("is_live") or info.get("live_status") == "is_live")
    parts = [x for x in (who, fmt_clock(info["duration"]) if info.get("duration") else "") if x]
    meta = tr("LIVE  \u00b7  livestreams worden niet ondersteund") if live else "  \u00b7  ".join(parts)
    return {"kind": "live" if live else "video", "platform": name, "color": color, "live": live,
            "title": info.get("title") or info.get("fulltitle") or url, "meta": meta,
            "dur": info.get("duration"), "fm": compact_formats(info),
            "thumb": pick_thumb(info)}


def spotify_preview(url):
    """Voorbeeld voor een Spotify-link via de openbare oEmbed-dienst (geen account nodig)."""
    if url.startswith("spotify:"):
        parts = url.split(":")
        if len(parts) >= 3:
            url = f"https://open.spotify.com/{parts[1]}/{parts[2]}"
    data = json.loads(http_get("https://open.spotify.com/oembed?url=" + quote(url, safe="")).decode("utf-8"))
    kind = next((k for k in ("track", "album", "playlist", "artist") if f"/{k}/" in url), "")
    label = {"track": tr("Nummer"), "album": tr("Album"), "playlist": tr("Afspeellijst"), "artist": tr("Artiest")}.get(kind, "")
    return {"kind": "spotify", "platform": "Spotify", "color": PLAT_COLORS["Spotify"], "live": False,
            "title": data.get("title") or "Spotify", "meta": (label + "  \u00b7  " if label else "") + tr("via Spotify"),
            "thumb": data.get("thumbnail_url")}


def http_get_bytes(url, limit=6 * 1024 * 1024, timeout=10):
    req = urllib.request.Request(url, headers={"User-Agent": f"Downloader/{APP_VERSION}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read(limit + 1)
    if len(data) > limit:
        raise RuntimeError("Afbeelding te groot.")
    return data


class YtLogger:
    """Stuurt de meldingen van yt-dlp door naar het logvenster (dev mode)."""

    def __init__(self, app):
        self.app = app

    def debug(self, msg):
        if msg.startswith("[debug] "):
            self.app.log(msg[8:], "debug")
        else:
            self.app.log(msg, "info")

    def info(self, msg):
        self.app.log(msg, "info")

    def warning(self, msg):
        self.app.log(msg, "warn")

    def error(self, msg):
        self.app._yt_errors += 1
        self.app.log(msg, "error")


# ------------------------------------------------------------------- widgets
class Segmented(tk.Frame):
    """Schakelaar met een paar opties naast elkaar (zoals MP3 | MP4)."""

    def __init__(self, parent, var, options, command=None):
        super().__init__(parent, bg=CARD2, padx=3, pady=3)
        self.var, self.command, self.btns = var, command, {}
        for text, val in options:
            b = tk.Label(self, text=text, font=("Segoe UI Semibold", 10), padx=18, pady=7, cursor="hand2")
            b.pack(side="left")
            b.bind("<Button-1>", lambda e, v=val: self.select(v))
            self.btns[val] = b
        self.refresh()

    def select(self, val):
        self.var.set(val)
        self.refresh()
        if self.command:
            self.command()

    def refresh(self):
        for val, b in self.btns.items():
            on = self.var.get() == val
            b.config(bg=ACCENT if on else CARD2, fg="white" if on else MUTED)


class NavItem(tk.Frame):
    """Knop in de zijbalk."""

    def __init__(self, parent, text, glyph, command):
        super().__init__(parent, bg=SIDE, cursor="hand2")
        self.cmd, self.active = command, False
        self.bar = tk.Frame(self, width=4, bg=SIDE)
        self.bar.pack(side="left", fill="y")
        self.lbl = tk.Label(self, text=f"{glyph}   {text}", bg=SIDE, fg=MUTED, anchor="w",
                            font=("Segoe UI Semibold", 11), padx=14, pady=11, cursor="hand2")
        self.lbl.pack(side="left", fill="x", expand=True)
        for w in (self, self.lbl, self.bar):
            w.bind("<Button-1>", lambda e: self.cmd())
            w.bind("<Enter>", lambda e: self.paint(True))
            w.bind("<Leave>", lambda e: self.paint(False))

    def paint(self, hover=False):
        bg = SIDE_ACTIVE if self.active else (SIDE_HOVER if hover else SIDE)
        self.config(bg=bg)
        self.lbl.config(bg=bg, fg=FG if (self.active or hover) else MUTED)
        self.bar.config(bg=ACCENT if self.active else bg)

    def set_active(self, on):
        self.active = on
        self.paint()


def apply_style(root, scale):
    st = ttk.Style(root)
    st.theme_use("clam")
    st.configure(".", background=BG, foreground=FG, font=("Segoe UI", 10),
                 bordercolor=BORDER, lightcolor=BG, darkcolor=BG, troughcolor=CARD2)
    st.configure("TFrame", background=BG)
    st.configure("Card.TFrame", background=CARD)
    st.configure("Title.TLabel", background=BG, foreground=FG, font=("Segoe UI Semibold", 22))
    st.configure("Sub.TLabel", background=BG, foreground=MUTED, font=("Segoe UI", 10))
    st.configure("CardSub.TLabel", background=CARD, foreground=MUTED, font=("Segoe UI", 10))
    st.configure("Card.TLabel", background=CARD, foreground=FG)
    st.configure("Cap.TLabel", background=CARD, foreground=MUTED, font=("Segoe UI Semibold", 8))
    st.configure("TEntry", fieldbackground=CARD2, foreground=FG, insertcolor=FG,
                 bordercolor=BORDER, lightcolor=CARD2, darkcolor=CARD2, padding=6)
    st.map("TEntry", fieldbackground=[("readonly", CARD2)], foreground=[("readonly", FG)],
           bordercolor=[("focus", ACCENT)])
    st.configure("TCombobox", fieldbackground=CARD2, background=CARD2, foreground=FG,
                 arrowcolor=FG, bordercolor=BORDER, lightcolor=CARD2, darkcolor=CARD2, padding=6)
    st.map("TCombobox", fieldbackground=[("readonly", CARD2)], foreground=[("readonly", FG)],
           selectbackground=[("readonly", CARD2)], selectforeground=[("readonly", FG)],
           background=[("active", CARD2)])
    root.option_add("*TCombobox*Listbox.background", CARD2)
    root.option_add("*TCombobox*Listbox.foreground", FG)
    root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
    root.option_add("*TCombobox*Listbox.selectForeground", "white")
    st.configure("Accent.TButton", background=ACCENT, foreground="white", borderwidth=0,
                 font=("Segoe UI Semibold", 12), padding=13, focuscolor=ACCENT)
    st.map("Accent.TButton", background=[("disabled", "#3a3e52"), ("active", ACCENT_H)],
           foreground=[("disabled", MUTED)])
    st.configure("Ghost.TButton", background=CARD2, foreground=FG, borderwidth=0, padding=8,
                 focuscolor=CARD2)
    st.map("Ghost.TButton", background=[("active", BORDER)])
    st.configure("Cancel.TButton", background="#3a2230", foreground="#ff9a9a", borderwidth=0,
                 font=("Segoe UI Semibold", 12), padding=13, focuscolor="#3a2230")
    st.map("Cancel.TButton", background=[("disabled", "#2a2530"), ("active", "#4d2b3d")],
           foreground=[("disabled", MUTED)])
    st.configure("Card.TCheckbutton", background=CARD, foreground=FG, focuscolor=CARD)
    st.map("Card.TCheckbutton", background=[("active", CARD)],
           indicatorcolor=[("selected", ACCENT), ("!selected", CARD2)])
    st.configure("Accent.Horizontal.TProgressbar", troughcolor=CARD2, background=ACCENT,
                 bordercolor=CARD2, lightcolor=ACCENT, darkcolor=ACCENT, thickness=int(12 * scale))
    st.configure("Tile.TFrame", background=CARD2)
    st.configure("TileCap.TLabel", background=CARD2, foreground=MUTED, font=("Segoe UI Semibold", 8))
    st.configure("TileVal.TLabel", background=CARD2, foreground=FG, font=("Segoe UI Semibold", 11))
    st.configure("Treeview", background=CARD, fieldbackground=CARD, foreground=FG,
                 bordercolor=CARD, borderwidth=0, rowheight=int(30 * scale))
    st.configure("Treeview.Heading", background=CARD2, foreground=MUTED, relief="flat",
                 font=("Segoe UI Semibold", 9), padding=6)
    st.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", "white")])
    st.map("Treeview.Heading", background=[("active", CARD2)])
    st.configure("Vertical.TScrollbar", background=BORDER, troughcolor=CARD, bordercolor=CARD,
                 arrowcolor=MUTED, lightcolor=BORDER, darkcolor=BORDER, gripcount=0)
    st.map("Vertical.TScrollbar", background=[("active", MUTED), ("!active", BORDER)],
           lightcolor=[("active", MUTED), ("!active", BORDER)],
           darkcolor=[("active", MUTED), ("!active", BORDER)])


# ------------------------------------------------------------------------ app
class App:
    def __init__(self, root):
        self.root = root
        self.cfg = load_cfg()
        set_language(self.cfg.get("language"))
        self.logs = []
        self.ytdlp = None
        self.ffmpeg = None
        self._verbose = False
        self.current = "download"
        self.scale = root.winfo_fpixels("1i") / 96.0
        S = self.S

        root.title("Downloader")
        root.configure(bg=BG)
        apply_style(root, self.scale)
        root.minsize(S(1000), S(640))
        root.geometry(f"{S(1180)}x{S(760)}")
        self.icon = self.logo = None
        try:
            self.icon = tk.PhotoImage(data=ICON_B64)
            root.iconphoto(True, self.icon)
            self.logo = self.icon.subsample(2, 2)
        except Exception:
            pass
        try:
            ico = resource_path("icon.ico")
            if os.name == "nt" and os.path.exists(ico):
                root.iconbitmap(default=ico)
        except Exception:
            pass

        self.url = tk.StringVar()
        self.fmt = tk.StringVar(value="mp3")
        self.qvar = tk.StringVar()
        self.playlist = tk.BooleanVar(value=False)
        self.merge = tk.BooleanVar(value=False)
        self.folder = tk.StringVar(value=self.cfg["folder"])
        self.status = tk.StringVar(value=tr("Plak een link en klik op Downloaden."))
        self.devvar = tk.BooleanVar(value=bool(self.cfg["dev"]))
        self.verbose = tk.BooleanVar(value=bool(self.cfg["verbose"]))
        self.openvar = tk.BooleanVar(value=bool(self.cfg["open_after"]))
        self.simulate = tk.BooleanVar(value=False)
        self.autoscroll = tk.BooleanVar(value=True)
        self.stat_vars = {k: tk.StringVar(value="\u2014") for k in ("speed", "eta", "size", "elapsed")}
        self.eta_cap = tk.StringVar(value="ETA")
        self._t0 = time.time()
        self.running = False
        self.cancel_event = threading.Event()
        self.cur_proc = None
        self._cancel_delete = None
        self.updsrc = tk.StringVar(value=self.cfg.get("update_source", ""))
        self.autoupd = tk.BooleanVar(value=bool(self.cfg.get("auto_update", True)))
        self.upd_status = tk.StringVar(value="")
        self._pending = None
        self.platform = tk.StringVar(value="")
        self._prep_lock = threading.Lock()
        self._prev_after = None
        self._prev_token = 0
        self._prev_url = ""
        self._prev_data = None
        self._thumb_ref = None
        self.thumb_size = (self.S(176), self.S(99))
        self._est = None
        self.sel_items = None
        self.queue = []
        self._qlock = threading.Lock()
        self._job_ids = itertools.count(1)
        self.worker_alive = False
        self._ticking = False
        self._batch = {"done": 0, "fail": 0, "cancel": 0}
        self.queue_note = tk.StringVar(value="")
        self._scroll_canvases = {}
        self.trim_from = tk.StringVar()
        self.trim_to = tk.StringVar()
        self.tagsvar = tk.BooleanVar(value=bool(self.cfg.get("tags", True)))
        self.soundvar = tk.BooleanVar(value=bool(self.cfg.get("sound", True)))
        self.cookievar = tk.StringVar(value=tr(dict(COOKIE_BROWSERS).get(self.cfg.get("cookies_browser", ""), "Geen")))
        self._yt_errors = 0
        self._got_file = False
        self.url.trace_add("write", lambda *a: self.platform.set(site_label(self.url.get())))
        self.startvar = tk.StringVar(value=tr({v: l for l, v in STARTS}.get(self.cfg["start_mode"], STARTS[0][0])))
        self.langvar = tk.StringVar(value=dict(LANGS).get(LANG, "Nederlands"))

        # zijbalk + hoofdgedeelte
        self.side = tk.Frame(root, bg=SIDE, width=S(230))
        self.side.pack(side="left", fill="y")
        self.side.pack_propagate(False)
        self.main = ttk.Frame(root)
        self.main.pack(side="left", fill="both", expand=True)
        self.build_sidebar()

        self.pages = {}
        self.build_download_page()
        self.build_history_page()
        self.build_queue_page()
        self.build_settings_page()
        self.build_dev_page()
        self.rebuild_nav()
        self.show("download")

        root.bind("<F11>", self.toggle_fullscreen)
        root.bind("<Escape>", lambda e: root.attributes("-fullscreen", False))
        root.bind("<Control-Shift-D>", lambda e: self.toggle_dev_key())
        root.bind("<Control-Shift-d>", lambda e: self.toggle_dev_key())
        root.bind("<Return>", lambda e: self.current == "download" and self.start())
        self.apply_start_mode()
        import telefoon
        telefoon.start(self, MP3_Q, MP4_Q, looks_like_playlist)
        self.log(f"Downloader {APP_VERSION} gestart ({'exe' if FROZEN else 'script'}).")
        if FROZEN and self.cfg.get("auto_update", True):
            root.after(4000, lambda: self.check_updates(manual=False))

    def S(self, n):
        return int(n * self.scale)

    # ----------------------------------------------------------- opbouw: zijbalk
    def build_sidebar(self):
        S = self.S
        top = tk.Frame(self.side, bg=SIDE)
        top.pack(fill="x", padx=S(18), pady=(S(22), S(18)))
        if self.logo:
            tk.Label(top, image=self.logo, bg=SIDE).pack(side="left")
        tk.Label(top, text="Downloader", bg=SIDE, fg=FG, font=("Segoe UI Semibold", 15)).pack(
            side="left", padx=10)
        self.nav_box = tk.Frame(self.side, bg=SIDE)
        self.nav_box.pack(fill="x")

        bottom = tk.Frame(self.side, bg=SIDE)
        bottom.pack(side="bottom", fill="x", padx=S(16), pady=S(16))
        self.upd_btn = ttk.Button(bottom, text=tr("Update beschikbaar"), style="Accent.TButton",
                                  command=lambda: self._pending and self.prompt_update(self._pending))
        self.fs_btn = ttk.Button(bottom, text=tr("Volledig scherm  (F11)"), style="Ghost.TButton",
                                 command=self.toggle_fullscreen)
        self.fs_btn.pack(fill="x")
        tk.Label(bottom, text=tr("Versie {v}", v=APP_VERSION), bg=SIDE, fg=MUTED, font=("Segoe UI", 8)).pack(
            pady=(10, 0))

    def rebuild_nav(self):
        for w in self.nav_box.winfo_children():
            w.destroy()
        self.nav = {}
        items = [("download", tr("Downloaden"), "\u2b07"), ("queue", tr("Wachtrij"), "\u2261"),
                 ("history", tr("Geschiedenis"), "\u2630"),
                 ("settings", tr("Instellingen"), "\u2699")]
        if self.devvar.get():
            items.append(("dev", tr("Dev mode"), "\u2692"))
        for key, text, glyph in items:
            it = NavItem(self.nav_box, text, glyph, lambda k=key: self.show(k))
            it.pack(fill="x", pady=1)
            self.nav[key] = it
        if self.current in self.nav:
            self.nav[self.current].set_active(True)
        self.refresh_queue_ui()

    def show(self, name):
        if name == "dev" and not self.devvar.get():
            name = "download"
        self.current = name
        for n, p in self.pages.items():
            p.pack_forget()
        self.pages[name].pack(fill="both", expand=True)
        for k, it in self.nav.items():
            it.set_active(k == name)
        if name == "history":
            self.refresh_history()

    # ------------------------------------------------------- opbouw: hulpjes
    def page(self, name, title, subtitle):
        S = self.S
        p = ttk.Frame(self.main)
        head = ttk.Frame(p)
        head.pack(fill="x", padx=S(32), pady=(S(26), S(14)))
        ttk.Label(head, text=title, style="Title.TLabel").pack(side="left", anchor="w")
        ttk.Label(head, text=subtitle, style="Sub.TLabel").pack(side="left", anchor="s", padx=14, pady=(0, 5))
        if name == "dev":
            tk.Label(head, text=" DEV MODE ", bg=ACCENT, fg="white",
                     font=("Segoe UI Semibold", 9)).pack(side="right")
        p.head = head
        self.pages[name] = p
        return p

    def centered(self, parent, maxw):
        S = self.S
        col = ttk.Frame(parent)
        col.pack(fill="x", anchor="n", padx=S(32))

        def on_cfg(e):
            pad = max((e.width - S(maxw)) // 2, S(32))
            col.pack_configure(padx=pad)
            if getattr(parent, "head", None) is not None:
                parent.head.pack_configure(padx=pad)
        parent.bind("<Configure>", on_cfg)
        return col

    def card(self, parent, pady=(0, 12)):
        f = ttk.Frame(parent, style="Card.TFrame", padding=self.S(16))
        f.pack(fill="x", pady=pady)
        return f

    # ------------------------------------------------------ pagina: downloaden
    def build_download_page(self):
        S = self.S
        p = self.page("download", tr("Nieuwe download"), tr("YouTube, Spotify, TikTok & Twitch naar MP3 of MP4"))
        inner, bind_scroll = self.scrollable(p, "download")
        col = self.centered(inner, 800)
        bind_scroll()

        c1 = self.card(col)
        cap = ttk.Frame(c1, style="Card.TFrame")
        cap.pack(fill="x")
        ttk.Label(cap, text=tr("LINK"), style="Cap.TLabel").pack(side="left")
        ttk.Label(cap, textvariable=self.platform, style="Cap.TLabel", foreground=ACCENT_H).pack(side="right")
        r = ttk.Frame(c1, style="Card.TFrame")
        r.pack(fill="x", pady=(8, 0))
        self.entry = ttk.Entry(r, textvariable=self.url, font=("Segoe UI", 11))
        self.entry.pack(side="left", fill="x", expand=True, ipady=4)
        ttk.Button(r, text=tr("Plakken"), style="Ghost.TButton", command=self.paste).pack(side="left", padx=(8, 0))
        self.link_card = c1

        # voorbeeldkaart: verborgen tot er een geldige link is
        self.prev_card = ttk.Frame(col, style="Card.TFrame", padding=S(12))
        box = tk.Frame(self.prev_card, bg=CARD2, width=self.thumb_size[0], height=self.thumb_size[1])
        box.pack(side="left")
        box.pack_propagate(False)
        self.prev_img = tk.Label(box, bg=CARD2, fg=MUTED, font=("Segoe UI", 9))
        self.prev_img.pack(fill="both", expand=True)
        pinfo = ttk.Frame(self.prev_card, style="Card.TFrame")
        pinfo.pack(side="left", fill="both", expand=True, padx=(S(14), 0))
        self.prev_badge = tk.Label(pinfo, text="", bg=ACCENT, fg="white", font=("Segoe UI Semibold", 8),
                                   padx=8, pady=2)
        self.prev_badge.pack(anchor="w")
        self.prev_title = tk.Label(pinfo, text="", bg=CARD, fg=FG, font=("Segoe UI Semibold", 12),
                                   anchor="w", justify="left", wraplength=S(480))
        self.prev_title.pack(anchor="w", pady=(8, 2), fill="x")
        self.prev_meta = tk.Label(pinfo, text="", bg=CARD, fg=MUTED, font=("Segoe UI", 10),
                                  anchor="w", justify="left", wraplength=S(480))
        self.prev_meta.pack(anchor="w", fill="x")
        self.prev_size = tk.Label(pinfo, text="", bg=CARD, fg=ACCENT_H, font=("Segoe UI Semibold", 10),
                                  anchor="w", justify="left")
        self.prev_size.pack(anchor="w", fill="x", pady=(6, 0))
        self.prev_sel = tk.Label(pinfo, text="", bg=CARD, fg=MUTED, font=("Segoe UI", 9), anchor="w")
        self.prev_sel.pack(anchor="w", fill="x")
        self.items_btn = ttk.Button(pinfo, text=tr("Kies items..."), style="Ghost.TButton", command=self.choose_items)
        pinfo.bind("<Configure>", lambda e: (self.prev_title.config(wraplength=max(e.width - 10, 120)),
                                             self.prev_meta.config(wraplength=max(e.width - 10, 120))))

        c2 = self.card(col)
        c2.columnconfigure(1, weight=1)
        left = ttk.Frame(c2, style="Card.TFrame")
        left.grid(row=0, column=0, sticky="w")
        ttk.Label(left, text=tr("FORMAAT"), style="Cap.TLabel").pack(anchor="w")
        Segmented(left, self.fmt, [(tr("MP3  audio"), "mp3"), (tr("MP4  video"), "mp4")],
                  self.on_format).pack(anchor="w", pady=(8, 0))
        right = ttk.Frame(c2, style="Card.TFrame")
        right.grid(row=0, column=1, sticky="e", padx=(16, 0))
        ttk.Label(right, text=tr("KWALITEIT"), style="Cap.TLabel").pack(anchor="w")
        self.qcombo = ttk.Combobox(right, textvariable=self.qvar, state="readonly", width=24)
        self.qcombo.pack(anchor="w", pady=(8, 0), ipady=4)
        self.on_format()
        self.qcombo.bind("<<ComboboxSelected>>", lambda e: self.refresh_estimate())

        c3 = self.card(col)
        ttk.Checkbutton(c3, text=tr("Hele afspeellijst downloaden"), variable=self.playlist,
                        style="Card.TCheckbutton", command=self.schedule_preview).pack(anchor="w")
        ttk.Checkbutton(c3, text=tr("Afspeellijst samenvoegen tot 1 bestand"), variable=self.merge,
                        style="Card.TCheckbutton").pack(anchor="w", pady=(6, 14))
        ttk.Label(c3, text=tr("ALLEEN EEN DEEL (OPTIONEEL)"), style="Cap.TLabel").pack(anchor="w")
        trow = ttk.Frame(c3, style="Card.TFrame")
        trow.pack(anchor="w", pady=(6, 14))
        ttk.Label(trow, text=tr("Van"), style="Card.TLabel").pack(side="left")
        ttk.Entry(trow, textvariable=self.trim_from, width=9).pack(side="left", padx=(6, 14), ipady=2)
        ttk.Label(trow, text=tr("Tot"), style="Card.TLabel").pack(side="left")
        ttk.Entry(trow, textvariable=self.trim_to, width=9).pack(side="left", padx=(6, 14), ipady=2)
        ttk.Label(trow, text=tr("bijv. 1:30"), style="CardSub.TLabel").pack(side="left")
        self.trim_from.trace_add("write", lambda *a: self.refresh_estimate())
        self.trim_to.trace_add("write", lambda *a: self.refresh_estimate())
        ttk.Label(c3, text=tr("OPSLAAN IN"), style="Cap.TLabel").pack(anchor="w")
        fr = ttk.Frame(c3, style="Card.TFrame")
        fr.pack(fill="x", pady=(8, 0))
        ttk.Entry(fr, textvariable=self.folder, state="readonly").pack(
            side="left", fill="x", expand=True, ipady=4)
        ttk.Button(fr, text=tr("Kies map"), style="Ghost.TButton", command=self.choose_folder).pack(
            side="left", padx=(8, 0))
        nas = ttk.Button(fr, text="NAS", style="Ghost.TButton", command=self.use_nas)
        nas.pack(side="left", padx=(8, 0))
        nas.bind("<Button-3>", lambda e: self.use_nas(True))  # rechtsklik: andere NAS-map

        brow = ttk.Frame(col)
        brow.pack(fill="x", pady=(4, 14))
        self.btn = ttk.Button(brow, text=tr("Downloaden"), style="Accent.TButton", command=self.start)
        self.btn.pack(side="left", fill="x", expand=True)
        import via_thuis
        home = ttk.Button(brow, text="Via thuis", style="Ghost.TButton", command=lambda: via_thuis.send(self))
        home.pack(side="left", padx=(8, 0))
        home.bind("<Button-3>", lambda e: via_thuis.send(self, True))  # rechtsklik: adres wijzigen
        ttk.Button(brow, text="NAS-status", style="Ghost.TButton",
                   command=lambda: via_thuis.status(self)).pack(side="left", padx=(8, 0))
        self.cancel_btn = ttk.Button(brow, text=tr("Annuleren"), style="Cancel.TButton", command=self.cancel_download)

        c4 = self.card(col, pady=(0, 0))
        self.bar = ttk.Progressbar(c4, style="Accent.Horizontal.TProgressbar",
                                   mode="determinate", maximum=100)
        self.bar.pack(fill="x")
        tiles = ttk.Frame(c4, style="Card.TFrame")
        tiles.pack(fill="x", pady=(14, 0))
        for i in range(4):
            tiles.columnconfigure(i, weight=1, uniform="tile")
        for i, (cap, var) in enumerate(((tr("SNELHEID"), self.stat_vars["speed"]), (None, self.stat_vars["eta"]),
                                        (tr("GEDOWNLOAD"), self.stat_vars["size"]),
                                        (tr("VERSTREKEN"), self.stat_vars["elapsed"]))):
            t = ttk.Frame(tiles, style="Tile.TFrame", padding=S(12))
            t.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 8, 0))
            if cap is None:
                ttk.Label(t, textvariable=self.eta_cap, style="TileCap.TLabel").pack(anchor="w")
            else:
                ttk.Label(t, text=cap, style="TileCap.TLabel").pack(anchor="w")
            ttk.Label(t, textvariable=var, style="TileVal.TLabel").pack(anchor="w", pady=(4, 0))
        self.status_lbl = ttk.Label(c4, textvariable=self.status, style="CardSub.TLabel", wraplength=S(700))
        self.status_lbl.pack(anchor="w", pady=(10, 0))
        ttk.Label(c4, textvariable=self.queue_note, style="CardSub.TLabel", foreground=ACCENT_H).pack(anchor="w")
        c4.bind("<Configure>", lambda e: self.status_lbl.config(wraplength=max(e.width - S(40), 200)))
        self.entry.focus()
        self.url.trace_add("write", self.schedule_preview)

    # ----------------------------------------------------- pagina: geschiedenis
    def build_history_page(self):
        S = self.S
        p = self.page("history", tr("Geschiedenis"), tr("Je laatste downloads"))
        body = ttk.Frame(p)
        body.pack(fill="both", expand=True, padx=S(32), pady=(0, S(24)))
        bar = ttk.Frame(body)
        bar.pack(side="bottom", fill="x", pady=(12, 0))
        ttk.Button(bar, text=tr("Opnieuw gebruiken"), style="Ghost.TButton", command=self.reuse_history).pack(side="left")
        ttk.Button(bar, text=tr("Opnieuw proberen"), style="Ghost.TButton", command=self.retry_history).pack(side="left", padx=8)
        ttk.Button(bar, text=tr("Open map"), style="Ghost.TButton", command=self.open_history_dir).pack(side="left")
        ttk.Button(bar, text=tr("Geschiedenis wissen"), style="Ghost.TButton", command=self.clear_history).pack(side="right")

        wrap = ttk.Frame(body, style="Card.TFrame")
        wrap.pack(fill="both", expand=True)
        cols = ("tijd", "titel", "fmt", "res")
        self.tree = ttk.Treeview(wrap, columns=cols, show="headings", selectmode="browse")
        for c, t, w, a in (("tijd", tr("Tijd"), 150, "w"), ("titel", tr("Titel of link"), 520, "w"),
                           ("fmt", tr("Formaat"), 130, "w"), ("res", tr("Resultaat"), 110, "w")):
            self.tree.heading(c, text=t, anchor="w")
            self.tree.column(c, width=S(w), anchor=a, stretch=(c == "titel"))
        sb = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda e: self.reuse_history())

    def refresh_history(self):
        self.tree.delete(*self.tree.get_children())
        hist = self.cfg["history"]
        for i in range(len(hist) - 1, -1, -1):
            h = hist[i]
            self.tree.insert("", "end", iid=str(i), values=(
                h.get("t", ""), h.get("title") or h.get("url", ""), h.get("fmt", ""),
                tr("Geannuleerd") if h.get("cancelled") else (
                    (tr("Deels gelukt") if h.get("partial") else tr("Klaar")) if h.get("ok") else tr("Mislukt"))))

    def _selected_entry(self):
        sel = self.tree.selection()
        if not sel:
            return None
        try:
            return self.cfg["history"][int(sel[0])]
        except Exception:
            return None

    def reuse_history(self):
        h = self._selected_entry()
        if h:
            self.url.set(h.get("url", ""))
            self.show("download")

    def retry_history(self):
        """Zet een eerdere download opnieuw in de wachtrij. Bij een afspeellijst worden klare items overgeslagen."""
        h = self._selected_entry()
        if not h:
            return
        jd = h.get("job")
        if not jd:
            self.reuse_history()
            return
        job = dict(jd)
        job.update({"id": next(self._job_ids), "folder": h.get("dir") or self.folder.get(), "simulate": False,
                    "verbose": False, "title": h.get("title") or jd.get("url", ""), "size": "", "status": "wait",
                    "partial": False, "retry": bool(h.get("resume"))})
        self.enqueue(job)
        self.show("queue")

    def open_history_dir(self):
        h = self._selected_entry()
        open_path(h.get("dir") if h and h.get("dir") else self.folder.get())

    def clear_history(self):
        if messagebox.askyesno(tr("Geschiedenis wissen"), tr("Alle items uit de geschiedenis verwijderen?\n"
                               "(Je gedownloade bestanden blijven staan.)"), parent=self.root):
            self.cfg["history"] = []
            save_cfg(self.cfg)
            self.refresh_history()

    def add_history(self, url, title, fmt, quality_label, ok, folder, cancelled=False, resume=False, job=None):
        self.cfg["history"].append({
            "t": time.strftime("%d-%m-%Y %H:%M"), "url": url, "title": title or "",
            "fmt": f"{fmt.upper()} - {quality_label.split(' (')[0]}", "ok": bool(ok), "cancelled": bool(cancelled), "dir": str(folder),
            "partial": bool(job and job.get("partial")), "resume": bool(resume),
            "job": {k: job[k] for k in ("url", "fmt", "quality", "qlabel", "merge", "playlist", "items", "trim",
                                        "tags", "cookies") if job and k in job} if job else None})
        self.cfg["history"] = self.cfg["history"][-200:]
        save_cfg(self.cfg)
        self.root.after(0, lambda: self.current == "history" and self.refresh_history())

    # ------------------------------------------------------ pagina: instellingen
    def build_settings_page(self):
        S = self.S
        p = self.page("settings", tr("Instellingen"), tr("Pas de app aan"))
        inner, bind_scroll = self.scrollable(p, "settings")
        col = self.centered(inner, 1100)
        bind_scroll()
        col.columnconfigure(0, weight=1, uniform="s")
        col.columnconfigure(1, weight=1, uniform="s")
        left = ttk.Frame(col)
        left.grid(row=0, column=0, sticky="new", padx=(0, 8))
        right = ttk.Frame(col)
        right.grid(row=0, column=1, sticky="new", padx=(8, 0))

        c = self.card(left)
        ttk.Label(c, text=tr("STANDAARD OPSLAAN IN"), style="Cap.TLabel").pack(anchor="w")
        fr = ttk.Frame(c, style="Card.TFrame")
        fr.pack(fill="x", pady=(8, 0))
        ttk.Entry(fr, textvariable=self.folder, state="readonly", width=10).pack(side="left", fill="x", expand=True, ipady=4)
        ttk.Button(fr, text=tr("Kies map"), style="Ghost.TButton", command=self.choose_folder).pack(side="left", padx=(8, 0))
        ttk.Checkbutton(c, text=tr("Map openen als een download klaar is"), variable=self.openvar,
                        style="Card.TCheckbutton", command=self.save_settings).pack(anchor="w", pady=(14, 0))

        c = self.card(left)
        ttk.Label(c, text=tr("OPSTARTEN"), style="Cap.TLabel").pack(anchor="w")
        cb = ttk.Combobox(c, textvariable=self.startvar, state="readonly", values=[tr(l) for l, _x in STARTS], width=28)
        cb.pack(anchor="w", pady=(8, 0), ipady=4)
        cb.bind("<<ComboboxSelected>>", lambda e: self.save_settings())
        ttk.Label(c, text=tr("Tip: F11 = volledig scherm, Esc = terug."), style="CardSub.TLabel").pack(anchor="w", pady=(10, 0))
        ttk.Label(c, text=tr("TAAL"), style="Cap.TLabel").pack(anchor="w", pady=(16, 0))
        lcb = ttk.Combobox(c, textvariable=self.langvar, state="readonly", values=[n for _c, n in LANGS], width=28)
        lcb.pack(anchor="w", pady=(8, 0), ipady=4)
        lcb.bind("<<ComboboxSelected>>", lambda e: self.on_language_change())

        c = self.card(left)
        ttk.Label(c, text=tr("OPTIES"), style="Cap.TLabel").pack(anchor="w")
        ttk.Checkbutton(c, text=tr("Titel, artiest en hoesje in de MP3 zetten"), variable=self.tagsvar,
                        style="Card.TCheckbutton", command=self.save_settings).pack(anchor="w", pady=(8, 0))
        ttk.Checkbutton(c, text=tr("Geluid afspelen als alles klaar is"), variable=self.soundvar,
                        style="Card.TCheckbutton", command=self.save_settings).pack(anchor="w", pady=(6, 0))

        c = self.card(right)
        ttk.Label(c, text=tr("UPDATES"), style="Cap.TLabel").pack(anchor="w")
        ttk.Label(c, text=tr("Huidige versie: {v}", v=APP_VERSION), style="Card.TLabel").pack(anchor="w", pady=(8, 0))
        ttk.Button(c, text=tr("Controleer op updates"), style="Ghost.TButton",
                   command=self.check_updates).pack(anchor="w", pady=(8, 0))
        ttk.Checkbutton(c, text=tr("Automatisch controleren bij het opstarten"), variable=self.autoupd,
                        style="Card.TCheckbutton", command=self.save_settings).pack(anchor="w", pady=(14, 0))
        # De update-bron staat vast op GitHub; alleen in dev mode kun je hem aanpassen.
        self.src_slot = ttk.Frame(c, style="Card.TFrame")
        self.src_slot.pack(fill="x")
        self.src_static = ttk.Label(self.src_slot, text="", style="CardSub.TLabel", wraplength=S(380))
        self.autowrap(self.src_static, c)
        self.src_edit = ttk.Frame(self.src_slot, style="Card.TFrame")
        ttk.Label(self.src_edit, text=tr("UPDATE-BRON"), style="Cap.TLabel").pack(anchor="w", pady=(14, 0))
        erow = ttk.Frame(self.src_edit, style="Card.TFrame")
        erow.pack(fill="x", pady=(6, 0))
        e = ttk.Entry(erow, textvariable=self.updsrc, width=10)
        e.pack(side="left", fill="x", expand=True, ipady=4)
        ttk.Button(erow, text=tr("Standaard"), style="Ghost.TButton",
                   command=self.reset_update_source).pack(side="left", padx=(8, 0))
        e.bind("<FocusOut>", lambda ev: self.save_settings())
        e.bind("<Return>", lambda ev: self.save_settings())
        hint_lbl = ttk.Label(self.src_edit, text=tr("GitHub-link of 'gebruiker/repo', of een https-link naar update.json"),
                             style="CardSub.TLabel", wraplength=S(380))
        hint_lbl.pack(anchor="w", pady=(6, 0))
        self.autowrap(hint_lbl, c)
        self.refresh_update_source_ui()
        upd_lbl = ttk.Label(c, textvariable=self.upd_status, style="CardSub.TLabel", wraplength=S(380),
                            foreground=ACCENT_H)
        upd_lbl.pack(anchor="w", pady=(8, 0))
        self.autowrap(upd_lbl, c)

        c = self.card(right)
        ttk.Label(c, text=tr("COOKIES VAN BROWSER"), style="Cap.TLabel").pack(anchor="w")
        ccb = ttk.Combobox(c, textvariable=self.cookievar, state="readonly",
                           values=[tr(l) for _v, l in COOKIE_BROWSERS], width=28)
        ccb.pack(anchor="w", pady=(8, 0), ipady=4)
        ccb.bind("<<ComboboxSelected>>", lambda e: (self.save_settings(), self.schedule_preview()))
        ck_lbl = ttk.Label(c, text=tr("Handig voor video's met leeftijdsbeperking of als YouTube vraagt of je geen robot bent. "
                                      "Firefox werkt het betrouwbaarst. De cookies blijven op je pc."),
                           style="CardSub.TLabel", wraplength=S(380))
        ck_lbl.pack(anchor="w", pady=(10, 0))
        self.autowrap(ck_lbl, c)

        c = self.card(right)
        ttk.Label(c, text=tr("OVER & HULP"), style="Cap.TLabel").pack(anchor="w")
        ttk.Button(c, text=tr("Probleem melden"), style="Ghost.TButton", command=self.report_problem).pack(anchor="w", pady=(8, 0))
        ttk.Button(c, text=tr("Over & licenties"), style="Ghost.TButton", command=self.show_about).pack(anchor="w", pady=(6, 0))
        ttk.Label(c, text=tr("ONTWIKKELAAR"), style="Cap.TLabel").pack(anchor="w", pady=(16, 0))
        ttk.Checkbutton(c, text=tr("Dev mode (extra tab met live log en tools)"),
                        variable=self.devvar, style="Card.TCheckbutton",
                        command=self.on_dev_toggle).pack(anchor="w", pady=(8, 0))
        ttk.Label(c, text=tr("Snelkoppeling: Ctrl+Shift+D"), style="CardSub.TLabel").pack(anchor="w", pady=(6, 0))

    def scrollable(self, p, name):
        """Maakt van een pagina een scrollbare pagina. Geeft (binnenframe, functie om de scroll te koppelen) terug."""
        outer = ttk.Frame(p)
        outer.pack(fill="both", expand=True)
        canvas = tk.Canvas(outer, bg=BG, highlightthickness=0, borderwidth=0, yscrollincrement=self.S(40))
        vsb = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        canvas.pack(side="left", fill="both", expand=True)
        inner = ttk.Frame(canvas)
        win = canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.head = p.head
        self._scroll_canvases[name] = canvas

        def update_scroll(e=None):
            canvas.itemconfigure(win, width=canvas.winfo_width())
            canvas.configure(scrollregion=canvas.bbox("all"))
            need = inner.winfo_reqheight() > canvas.winfo_height()
            if need and not vsb.winfo_ismapped():
                vsb.pack(side="right", fill="y", before=canvas)
            elif not need and vsb.winfo_ismapped():
                vsb.pack_forget()

        def bind_scroll():
            inner.bind("<Configure>", update_scroll, add="+")
            canvas.bind("<Configure>", update_scroll)
        if not getattr(self, "_wheel_bound", False):
            self.root.bind_all("<MouseWheel>", self._on_wheel)
            self._wheel_bound = True
        return inner, bind_scroll

    def autowrap(self, label, card, margin=40):
        """Laat een tekst meekrimpen met de breedte van zijn kaart."""
        card.bind("<Configure>", lambda e: label.config(wraplength=max(e.width - self.S(margin), 120)), add="+")

    def _on_wheel(self, e):
        c = self._scroll_canvases.get(self.current)
        if c is None or c.yview() == (0.0, 1.0):
            return
        c.yview_scroll(-1 if e.delta > 0 else 1, "units")

    def report_problem(self):
        """Kopieert een rapport (logboek zonder je gebruikersnaam) en opent de plek om het te melden."""
        import getpass
        import importlib.metadata as md
        lines = [f"Downloader {APP_VERSION} ({'exe' if FROZEN else 'script'})",
                 f"Python {platform.python_version()}, {platform.platform()}"]
        try:
            lines.append("yt-dlp " + md.version("yt-dlp"))
        except Exception:
            pass
        lines += ["", "--- log ---"] + [l for l, _ in self.logs[-150:]]
        text = "\n".join(lines)
        for secret in (str(Path.home()), str(Path.home()).replace("\\", "/")):
            text = text.replace(secret, "~")
        user = getpass.getuser()
        if len(user) >= 3:  # korte namen niet overal vervangen
            text = re.sub(r"(?<![A-Za-z0-9])" + re.escape(user) + r"(?![A-Za-z0-9])", "<gebruiker>", text)
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        messagebox.showinfo(tr("Probleem melden"), tr(
            "Het rapport is gekopieerd naar je klembord. Het bevat je logboek (zonder je gebruikersnaam). "
            "Controleer het en plak het in het bericht dat nu opent."), parent=self.root)
        webbrowser.open(REPORT_URL)

    def show_about(self):
        win = tk.Toplevel(self.root)
        win.title(tr("Over Downloader"))
        win.configure(bg=BG)
        win.transient(self.root)
        win.resizable(False, False)
        box = ttk.Frame(win, padding=self.S(22))
        box.pack(fill="both", expand=True)
        ttk.Label(box, text=f"Downloader {APP_VERSION}", style="Title.TLabel").pack(anchor="w")
        ttk.Label(box, text=tr("Gebruik Downloader alleen voor video's en muziek waarvoor je toestemming hebt "
                               "of die je zelf hebt gemaakt."), style="Sub.TLabel", wraplength=self.S(460)).pack(anchor="w", pady=(10, 14))
        ttk.Label(box, text=tr("Gebruikte onderdelen:"), style="Sub.TLabel").pack(anchor="w")
        for name, lic, link in (("yt-dlp", "Unlicense", "github.com/yt-dlp/yt-dlp"),
                                ("ffmpeg", "LGPL / GPL", "ffmpeg.org/legal.html"),
                                ("spotDL", "MIT", "github.com/spotDL/spotify-downloader"),
                                ("Deno", "MIT", "deno.com"), ("Pillow", "HPND", "python-pillow.org"),
                                ("Python / Tk", "PSF", "python.org")):
            ttk.Label(box, text=f"\u2022 {name}  \u2013  {lic}  \u2013  {link}", style="Sub.TLabel").pack(anchor="w", pady=(3, 0))
        ttk.Button(box, text=tr("Sluiten"), style="Ghost.TButton", command=win.destroy).pack(anchor="e", pady=(16, 0))

    def on_language_change(self):
        code = {n: c for c, n in LANGS}.get(self.langvar.get())
        if not code or code == self.cfg.get("language"):
            return
        self.cfg["language"] = code
        save_cfg(self.cfg)
        set_language(code)
        if messagebox.askyesno(tr("Taal"), tr("De app moet opnieuw starten om de taal te wijzigen. Nu opnieuw starten?"),
                               parent=self.root):
            self.restart()

    def restart(self):
        self.save_settings()
        cmd = [sys.executable] if FROZEN else [sys.executable] + sys.argv
        try:
            subprocess.Popen(cmd, close_fds=True)
        except Exception as e:
            messagebox.showerror(tr("Fout"), tr("Kon de app niet opnieuw starten:\n{err}", err=e), parent=self.root)
            return
        self.root.after(300, lambda: os._exit(0))

    def save_settings(self):
        self.cfg["open_after"] = bool(self.openvar.get())
        self.cfg["start_mode"] = {tr(l): v for l, v in STARTS}.get(self.startvar.get(), "max")
        self.cfg["dev"] = bool(self.devvar.get())
        self.cfg["verbose"] = bool(self.verbose.get())
        self.cfg["update_source"] = normalize_update_source(self.updsrc.get())
        self.cfg["auto_update"] = bool(self.autoupd.get())
        self.cfg["tags"] = bool(self.tagsvar.get())
        self.cfg["sound"] = bool(self.soundvar.get())
        self.cfg["cookies_browser"] = {tr(l): v for v, l in COOKIE_BROWSERS}.get(self.cookievar.get(), "")
        save_cfg(self.cfg)

    def on_dev_toggle(self):
        self.save_settings()
        self.refresh_update_source_ui()
        self.rebuild_nav()
        if not self.devvar.get() and self.current == "dev":
            self.show("download")
        self.log("Dev mode " + ("aan" if self.devvar.get() else "uit"), "warn")

    def toggle_dev_key(self):
        self.devvar.set(not self.devvar.get())
        self.on_dev_toggle()
        if self.devvar.get():
            self.show("dev")

    # ------------------------------------------------------------ pagina: dev
    def build_dev_page(self):
        S = self.S
        p = self.page("dev", tr("Dev mode"), tr("Live log en testtools"))
        body = ttk.Frame(p)
        body.pack(fill="both", expand=True, padx=S(32), pady=(0, S(24)))

        tools = ttk.Frame(body)
        tools.pack(fill="x")
        for text, cmd in ((tr("Systeeminfo"), self.dev_sysinfo), (tr("Test ffmpeg"), self.dev_test_ffmpeg),
                          (tr("Update yt-dlp"), self.dev_update), (tr("Config tonen"), self.dev_config),
                          (tr("Kopieer log"), self.dev_copy), (tr("Log opslaan"), self.dev_save),
                          (tr("Wis log"), self.dev_clear)):
            ttk.Button(tools, text=text, style="Ghost.TButton", command=cmd).pack(side="left", padx=(0, 8))

        opts = ttk.Frame(body, style="Card.TFrame", padding=S(10))
        opts.pack(fill="x", pady=(12, 12))
        ttk.Checkbutton(opts, text=tr("Uitgebreide log (verbose)"), variable=self.verbose,
                        style="Card.TCheckbutton", command=self.save_settings).pack(side="left", padx=(0, 20))
        ttk.Checkbutton(opts, text=tr("Simulatie (niet echt downloaden)"), variable=self.simulate,
                        style="Card.TCheckbutton").pack(side="left", padx=(0, 20))
        ttk.Checkbutton(opts, text=tr("Automatisch scrollen"), variable=self.autoscroll,
                        style="Card.TCheckbutton").pack(side="left")

        wrap = ttk.Frame(body, style="Card.TFrame")
        wrap.pack(fill="both", expand=True)
        self.logbox = tk.Text(wrap, bg=LOGBG, fg="#c9d1e0", insertbackground=FG, relief="flat",
                              font=("Consolas", 10), wrap="word", padx=12, pady=10, state="disabled",
                              highlightthickness=0, borderwidth=0)
        sb = ttk.Scrollbar(wrap, orient="vertical", command=self.logbox.yview)
        self.logbox.configure(yscrollcommand=sb.set)
        self.logbox.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        for tag, color in (("info", "#c9d1e0"), ("warn", "#f5c26b"), ("error", "#ff6b6b"),
                           ("debug", "#6f768c"), ("ok", "#7ee08a")):
            self.logbox.tag_configure(tag, foreground=color)
        for line, level in self.logs:
            self._log_ui(line, level)

    # --------------------------------------------------------------- logging
    def log(self, msg, level="info"):
        for part in str(msg).splitlines() or [""]:
            line = f"{time.strftime('%H:%M:%S')}  {part}"
            self.logs.append((line, level))
            if len(self.logs) > 3000:
                del self.logs[:500]
            try:
                self.root.after(0, lambda l=line, v=level: self._log_ui(l, v))
            except Exception:
                pass

    def _log_ui(self, line, level):
        lb = getattr(self, "logbox", None)
        if lb is None:
            return
        lb.config(state="normal")
        lb.insert("end", line + "\n", level)
        if int(lb.index("end-1c").split(".")[0]) > 3000:
            lb.delete("1.0", "500.0")
        lb.config(state="disabled")
        if self.autoscroll.get():
            lb.see("end")

    def dev_clear(self):
        self.logs.clear()
        self.logbox.config(state="normal")
        self.logbox.delete("1.0", "end")
        self.logbox.config(state="disabled")

    def dev_copy(self):
        self.root.clipboard_clear()
        self.root.clipboard_append("\n".join(l for l, _ in self.logs))
        self.log("Log gekopieerd naar het klembord.", "ok")

    def dev_save(self):
        p = filedialog.asksaveasfilename(parent=self.root, defaultextension=".txt",
                                         initialfile="downloader-log.txt")
        if p:
            Path(p).write_text("\n".join(l for l, _ in self.logs), encoding="utf-8")
            self.log(f"Log opgeslagen: {p}", "ok")

    def dev_sysinfo(self):
        import importlib.metadata as md

        def ver(pkg):
            try:
                return md.version(pkg)
            except Exception:
                return "niet gevonden"
        for l in (f"Python {platform.python_version()} ({'exe' if FROZEN else 'script'})",
                  f"OS: {platform.platform()}", f"Tk {tk.TkVersion}, schaal {self.scale:.2f}",
                  f"yt-dlp {ver('yt-dlp')}", f"spotdl {ver('spotdl')}",
                  f"imageio-ffmpeg {ver('imageio-ffmpeg')}", f"yt-dlp-ejs {ver('yt-dlp-ejs')}",
                  f"pillow {ver('pillow')}", f"deno: {find_deno() or 'niet gevonden'}",
                  f"ffmpeg: {self.ffmpeg or 'nog niet geladen'}", f"Config: {CONFIG}",
                  f"Opslagmap: {self.folder.get()}"):
            self.log(l)

    def dev_test_ffmpeg(self):
        def run():
            try:
                self.prepare()
                r = subprocess.run([self.ffmpeg, "-version"], capture_output=True, text=True,
                                   creationflags=NOWIN)
                self.log((r.stdout or r.stderr).splitlines()[0], "ok")
            except Exception as e:
                self.log(f"ffmpeg-test mislukt: {e}", "error")
        threading.Thread(target=run, daemon=True).start()

    def dev_update(self):
        if FROZEN:
            self.log("In de exe kan je niet updaten: bouw opnieuw met build_installer.bat.", "warn")
            return

        def run():
            self.log("pip install -U yt-dlp spotdl ...")
            r = subprocess.run([sys.executable, "-m", "pip", "install", "-U", "yt-dlp", "spotdl"],
                               capture_output=True, text=True, creationflags=NOWIN)
            self.log((r.stdout or "")[-800:] + (r.stderr or "")[-400:], "ok" if r.returncode == 0 else "error")
            self.log("Start de app opnieuw om de nieuwe versie te gebruiken.", "warn")
        threading.Thread(target=run, daemon=True).start()

    def dev_config(self):
        c = {k: v for k, v in self.cfg.items() if k != "history"}
        self.log(json.dumps(c, ensure_ascii=False))
        self.log(f"Geschiedenis: {len(self.cfg['history'])} items")

    # ------------------------------------------------------------------ updates
    def effective_source(self):
        """De bron die echt gebruikt wordt: altijd de vaste GitHub-repo, behalve in dev mode."""
        if self.devvar.get():
            src = normalize_update_source(self.updsrc.get())
            if src:
                return src
        return DEFAULT_UPDATE_SOURCE

    def refresh_update_source_ui(self):
        if self.devvar.get():
            self.src_static.pack_forget()
            self.src_edit.pack(fill="x")
        else:
            self.src_edit.pack_forget()
            self.src_static.config(text=tr("Updates komen van GitHub: {src}", src=DEFAULT_UPDATE_SOURCE))
            self.src_static.pack(anchor="w", pady=(14, 0))

    def reset_update_source(self):
        self.updsrc.set(DEFAULT_UPDATE_SOURCE)
        self.save_settings()
        self.upd_status.set("")

    def check_updates(self, manual=True):
        if self.devvar.get():
            typed = normalize_update_source(self.updsrc.get())
            if typed != self.updsrc.get().strip():
                self.updsrc.set(typed)
        src = self.effective_source()
        if not src:
            if manual:
                self.upd_status.set(tr("Geen update-bron ingesteld. Vul hierboven 'gebruiker/repo' van GitHub in."))
            return
        self.save_settings()
        if manual:
            self.upd_status.set(tr("Controleren op updates..."))

        def fail(msg, err):
            self.log(f"Update-controle mislukt: {err}", "warn")
            if manual:
                self.root.after(0, lambda: self.upd_status.set(msg))

        def run():
            try:
                info = fetch_update_info(src)
                newer = parse_ver(info["version"]) > parse_ver(APP_VERSION)
                self.log(f"Update-controle: nieuwste v{info['version']}, huidig v{APP_VERSION}", "debug")
                self.root.after(0, lambda: self.on_update_info(info, newer, manual))
            except urllib.error.HTTPError as e:
                fail(tr("Niets gevonden (404). Is er al een release gepubliceerd?") if e.code == 404
                     else tr("De server gaf fout {code}.", code=e.code), e)
            except urllib.error.URLError as e:
                fail(tr("Geen verbinding. Controleer je internet."), e)
            except Exception as e:
                fail(tr("Controleren mislukt: {err}", err=e), e)
        threading.Thread(target=run, daemon=True).start()

    def on_update_info(self, info, newer, manual):
        if not newer:
            self.upd_status.set(tr("Je hebt de nieuwste versie (v{v}).", v=APP_VERSION))
            return
        self._pending = info
        self.upd_status.set(tr("Nieuwe versie beschikbaar: v{v}", v=info['version']))
        self.upd_btn.pack(fill="x", pady=(0, 8), before=self.fs_btn)
        if manual:
            self.prompt_update(info)

    def prompt_update(self, info):
        notes = clean_notes(info.get("notes") or "")
        notes = (tr("\n\nWat is nieuw:\n") + notes[:600]) if notes else ""
        head = tr("Versie {v} is beschikbaar (jij hebt {cur}).", v=info["version"], cur=APP_VERSION) + notes
        if not FROZEN:
            if messagebox.askyesno(
                    tr("Update beschikbaar"),
                    head + "\n\n" + tr("Je draait het script, dus de app kan zichzelf niet bijwerken.\nHet downloaden openen in je browser?"),
                    parent=self.root):
                webbrowser.open(info["url"])
            return
        if messagebox.askyesno(
                tr("Update beschikbaar"),
                head + "\n\n" + tr("Nu downloaden en installeren? De app sluit en start daarna zelf opnieuw."),
                parent=self.root):
            self.download_update(info)

    def download_update(self, info):
        S = self.S
        url = info["url"]
        if not is_https(url):
            messagebox.showerror(tr("Update"), tr("Alleen https-downloads zijn toegestaan."), parent=self.root)
            return
        dest = Path(tempfile.gettempdir()) / f"Downloader-Setup-{info['version']}.exe"
        win = tk.Toplevel(self.root)
        win.title(tr("Update downloaden"))
        win.configure(bg=BG)
        win.resizable(False, False)
        win.transient(self.root)
        box = ttk.Frame(win, padding=S(22))
        box.pack(fill="both", expand=True)
        ttk.Label(box, text=tr("Versie {v} wordt gedownload...", v=info['version']), style="Sub.TLabel").pack(anchor="w")
        bar = ttk.Progressbar(box, style="Accent.Horizontal.TProgressbar", mode="determinate",
                              maximum=100, length=S(440))
        bar.pack(fill="x", pady=(12, 8))
        stat = tk.StringVar(value=tr("Starten..."))
        ttk.Label(box, textvariable=stat, style="Sub.TLabel").pack(anchor="w")
        flag = {"cancel": False}
        ttk.Button(box, text=tr("Annuleren"), style="Ghost.TButton",
                   command=lambda: flag.update(cancel=True)).pack(anchor="e", pady=(14, 0))
        win.update_idletasks()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - win.winfo_width()) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - win.winfo_height()) // 3
        win.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        try:
            win.grab_set()
        except tk.TclError:
            pass

        def prog(got, total, speed):
            def u():
                if total:
                    bar["value"] = got / total * 100
                eta = (total - got) / speed if (total and speed) else None
                stat.set(f"{fmt_size(got)} / {fmt_size(total) if total else '?'}   -   "
                         f"{fmt_speed(speed)}   -   ETA {fmt_dur(eta)}")
            self.root.after(0, u)

        def run():
            try:
                digest = download_file(url, dest, prog, lambda: flag["cancel"])
                want = (info.get("sha256") or "").lower()
                if want and digest.lower() != want:
                    dest.unlink(missing_ok=True)
                    raise RuntimeError(tr("De controlesom van het bestand klopt niet. Update afgebroken."))
                self.log("Update gedownload" + (" (controlesom OK)" if want else " (geen controlesom opgegeven)"), "ok")
                self.root.after(0, lambda: self.run_installer(dest, win))
            except Exception as e:
                try:
                    dest.unlink(missing_ok=True)
                except Exception:
                    pass
                msg = str(e)
                self.log(f"Update downloaden mislukt: {msg}", "error")
                cancelled = isinstance(e, UpdateCancelled)

                def show():
                    win.destroy()
                    if not cancelled:
                        messagebox.showerror(tr("Update mislukt"), msg, parent=self.root)
                self.root.after(0, show)
        threading.Thread(target=run, daemon=True).start()

    def run_installer(self, dest, win):
        win.destroy()
        self.log(f"Installer starten: {dest}", "warn")
        self.save_settings()
        try:
            subprocess.Popen([str(dest), "/SILENT", "/CLOSEAPPLICATIONS", "/NORESTART"], close_fds=True)
        except Exception as e:
            messagebox.showerror(tr("Update"), tr("Kon de installer niet starten:\n{err}\n\nHet bestand staat hier:\n{path}", err=e, path=dest),
                                 parent=self.root)
            return
        self.root.after(400, lambda: os._exit(0))

    # ------------------------------------------------------------ scherm-modus
    def apply_start_mode(self):
        mode = self.cfg.get("start_mode", "max")
        if mode == "full":
            self.root.attributes("-fullscreen", True)
        elif mode == "max":
            try:
                self.root.state("zoomed")
            except tk.TclError:
                try:
                    self.root.attributes("-zoomed", True)
                except tk.TclError:
                    pass

    def toggle_fullscreen(self, e=None):
        self.root.attributes("-fullscreen", not bool(self.root.attributes("-fullscreen")))

    # ----------------------------------------------------------- download-acties
    def paste(self):
        try:
            self.url.set(self.root.clipboard_get().strip())
        except tk.TclError:
            pass

    # --------------------------------------------------------------- voorbeeld
    def schedule_preview(self, *_):
        """Wacht even tot je klaar bent met plakken of typen en laadt dan het voorbeeld."""
        if self._prev_after:
            try:
                self.root.after_cancel(self._prev_after)
            except Exception:
                pass
            self._prev_after = None
        if not looks_like_url(self.url.get().strip()):
            self._prev_token += 1
            self._prev_data, self._prev_url = None, ""
            self.sel_items = None
            self.prev_card.pack_forget()
            self.refresh_estimate()
            return
        self._prev_after = self.root.after(700, self.load_preview)

    def load_preview(self):
        self._prev_after = None
        url = self.url.get().strip()
        if not looks_like_url(url):
            return
        noplaylist = not (self.playlist.get() or looks_like_playlist(url))
        self._prev_token += 1
        token = self._prev_token
        name = site_name(url) or "Website"
        color = PLAT_COLORS.get(name, ACCENT)
        self.render_preview({"platform": name, "color": color, "title": tr("Voorbeeld laden..."),
                             "meta": "", "thumb": None, "live": False}, None)

        def run():
            data, img = None, None
            try:
                if is_spotify(url):
                    data = spotify_preview(url)
                else:
                    self.prepare()
                    opts = {"quiet": True, "no_warnings": True, "skip_download": True,
                            "extract_flat": "in_playlist", "noplaylist": noplaylist, "playlistend": 100,
                            "socket_timeout": 15, "logger": YtLogger(self)}
                    deno = find_deno()
                    if deno:
                        opts["js_runtimes"] = {"deno": {"path": deno}}
                    if self.cfg.get("cookies_browser"):
                        opts["cookiesfrombrowser"] = (self.cfg["cookies_browser"],)
                    with self.ytdlp.YoutubeDL(opts) as ydl:
                        info = ydl.extract_info(url, download=False)
                    data = build_preview(info, url)
                if data.get("thumb"):
                    try:
                        img = self.make_thumb_image(data["thumb"])
                    except Exception as e:
                        self.log(f"Miniatuur laden mislukt: {e}", "debug")
            except Exception as e:
                reason = ANSI.sub("", str(e)).replace("ERROR: ", "").strip().splitlines()
                short = (reason[-1] if reason else tr("onbekende fout"))[:160]
                self.log(f"Voorbeeld mislukt: {short}", "debug")
                data = {"platform": name, "color": color, "title": tr("Geen voorbeeld beschikbaar"),
                        "meta": short, "thumb": None, "live": False, "error": True}

            def done():
                if token != self._prev_token:
                    return  # er is ondertussen een andere link geplakt
                self.sel_items = None
                self._prev_url, self._prev_data = url, data
                self.render_preview(data, img)
            self.root.after(0, done)
        threading.Thread(target=run, daemon=True).start()

    def make_thumb_image(self, url):
        if not is_https(url):
            raise RuntimeError("miniatuur niet via https")
        raw = http_get_bytes(url)
        ensure("PIL", "pillow")
        from PIL import Image, ImageOps
        img = Image.open(io.BytesIO(raw)).convert("RGB")
        return ImageOps.fit(img, self.thumb_size, Image.LANCZOS)

    def render_preview(self, data, img):
        self.prev_badge.config(text=f" {str(data.get('platform', '')).upper()} ", bg=data.get("color") or ACCENT)
        self.prev_title.config(text=data.get("title") or "")
        warn = data.get("live") or data.get("error")
        self.prev_meta.config(text=data.get("meta") or "", fg="#f5c26b" if warn else MUTED)
        self._thumb_ref = None
        if img is not None:
            try:
                from PIL import ImageTk
                self._thumb_ref = ImageTk.PhotoImage(img)
            except Exception:
                self._thumb_ref = None
        if self._thumb_ref is not None:
            self.prev_img.config(image=self._thumb_ref, text="")
        else:
            self.prev_img.config(image="", text=tr("Geen\nminiatuur"))
        if not self.prev_card.winfo_ismapped():
            self.prev_card.pack(fill="x", pady=(0, 12), after=self.link_card)
        is_list = data.get("kind") == "playlist" and len(data.get("entries") or []) > 1
        if is_list and not self.items_btn.winfo_ismapped():
            self.items_btn.pack(anchor="w", pady=(8, 0))
        elif not is_list:
            self.items_btn.pack_forget()
        self.refresh_estimate()

    def on_format(self):
        opts = MP3_Q if self.fmt.get() == "mp3" else MP4_Q
        self.qcombo["values"] = [tr(o[0]) for o in opts]
        self.qcombo.current(1 if self.fmt.get() == "mp3" else 0)
        self.refresh_estimate()

    def trim_range(self):
        """(van, tot) in seconden, of None als er niets (geldigs) is ingevuld."""
        try:
            a, b = parse_clock(self.trim_from.get()), parse_clock(self.trim_to.get())
        except ValueError:
            return None
        if a is None and b is None:
            return None
        if a is not None and b is not None and b <= a:
            return None
        return (a or 0.0, b)

    def choose_items(self):
        pv = self._prev_data
        if not pv or pv.get("kind") != "playlist" or not pv.get("entries"):
            return
        S = self.S
        entries = pv["entries"]
        win = tk.Toplevel(self.root)
        win.title(tr("Kies items"))
        win.configure(bg=BG)
        win.transient(self.root)
        win.geometry(f"{S(640)}x{S(520)}")
        box = ttk.Frame(win, padding=S(16))
        box.pack(fill="both", expand=True)
        bar = ttk.Frame(box)
        bar.pack(side="bottom", fill="x", pady=(12, 0))
        wrap = ttk.Frame(box, style="Card.TFrame")
        wrap.pack(fill="both", expand=True)
        lb = tk.Listbox(wrap, selectmode="multiple", bg=CARD2, fg=FG, selectbackground=ACCENT, selectforeground="white",
                        relief="flat", highlightthickness=0, activestyle="none", font=("Segoe UI", 10))
        sb = ttk.Scrollbar(wrap, orient="vertical", command=lb.yview)
        lb.configure(yscrollcommand=sb.set)
        lb.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        for e in entries:
            lb.insert("end", f'{e["i"]}.  {e["title"]}' + (f'   ({fmt_clock(e["dur"])})' if e.get("dur") else ""))
        current = self.sel_items
        for idx, e in enumerate(entries):
            if current is None or e["i"] in current:
                lb.selection_set(idx)

        def set_all(on):
            if on:
                lb.selection_set(0, "end")
            else:
                lb.selection_clear(0, "end")

        def ok():
            chosen = {entries[i]["i"] for i in lb.curselection()}
            if not chosen:
                messagebox.showwarning(tr("Kies items"), tr("Kies minstens één item."), parent=win)
                return
            self.sel_items = None if len(chosen) == len(entries) else chosen
            win.destroy()
            self.refresh_estimate()
        ttk.Button(bar, text=tr("Alles"), style="Ghost.TButton", command=lambda: set_all(True)).pack(side="left")
        ttk.Button(bar, text=tr("Niets"), style="Ghost.TButton", command=lambda: set_all(False)).pack(side="left", padx=8)
        ttk.Button(bar, text="OK", style="Accent.TButton", command=ok).pack(side="right")
        ttk.Button(bar, text=tr("Annuleren"), style="Ghost.TButton", command=win.destroy).pack(side="right", padx=8)
        try:
            win.grab_set()
        except tk.TclError:
            pass

    def current_quality(self):
        fmt = self.fmt.get()
        opts = MP3_Q if fmt == "mp3" else MP4_Q
        return fmt, opts[max(self.qcombo.current(), 0)][1]

    def download_label(self):
        txt = size_text(self._est)
        return tr("Downloaden") + (f"  \u00b7  {txt}" if txt else "")

    def refresh_estimate(self):
        """Berekent de geschatte grootte opnieuw (zonder internet) en zet hem in de kaart en op de knop."""
        if not hasattr(self, "prev_size") or not hasattr(self, "btn"):
            return
        pv = self._prev_data if (self._prev_data and self._prev_url == self.url.get().strip()) else None
        fmt, quality = self.current_quality()
        self._est = estimate_total(pv, fmt, quality, self.sel_items, self.trim_range())
        txt = size_text(self._est)
        self.prev_size.config(text=tr("Geschatte grootte: {size}", size=txt) if txt else "")
        if pv and pv.get("kind") == "playlist" and self.sel_items is not None:
            self.prev_sel.config(text=tr("Geselecteerd: {n} van {total}", n=len(self.sel_items),
                                         total=len(pv.get("entries") or [])))
        else:
            self.prev_sel.config(text="")
        self.btn.config(text=self.download_label())

    def use_nas(self, pick=False):
        import json, telefoon
        c = telefoon.settings()
        p = c.get("nas_map", "")
        if pick or not Path(p).is_dir():
            p = filedialog.askdirectory(title="Kies je NAS-map", parent=self.root)
            if not p:
                return
            p = str(Path(p))
            c["nas_map"] = p  # de telefoonpagina gebruikt dezelfde map
            telefoon.CFG.write_text(json.dumps(c, indent=2), encoding="utf-8")
        self.folder.set(p)
        self.cfg["folder"] = p
        save_cfg(self.cfg)

    def choose_folder(self):
        p = filedialog.askdirectory(initialdir=self.folder.get(), parent=self.root)
        if p:
            p = str(Path(p))
            self.folder.set(p)
            self.cfg["folder"] = p
            save_cfg(self.cfg)

    def set_status(self, text, progress=None):
        def u():
            self.status.set(text)
            if progress is not None:
                self.bar["value"] = progress
        self.root.after(0, u)

    def set_stats(self, **kw):
        def u():
            for k, v in kw.items():
                if k == "eta_cap":
                    self.eta_cap.set(v)
                else:
                    self.stat_vars[k].set(v)
        self.root.after(0, u)

    def _ensure_tick(self):
        if not self._ticking:
            self._ticking = True
            self.tick()

    def tick(self):
        if self.running:
            self.stat_vars["elapsed"].set(fmt_dur(time.time() - self._t0))
            self.root.after(500, self.tick)
        else:
            self._ticking = False

    def cancel_download(self):
        if not self.running or self.cancel_event.is_set():
            return
        self.cancel_event.set()
        self.cancel_btn.state(["disabled"])
        self.set_status(tr("Bezig met annuleren..."))
        self.log("Annuleren aangevraagd door gebruiker", "warn")
        p = self.cur_proc
        if p is not None:
            threading.Thread(target=kill_tree, args=(p,), daemon=True).start()

    def _set_proc(self, p):
        self.cur_proc = p
        if p is not None and self.cancel_event.is_set():
            threading.Thread(target=kill_tree, args=(p,), daemon=True).start()

    def pp_hook(self, d):
        """Wordt aangeroepen voor elke nabewerking (converteren/samenvoegen) van yt-dlp."""
        if self.cancel_event.is_set():
            info = d.get("info_dict") or {}
            self._cancel_delete = info.get("filepath") or info.get("_filename")
            raise DownloadCancelled()

    def set_busy(self, busy):
        def u():
            if not busy:
                self.running = False
            if busy:
                self.cancel_btn.state(["!disabled"])
                if not self.cancel_btn.winfo_ismapped():
                    self.cancel_btn.pack(side="left", padx=(10, 0))
            else:
                self.cancel_btn.pack_forget()
            self.btn.state(["!disabled"])
            self.btn.config(text=self.download_label())
        self.root.after(0, u)

    def hook(self, d):
        if self.cancel_event.is_set():
            raise DownloadCancelled()
        info = d.get("info_dict") or {}
        idx, n = info.get("playlist_index"), info.get("n_entries")
        multi = bool(idx and n and n > 1)
        prefix = tr("Video {idx} van {n}: ", idx=idx, n=n) if multi else ""
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            got = d.get("downloaded_bytes") or 0
            if total:
                frac = got / total
                overall = ((idx - 1 + frac) / n * 100) if multi else frac * 100
                elapsed = time.time() - self._t0
                if multi and overall > 1:
                    eta, cap = elapsed * (100 - overall) / overall, tr("ETA (HELE LIJST)")
                else:
                    eta, cap = d.get("eta"), "ETA"
                self.set_status(prefix + tr("downloaden... {pct}%", pct=f"{frac * 100:.0f}"), overall)
                self.set_stats(speed=fmt_speed(d.get("speed")), eta=fmt_dur(eta), eta_cap=cap,
                               size=f"{fmt_size(got)} / {fmt_size(total)}")
        elif d["status"] == "finished":
            self._got_file = True
            self.set_status(prefix + tr("bezig met converteren..."))
            self.set_stats(speed="\u2014", eta=tr("converteren..."))

    def start(self):
        """Zet de link in de wachtrij. Als er niets draait, begint de download meteen."""
        url = self.url.get().strip()
        if not url:
            messagebox.showwarning(tr("Geen link"), tr("Plak eerst een link."), parent=self.root)
            return
        folder = self.folder.get().strip()
        if not folder:
            messagebox.showwarning(tr("Geen map"), tr("Kies eerst een map."), parent=self.root)
            return
        if self._prev_url == url and self._prev_data and self._prev_data.get("live"):
            messagebox.showwarning(tr("Live stream"), tr("Dit is een live stream. Live streams worden niet ondersteund. "
                                   "Probeer het opnieuw als de uitzending klaar is (dan staat hij als video online)."),
                                   parent=self.root)
            return
        if (self.trim_from.get().strip() or self.trim_to.get().strip()) and self.trim_range() is None:
            messagebox.showwarning(tr("Ongeldige tijd"), tr("Ongeldige tijd. Gebruik bijvoorbeeld 1:30 of 0:45."),
                                   parent=self.root)
            return
        fmt, quality = self.current_quality()
        label = (MP3_Q if fmt == "mp3" else MP4_Q)[max(self.qcombo.current(), 0)][0]
        pv = self._prev_data if (self._prev_data and self._prev_url == url) else None
        job = {
            "id": next(self._job_ids), "url": url, "folder": folder, "fmt": fmt, "quality": quality,
            "qlabel": tr(label), "merge": bool(self.merge.get()),
            "playlist": bool(self.playlist.get() or self.merge.get() or looks_like_playlist(url)),
            "simulate": bool(self.simulate.get() and self.devvar.get()),
            "verbose": bool(self.verbose.get() and self.devvar.get()),
            "items": ranges_string(self.sel_items) if self.sel_items else "",
            "trim": self.trim_range(), "tags": bool(self.cfg.get("tags", True)),
            "cookies": self.cfg.get("cookies_browser", ""),
            "title": (pv or {}).get("title") or url, "size": size_text(self._est),
            "status": "wait", "partial": False,
        }
        self.cfg["folder"] = folder
        self.save_settings()
        self.url.set("")  # klaar voor de volgende link
        self.enqueue(job)
        self.entry.focus()

    # --------------------------------------------------------------- wachtrij
    def enqueue(self, job):
        with self._qlock:
            self.queue.append(job)
            start_worker = not self.worker_alive
            if start_worker:
                self.worker_alive = True
                self._batch = {"done": 0, "fail": 0, "cancel": 0}
        self.refresh_queue_ui()
        if start_worker:
            self.running = True
            self.set_busy(True)
            threading.Thread(target=self._worker, daemon=True).start()

    def _worker(self):
        while True:
            with self._qlock:
                job = next((j for j in self.queue if j["status"] == "wait"), None)
                if job is None:
                    self.worker_alive = False
                    break
            self._run_one(job)
        self.root.after(0, self._queue_finished)

    def _run_one(self, job):
        job["status"] = "busy"
        self._t0 = time.time()
        self.set_stats(speed="\u2014", eta="\u2014", size="\u2014", elapsed="0s", eta_cap="ETA")
        self.set_status(tr("Starten..."), 0)
        self.root.after(0, self.refresh_queue_ui)
        self.root.after(0, self._ensure_tick)
        try:
            self.run_job(job)
        except Exception:
            self.log(traceback.format_exc(), "debug")
        finally:
            if job["status"] == "busy":
                job["status"] = "fail"
            self._batch[job["status"] if job["status"] in self._batch else "fail"] += 1
            self.root.after(0, self.refresh_queue_ui)

    def _queue_finished(self):
        if self.worker_alive:  # er is ondertussen een nieuwe taak bijgekomen
            return
        self.set_busy(False)
        b = self._batch
        if b["done"] + b["fail"] + b["cancel"] > 1:
            self.set_status(tr("Wachtrij klaar: {ok} gelukt, {fail} mislukt", ok=b["done"], fail=b["fail"]), 100)
        if b["done"] + b["fail"] > 0:
            self.notify_done()
        self.refresh_queue_ui()

    def notify_done(self):
        """Geluid en knipperende taakbalk als alles klaar is."""
        if not self.cfg.get("sound", True):
            return
        try:
            if os.name == "nt":
                import winsound
                winsound.MessageBeep(winsound.MB_ICONASTERISK)
            else:
                self.root.bell()
        except Exception:
            pass
        if os.name == "nt" and self.root.focus_displayof() is None:
            try:
                import ctypes
                from ctypes import wintypes

                class FLASHWINFO(ctypes.Structure):
                    _fields_ = [("cbSize", wintypes.UINT), ("hwnd", wintypes.HWND), ("dwFlags", wintypes.DWORD),
                                ("uCount", wintypes.UINT), ("dwTimeout", wintypes.DWORD)]
                hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
                fi = FLASHWINFO(ctypes.sizeof(FLASHWINFO), hwnd, 3 | 12, 3, 0)
                ctypes.windll.user32.FlashWindowEx(ctypes.byref(fi))
            except Exception:
                pass

    def job_status_text(self, j):
        return {"wait": tr("Wachten"), "busy": tr("Bezig"),
                "done": tr("Deels gelukt") if j.get("partial") else tr("Klaar"),
                "fail": tr("Mislukt"), "cancel": tr("Geannuleerd")}.get(j["status"], "")

    def refresh_queue_ui(self):
        if not hasattr(self, "qtree"):
            return
        sel = self.qtree.selection()
        self.qtree.delete(*self.qtree.get_children())
        with self._qlock:
            jobs = list(self.queue)
        for n, j in enumerate(jobs, 1):
            self.qtree.insert("", "end", iid=str(j["id"]), values=(
                n, j["title"], f'{j["fmt"].upper()} - {j["qlabel"].split(" (")[0]}',
                j.get("size") or "\u2014", self.job_status_text(j)))
        if sel and self.qtree.exists(sel[0]):
            self.qtree.selection_set(sel[0])
        pending = sum(1 for j in jobs if j["status"] in ("wait", "busy"))
        waiting = sum(1 for j in jobs if j["status"] == "wait")
        it = getattr(self, "nav", {}).get("queue")
        if it:
            it.lbl.config(text="\u2261   " + tr("Wachtrij") + (f" ({pending})" if pending else ""))
        self.queue_note.set(tr("{n} in de wachtrij", n=waiting) if waiting else "")

    def _selected_job(self):
        sel = self.qtree.selection()
        if not sel:
            return None
        with self._qlock:
            return next((j for j in self.queue if str(j["id"]) == sel[0]), None)

    def queue_remove(self):
        j = self._selected_job()
        if not j:
            return
        if j["status"] == "busy":
            self.cancel_download()
            return
        with self._qlock:
            if j in self.queue:
                self.queue.remove(j)
        self.refresh_queue_ui()

    def queue_clear_done(self):
        with self._qlock:
            self.queue = [j for j in self.queue if j["status"] in ("wait", "busy")]
        self.refresh_queue_ui()

    def queue_stop_all(self):
        with self._qlock:
            for j in self.queue:
                if j["status"] == "wait":
                    j["status"] = "cancel"
        self.cancel_download()
        self.refresh_queue_ui()

    def build_queue_page(self):
        S = self.S
        p = self.page("queue", tr("Wachtrij"), tr("Downloads die wachten of bezig zijn"))
        body = ttk.Frame(p)
        body.pack(fill="both", expand=True, padx=S(32), pady=(0, S(24)))
        bar = ttk.Frame(body)
        bar.pack(side="bottom", fill="x", pady=(12, 0))
        ttk.Button(bar, text=tr("Verwijderen"), style="Ghost.TButton", command=self.queue_remove).pack(side="left")
        ttk.Button(bar, text=tr("Voltooide wissen"), style="Ghost.TButton",
                   command=self.queue_clear_done).pack(side="left", padx=8)
        ttk.Button(bar, text=tr("Alles stoppen"), style="Cancel.TButton", command=self.queue_stop_all).pack(side="right")
        wrap = ttk.Frame(body, style="Card.TFrame")
        wrap.pack(fill="both", expand=True)
        self.qtree = ttk.Treeview(wrap, columns=("n", "titel", "fmt", "size", "status"), show="headings",
                                  selectmode="browse")
        for c, t, w in (("n", "#", 40), ("titel", tr("Titel of link"), 380), ("fmt", tr("Formaat"), 200),
                        ("size", tr("Grootte"), 100), ("status", tr("Status"), 120)):
            self.qtree.heading(c, text=t, anchor="w")
            self.qtree.column(c, width=S(w), anchor="w", stretch=(c == "titel"))
        sb = ttk.Scrollbar(wrap, orient="vertical", command=self.qtree.yview)
        self.qtree.configure(yscrollcommand=sb.set)
        self.qtree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def prepare(self):
        with self._prep_lock:
            if self.ytdlp is None:
                self.set_status(tr("Eerste keer: benodigde onderdelen worden geinstalleerd..."))
                self.log("Onderdelen laden (yt-dlp, ffmpeg)...")
                self.ytdlp = ensure("yt_dlp", "yt-dlp")
                self.ffmpeg = ensure("imageio_ffmpeg", "imageio-ffmpeg").get_ffmpeg_exe()
                self.log(f"ffmpeg: {self.ffmpeg}", "debug")

    # ------------------------------------------------------------ hoofdlogica
    def run_job(self, job):
        url, folder, playlist, fmt = job["url"], job["folder"], job["playlist"], job["fmt"]
        merge, quality, qlabel, simulate = job["merge"], job["quality"], job["qlabel"], job["simulate"]
        self._verbose = job.get("verbose", False)
        title, ok, cancelled = None, False, False
        base = Path(folder)
        since = time.time()
        self.cancel_event.clear()
        self.cur_proc = None
        self._cancel_delete = None
        try:
            self.log(f"START {url}  [{fmt}, {qlabel}, afspeellijst={playlist}, samenvoegen={merge}]")
            if simulate:
                title = self.fake_download(playlist, merge)
            else:
                self.prepare()
                base.mkdir(parents=True, exist_ok=True)
                if is_spotify(url):
                    kbps = quality if fmt == "mp3" else 192
                    title = self.download_spotify(url, base, merge, kbps, fmt)
                else:
                    try:
                        title = self.download_youtube(url, base, playlist, fmt, merge, quality, job)
                    except DownloadCancelled:
                        raise
                    except Exception as e:
                        # Bugfix 2.6.1.1: bij de botcontrole nog een keer met cookies
                        cookiefile = Path.home() / "youtube_cookies.txt"
                        profiles = Path(os.environ.get("APPDATA", "")) / "Mozilla" / "Firefox" / "Profiles"
                        if "not a bot" not in str(e).lower():
                            raise
                        if cookiefile.is_file():  # export uit Chrome of Edge
                            job["cookies"], job["cookiefile"] = "", str(cookiefile)
                        elif profiles.is_dir() and not job.get("cookies"):
                            job["cookies"] = "firefox"
                        else:
                            raise
                        self.log("YouTube vraagt om inloggen, opnieuw met cookies...", "warn")
                        title = self.download_youtube(url, base, playlist, fmt, merge, quality, job)
            ok = True
            if job.get("partial"):
                self.set_status(tr("Klaar, maar {n} item(s) mislukt. Je kunt het opnieuw proberen via de geschiedenis.",
                                   n=self._yt_errors), 100)
            else:
                self.set_status(tr("Klaar!"), 100)
            self.log("KLAAR", "ok")
            if self.cfg.get("open_after", True) and not simulate:
                open_path(base)
        except DownloadCancelled:
            cancelled = True
            n = purge_partials(base, since, [self._cancel_delete])
            self.log(f"GEANNULEERD door gebruiker ({n} restbestand(en) opgeruimd)", "warn")
            self.set_status(tr("Download geannuleerd."), 0)
        except Exception as e:
            msg = ANSI.sub("", str(e))
            low = msg.lower()
            hint = ""
            if "javascript" in low or "deno" in low:
                hint = tr("\n\nTip: installeer een JavaScript-runtime met 'winget install DenoLand.Deno' en start opnieuw.")
            elif "429" in msg or "rate" in low:
                hint = tr("\n\nTip: Spotify/YouTube blokkeert tijdelijk te veel verzoeken. Wacht een paar minuten.")
            elif ("not a bot" in low or "sign in to confirm" in low) and not job.get("cookies"):
                hint = tr("\n\nTip: zet bij Instellingen > Cookies je browser aan (Firefox werkt het betrouwbaarst).")
            elif "postprocessing" in low and fmt == "mp3" and job.get("tags"):
                hint = tr("\n\nTip: zet bij Instellingen het vinkje 'Titel, artiest en hoesje in de MP3 zetten' uit en probeer opnieuw.")
            elif "cookie" in low:
                hint = tr("\n\nTip: sluit je browser en probeer het opnieuw, of kies Firefox bij Instellingen > Cookies.")
            elif "sign in" in low or "403" in msg or "unable to extract" in low or "spotdl" in low:
                hint = tr("\n\nTip: ") + update_tip()
            self.log("FOUT: " + msg, "error")
            self.log(traceback.format_exc(), "debug")
            self.set_status(tr("Er ging iets mis."), 0)
            with self._qlock:
                more_waiting = any(j["status"] == "wait" for j in self.queue)
            if not more_waiting:  # bij een lange wachtrij niet bij elke fout een melding tonen
                self.root.after(0, lambda: messagebox.showerror(tr("Fout"), msg[-900:] + hint, parent=self.root))
        finally:
            job["status"] = "done" if ok else ("cancel" if cancelled else "fail")
            self.set_stats(speed="\u2014", eta=tr("klaar") if ok else "\u2014", eta_cap="ETA",
                           elapsed=fmt_dur(time.time() - self._t0))
            arch, resume = job.get("archive"), False
            if arch:
                try:
                    if ok and not job.get("partial"):
                        Path(arch).unlink(missing_ok=True)
                    elif Path(arch).exists():
                        resume = True
                except OSError:
                    pass
            self.add_history(url, title, fmt, qlabel, ok, base, cancelled, resume=resume, job=job)

    def fake_download(self, playlist, merge):
        n = 4 if playlist else 1
        total, speed = 80 * 1024 * 1024, 3.5 * 1024 * 1024
        self.log("SIMULATIE: er wordt niets echt gedownload.", "warn")
        for i in range(1, n + 1):
            for pct in range(0, 101, 10):
                if self.cancel_event.is_set():
                    raise DownloadCancelled()
                time.sleep(0.1)
                frac = pct / 100
                overall = ((i - 1) + frac) / n * 100
                elapsed = time.time() - self._t0
                eta = elapsed * (100 - overall) / overall if (n > 1 and overall > 1) else total * (1 - frac) / speed
                self.set_status(f"[Simulatie] Video {i} van {n}: downloaden... {pct}%", overall)
                self.set_stats(speed=fmt_speed(speed), eta=fmt_dur(eta),
                               eta_cap=tr("ETA (HELE LIJST)") if n > 1 else "ETA",
                               size=f"{fmt_size(total * frac)} / {fmt_size(total)}")
            self.log(f"Simulatie: video {i} van {n} klaar", "debug")
        if merge:
            self.set_status("[Simulatie] samenvoegen...", 100)
            self.set_stats(speed="\u2014", eta=tr("samenvoegen..."))
            time.sleep(1)
        return "Simulatie"

    # ----------------------------------------------------------------- YouTube
    def download_youtube(self, url, base, playlist, fmt, merge, quality, job=None):
        job = job if job is not None else {}
        self._yt_errors = 0
        self._got_file = False
        trim = job.get("trim") if not (playlist or merge) else None
        tags = bool(job.get("tags")) and not merge
        tmp = Path(tempfile.mkdtemp(prefix=".tmp_", dir=base)) if merge else None
        thumbs = Path(tempfile.mkdtemp(prefix=".thumbs_", dir=base)) if (tags and fmt == "mp3") else None
        try:
            safe = str(tmp or base).replace("%", "%%")
            if merge:
                outtmpl = safe + os.sep + "%(playlist_index)03d.%(ext)s"
            elif playlist:
                outtmpl = (safe + os.sep + "%(playlist_title)s" + os.sep
                           + "%(playlist_index)03d - %(title)s.%(ext)s")
            else:
                outtmpl = safe + os.sep + "%(title)s" + (" (fragment)" if trim else "") + ".%(ext)s"

            opts = {
                "outtmpl": outtmpl,
                "noplaylist": not playlist,
                "ignoreerrors": playlist,
                "progress_hooks": [self.hook],
                "postprocessor_hooks": [self.pp_hook],
                "logger": YtLogger(self),
                "quiet": True,
                "no_warnings": not self._verbose,
                "verbose": self._verbose,
                "ffmpeg_location": self.ffmpeg,
            }
            self._live_blocked = False

            def block_live(info, *, incomplete=False):
                if info.get("is_live"):
                    self._live_blocked = True
                    return "live stream"
                return None
            opts["match_filter"] = block_live
            if not playlist:
                opts["playlist_items"] = "1"  # nooit per ongeluk een heel kanaal of profiel downloaden
            elif job.get("items"):
                opts["playlist_items"] = job["items"]
            if job.get("cookies"):
                opts["cookiesfrombrowser"] = (job["cookies"],)
            if job.get("cookiefile"):
                opts["cookiefile"] = job["cookiefile"]
            if trim:
                opts["download_ranges"] = self.ytdlp.utils.download_range_func(
                    None, [(trim[0] or 0, trim[1] or float("inf"))])
            if playlist and not merge:
                # Onthoudt welke items al klaar zijn, zodat "opnieuw proberen" alleen de rest doet.
                ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
                key = hashlib.sha1(f"{url}|{fmt}|{quality}|{job.get('items', '')}".encode()).hexdigest()[:16]
                archive = ARCHIVE_DIR / f"{key}.txt"
                if not job.get("retry"):
                    archive.unlink(missing_ok=True)
                opts["download_archive"] = str(archive)
                job["archive"] = str(archive)
            deno = find_deno()
            if deno:
                opts["js_runtimes"] = {"deno": {"path": deno}}
                self.log(f"JavaScript-runtime: {deno}", "debug")
            else:
                self.log("Geen JavaScript-runtime (deno) gevonden: sommige YouTube-formaten kunnen ontbreken.", "warn")
            pps = []
            if fmt == "mp3":
                opts["format"] = "bestaudio/best"
                if thumbs:  # hoesje: eerst naar jpg, dan in de MP3 zetten
                    opts["writethumbnail"] = True
                    opts["outtmpl"] = {"default": outtmpl,
                                       "thumbnail": str(thumbs).replace("%", "%%") + os.sep + "%(id)s.%(ext)s"}
                    pps.append({"key": "FFmpegThumbnailsConvertor", "format": "jpg", "when": "before_dl"})
                pps.append({"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": str(quality)})
                if tags:
                    pps.append({"key": "FFmpegMetadata", "add_metadata": True})
                    if thumbs:
                        pps.append({"key": "EmbedThumbnail", "already_have_thumbnail": False})
            else:
                if quality:
                    fmt_sel = f"bv*[height<={quality}]+ba/b[height<={quality}]/bv*+ba/b"
                else:
                    fmt_sel = "bv*+ba/b"
                opts.update({"format": fmt_sel, "merge_output_format": "mp4"})
            if pps:
                opts["postprocessors"] = pps
            self.log(f"yt-dlp formaat: {opts.get('format')}", "debug")
            self.log(f"yt-dlp uitvoer: {outtmpl}", "debug")

            with self.ytdlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
            if self.cancel_event.is_set():
                raise DownloadCancelled()
            if self._live_blocked and not playlist:
                raise RuntimeError(tr("Dit is een live stream. Live streams worden niet ondersteund. "
                                   "Probeer het opnieuw als de uitzending klaar is (dan staat hij als video online)."))
            if playlist and self._yt_errors and not self._got_file:
                raise RuntimeError(tr("Er is niets gedownload. De video's zijn overgeslagen of niet beschikbaar "
                                      "(bijvoorbeeld privé, alleen voor abonnees of beperkt in jouw land)."))
            if playlist and self._yt_errors:
                job["partial"] = True
            title = (info or {}).get("title") or ""

            if merge:
                files = sorted(tmp.glob(f"*.{fmt}"), key=natural_key)
                if not files:
                    raise RuntimeError(tr("Er zijn geen bestanden gedownload om samen te voegen."))
                name = self.ytdlp.utils.sanitize_filename(title or tr("Afspeellijst"))
                out = unique(base / f"{name}.{fmt}")
                self.set_status(tr("{n} bestanden samenvoegen tot 1 bestand... dit kan even duren.", n=len(files)), 100)
                self.set_stats(speed="\u2014", eta=tr("samenvoegen..."))
                merge_files(self.ffmpeg, files, out, fmt, tmp, quality, self.log,
                            cancel=self.cancel_event.is_set, set_proc=self._set_proc)
            return title
        finally:
            for d in (tmp, thumbs):
                if d:
                    shutil.rmtree(d, ignore_errors=True)

    # ----------------------------------------------------------------- Spotify
    def download_spotify(self, url, base, merge, kbps, fmt):
        if fmt == "mp4":
            self.set_status(tr("Spotify kan alleen als MP3, dit wordt MP3."))
            self.log("Spotify ondersteunt alleen MP3; formaat aangepast.", "warn")
        ensure("spotdl", "spotdl")

        single = "/track/" in url or url.startswith("spotify:track")
        tmp = Path(tempfile.mkdtemp(prefix=".tmp_", dir=base)) if merge else None
        try:
            target = tmp or base
            if single and not merge:
                template = str(target / "{artists} - {title}.{output-ext}")
            else:
                template = str(target / "{list-name}" / "{list-position} - {artists} - {title}.{output-ext}")

            launcher = [sys.executable, "--run-spotdl"] if FROZEN else [sys.executable, "-m", "spotdl"]
            cmd = launcher + ["download", url, "--output", template, "--format", "mp3",
                              "--bitrate", f"{kbps}k", "--ffmpeg", self.ffmpeg]
            self.log("spotDL: " + " ".join(cmd[1:]), "debug")
            env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
            deno = find_deno()
            if deno:
                env["PATH"] = str(Path(deno).parent) + os.pathsep + env.get("PATH", "")
            if self.cancel_event.is_set():
                raise DownloadCancelled()
            self.set_status(tr("Nummers zoeken en downloaden..."))
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                    encoding="utf-8", errors="replace", env=env, creationflags=NOWIN)
            self._set_proc(proc)
            total, done, tail = 0, 0, []
            for line in proc.stdout:
                line = ANSI.sub("", line).strip()
                if not line:
                    continue
                self.log("spotDL: " + line, "debug")
                tail.append(line)
                tail = tail[-12:]
                m = re.search(r"Found (\d+) songs?", line)
                if m:
                    total = int(m.group(1))
                if line.startswith("Downloaded"):
                    done += 1
                    pct = (done / total * 100) if total else 0
                    self.set_status(tr("Nummer {done} van {total} klaar...", done=done, total=total) if total
                                    else tr("Nummer {done} klaar...", done=done), pct)
                    elapsed = max(time.time() - self._t0, 1)
                    eta = elapsed / done * (total - done) if total else None
                    self.set_stats(speed=tr("{rate} nrs/min", rate=f"{done / elapsed * 60:.1f}"), eta=fmt_dur(eta),
                                   eta_cap=tr("ETA (HELE LIJST)"), size=tr("{done} / {total} nummers", done=done, total=total or "?"))
            rc = proc.wait()
            self._set_proc(None)
            if self.cancel_event.is_set():
                raise DownloadCancelled()
            if rc != 0 or done == 0:
                raise RuntimeError(tr("spotDL gaf een fout:\n") + "\n".join(tail)[-600:])

            name = ""
            if merge:
                files = sorted(tmp.rglob("*.mp3"), key=natural_key)
                if not files:
                    raise RuntimeError(tr("Er zijn geen bestanden gedownload om samen te voegen."))
                subdirs = [d for d in tmp.iterdir() if d.is_dir()]
                name = self.ytdlp.utils.sanitize_filename(subdirs[0].name if subdirs else "Spotify")
                out = unique(base / f"{name}.mp3")
                self.set_status(tr("{n} nummers samenvoegen tot 1 bestand...", n=len(files)), 100)
                self.set_stats(speed="\u2014", eta=tr("samenvoegen..."))
                merge_files(self.ffmpeg, files, out, "mp3", tmp, kbps, self.log,
                            cancel=self.cancel_event.is_set, set_proc=self._set_proc)
            return name or "Spotify"
        finally:
            if tmp:
                shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()

    if len(sys.argv) > 1 and sys.argv[1] == "--make-manifest":
        make_manifest(*(sys.argv[2:5] + [""] * (5 - len(sys.argv))))
        sys.exit(0)

    if FROZEN:
        install_no_console_popen()

    # In de exe draait spotDL als aparte aanroep van dezelfde exe.
    if len(sys.argv) > 1 and sys.argv[1] == "--run-spotdl":
        fix_streams(reopen_fds=True)
        sys.argv = ["spotdl"] + sys.argv[2:]
        from spotdl.console import console_entry_point
        console_entry_point()
        sys.exit(0)

    if FROZEN:
        fix_streams()
    if os.name == "nt":
        try:  # scherpe tekst en eigen pictogram in de taakbalk
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("hogevonder.downloader.app")
        except Exception:
            pass
    try:
        root = tk.Tk()
        App(root)
        root.mainloop()
    except Exception:
        err = traceback.format_exc()
        path = crash_log(err)
        try:
            messagebox.showerror(tr("Onverwachte fout"), err[-1200:] + (tr("\n\nOok opgeslagen in:\n{path}", path=path) if path else ""))
        except Exception:
            try:
                print(err)
                input("Druk op Enter om af te sluiten...")
            except Exception:
                pass
