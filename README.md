# 🎰 Roulette — Watch Face für Wear OS 5+

![Roulette – Watch Face](store-assets/play-store/feature_graphic_1024x500.png)

Ein luxuriöses, interaktives **Roulette-Watchface** für runde **Wear OS 5+** Smartwatches auf Basis des **Watch Face Format v2**.

| Klassik Gold | Spin-Aktion | Imperial Smaragd | Always-On (AOD) |
| :---: | :---: | :---: | :---: |
| ![Klassik Gold](store-assets/play-store/wear-os/wear_01_classic_gold.png) | ![Spin-Aktion](store-assets/play-store/wear-os/wear_02_spin_action.png) | ![Imperial Smaragd](store-assets/play-store/wear-os/wear_03_imperial_emerald.png) | ![Always-On Display](store-assets/play-store/wear-os/wear_06_always_on_aod.png) |

| Karmesin Rubin | Mitternacht Platin |
| :---: | :---: |
| ![Karmesin Rubin](store-assets/play-store/wear-os/wear_04_crimson_ruby.png) | ![Mitternacht Platin](store-assets/play-store/wear-os/wear_05_midnight_platinum.png) |

## ✨ Features

- **Interaktives Europäisches Roulette-Rad (37 Fächer, 0–36):**
  Tippe auf das Roulette-Rad **oder wecke deine Uhr durch Armheben auf** — das Rad und die Elfenbein-Kugel drehen gegenläufig, bremsen realistisch ab, springen ins Zielfach und leuchten das Gewinnfeld golden auf (8 abwechslungsreiche Ergebnisse inkl. Grün `0`, Rot & Schwarz; rein dekorative Animation ohne Glücksspiel oder Einsätze).
- **Uhrzeit, Schritte & Akku sauber integriert:**
  - **Zentrales Medaillon:** Große, gestochen scharfe Digitalzeit (automatisch 12h/24h wie auf deiner Watch), aktuelles Datum (`DO 3. DEZ`), Schrittzähler (`[STEP_COUNT]`) und Akkustand (`[BATTERY_PERCENT]%`, mit Blitz-Symbol beim Laden).
  - **Äußere Lünetten-Bögen:** Links ein dynamischer Smaragd-Bogen für dein tägliches Schrittziel (`[STEP_PERCENT]`), rechts ein dynamischer Gold-Bogen für den Akkustand (wechselt bei ≤ 20 % auf Warn-Rot).
  - **Optionaler Sekunden-Punkt:** Ein feiner Lichtpunkt kreist flüssig am Rand des zentralen Medaillons.
- **Anpassbar direkt auf der Watch** (Watchface gedrückt halten → *Anpassen*):
  - **4 Farbstile:** *Klassik Gold*, *Imperial Smaragd*, *Karmesin Rubin*, *Mitternacht Platin*
  - **Spin beim Aufwecken:** Ein / Aus (bei *Ein* spielt beim Armheben/Aufwecken automatisch der Roulette-Spin; jeder Tipp aufs Rad dreht und schaltet direkt zur nächsten der 8 Zahlen weiter; bei *Aus* reiner Tipp-Modus)
  - **Sekunden-Punkt:** Ein / Aus
  - **Dreh-Hinweis („SPIN“):** Ein / Aus
- **Batterieschonendes Always-On Display (AOD):** Minimalistisches Gold-Wireframe mit Uhrzeit, Datum, Schritten und Akku (< 10 MB Speicherbedarf).

### ℹ️ Technische Hinweise (Wear OS 5 Watch Face Format)

- **Warum 8 vorgefertigte Spins statt aller 37 Zahlen?**  
  Wear OS 5 schreibt das deklarative **Watch Face Format (WFF, `hasCode="false"`)** vor — eigener Kotlin-/Java-Code für eine Live-Kugelphysik ist darin nicht erlaubt. Deshalb werden die gegenläufigen Roulette-Spins (Rad, hüpfende Elfenbeinkugel & goldenes Gewinnfeld-Highlight) vorab als animierte WebP-Clips gerendert (`0`, `17`, `7`, `32`, `26`, `23`, `8`, `14`).  
  Da Google Play / Wear OS das aktive Grafikspeicher-Budget eines Watchfaces strikt auf **maximal 100 MB RAM** begrenzt (`memory-footprint.jar`) und ein einzelner 26-Frame-Spin (300 × 300 px RGBA) entpackt ca. **9,4 MB RAM** belegt, nutzen 8 Spins (~75 MB RAM inkl. Lünette/HUD) dieses Budget optimal aus — alle 37 Zahlen wären rund 345 MB RAM und würden von Wear OS abgelehnt.
- **Zahlenwechsel beim Tippen vs. Aufwecken:**  
  In WFF v2 erlaubt `<AnimatedImages change="...">` technisch nur genau **einen** Auslöser zum Weiterschalten der Zahl (`TAP` *oder* `ON_VISIBLE`, nicht beide gleichzeitig). Deshalb schaltet jeder **Tipp** auf die nächste Zahl weiter, während das **Aufwecken** den aktuellen Spin abspielt (bis erneut getippt wird).

---

## 🛠️ Bauen (APK & AAB erstellen)

Voraussetzungen: **JDK 17/21**, **Android SDK (API 34)** und **Gradle 8.8+** (oder Android Studio).

```bash
# Optional: Grafiken, App-Icons & Roulette-Animationen neu generieren (Python 3 + Pillow)
python3 scripts/generate_assets.py

# Release-APK & Play-Store-AAB bauen
ANDROID_HOME=/path/to/android-sdk gradle assembleRelease bundleRelease
```

Die fertigen Pakete liegen anschließend unter:
```text
watchface/build/outputs/apk/release/watchface-release.apk
watchface/build/outputs/bundle/release/watchface-release.aab
```

---

## ⌚ Installation auf einer Wear-OS-5-Smartwatch (WLAN-Debugging / ADB)

Da Wear OS 5 zwingend das deklarative **Watch Face Format (WFF)** nutzt, setzt dieses Projekt auf `hasCode="false"` und WFF v2.

1. **Entwickleroptionen auf der Watch aktivieren:**
   *Einstellungen → Info zur Uhr → Softwareinformationen → 7× auf „Softwareversion“ tippen.*
2. **WLAN-Debugging aktivieren:**
   *Einstellungen → Entwickleroptionen → ADB-Debugging aktivieren → Drahtloses Debugging aktivieren.*
3. **Watch per ADB koppeln & verbinden** (PC und Watch im selben WLAN):
   ```bash
   # Einmalig koppeln (IP & Kopplungs-Port/Code aus „Neues Gerät koppeln“ auf der Watch):
   adb pair <WATCH_IP>:<PAIR_PORT>

   # Verbinden (IP & Haupt-Port aus dem Drahtlos-Debugging-Menü):
   adb connect <WATCH_IP>:<CONNECT_PORT>

   # Watchface installieren:
   adb install -r watchface/build/outputs/apk/release/watchface-release.apk
   ```
4. **Watchface auswählen:**
   Auf dem Zifferblatt der Watch lange gedrückt halten → ganz nach rechts wischen → **„Zifferblatt hinzufügen“** → **Roulette** auswählen!

---

## 📂 Projektstruktur

```text
├── LICENSE                             # Alle Rechte vorbehalten (Christian / ChrisWorkGit)
├── scripts/
│   └── generate_assets.py              # Erzeugt Lünette, App-Icons, Vorschau & 8 animierte WebP-Spins
├── watchface/
│   ├── build.gradle.kts                # Wear OS 5+ (minSdk/targetSdk 34) & Release-Signierung
│   └── src/main/
│       ├── AndroidManifest.xml         # WFF v2 Manifest (android:hasCode="false")
│       └── res/
│           ├── drawable/               # bezel_bg.png, roulette_idle.png, spin_*.webp, Icons, preview.png
│           ├── mipmap-*/               # App-Launcher-Icons (Adaptive + mdpi..xxxhdpi)
│           ├── raw/watchface.xml       # Komplette Watch Face Format v2 Definition
│           ├── values/ & values-de/    # Lokalisierung (Englisch & Deutsch)
│           └── xml/watch_face_info.xml # Vorschau- & Editor-Metadaten
└── .github/workflows/
    └── build-watchface.yml             # CI: WFF-Validierung, Signierung, APK/AAB-Build & Releases
```

## 📄 Lizenz

Alle Rechte vorbehalten — siehe [LICENSE](LICENSE).
