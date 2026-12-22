# TreeSheets Android – ARM64

Ziel: APK für Android mit öffentlichem Ordner `Documents/treesheets`, nativen Text-Exporten und PNG-Bildexport mit einstellbarer Auflösung.

## Build

Der Workflow [Android](.github/workflows/android.yml) lädt den offiziellen TreeSheets-Quellcode von https://github.com/aardappel/treesheets, fest auf Commit `a35f9e32b5be5c1c21b64195dd7a5b7c29a0f972` gesetzt. Die Submodule werden rekursiv geladen. Die offizielle Flutter-App wird mit `flutter build apk --release --target-platform android-arm64` gebaut. Das APK liegt nach erfolgreichem Lauf im Actions-Artefakt `treesheets-arm64`.

Die Android-Anpassungen werden durch `scripts/patch_android.py` und `scripts/export_patch.py` auf einen frischen Upstream-Checkout angewendet. Die Originalquellen bleiben unverändert im Upstream.

## Änderungen

- Android: Standardordner `/storage/emulated/0/Documents/treesheets` statt privatem App-Verzeichnis. Die vorhandenen Öffnen- und Speichern-Dialoge verwenden diesen Ordner.
- Die App fordert bei Android 11 und neuer die Sonderberechtigung „Zugriff auf alle Dateien“ über die Systemeinstellungen an. Diese muss manuell erteilt werden.
- Text-Export: XML, HTML (Tabellen, mit Bildern, Aufzählung, Gliederung), eingerückter Text, CSV und TSV. Der native Export verwendet die Exportlogik des Desktop-Programms. HTML mit Bildern erzeugt zusätzliche Bilddateien im Zielordner.
- PNG-Export: zeichnet die vollständige aktuelle Dokumentansicht mit demselben Flutter-Zeichenpfad wie die Bildschirmdarstellung. Die Auflösung ist vor dem Export zwischen 50 %, 100 %, 200 % und 400 % wählbar. Die tatsächlichen Pixelmaße werden angezeigt. Bilder werden vor dem Rendern vollständig dekodiert, damit sie nicht im Export fehlen.
- PNG-Dateien werden im öffentlichen TreeSheets-Ordner gespeichert. Vorhandene Zieldateien erfordern eine Bestätigung.
- Zum Schutz vor Speicherproblemen ist der PNG-Export auf maximal 8192 Pixel pro Seite und 16 Megapixel insgesamt begrenzt; höhere Stufen werden ausgeblendet, wenn sie diese Grenze überschreiten.
- Nur Android ARM64 wird als APK gebaut.

## Versionierung und Wiederherstellung

Der vorherige Repository-Stand ist im Branch `v1` gesichert. Er zeigt auf Commit `c0b2c108ab5fb76055c6eaaa53caa7de7767f4af`. Für eine Rückkehr zu genau diesem Quellstand kann der Branch `v1` ausgecheckt werden.

## Testplan

1. Actions-Build ausführen und APK installieren.
2. Speicherfreigabe erteilen, eine neue Datei speichern, App neu starten und Datei wieder öffnen.
3. PNG mit 50 %, 100 %, 200 % und 400 % exportieren und Maße/Qualität prüfen; bei großen Dokumenten müssen unpassende Auflösungsstufen ausgeblendet werden.
4. Eine Datei mit eingebetteten Bildern exportieren und sicherstellen, dass alle Bilder im PNG erscheinen.
5. Text-Exportformate, Abbruch und Überschreiben prüfen.
6. Gerätetest auf ARM64 und Android 14.
