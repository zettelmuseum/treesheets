# TreeSheets Android – ARM64

Ziel: APK für Android mit öffentlichem Ordner `Documents/treesheets` und Export aus der mobilen Oberfläche.

## Build

Der Workflow [Android](.github/workflows/android.yml) lädt den offiziellen TreeSheets-Quellcode von https://github.com/aardappel/treesheets, fest auf Commit `a35f9e32b5be5c1c21b64195dd7a5b7c29a0f972` gesetzt. Die Submodule werden rekursiv geladen. Die offizielle Flutter-App wird mit `flutter build apk --release --target-platform android-arm64` gebaut. Das APK liegt nach erfolgreichem Lauf im Actions-Artefakt `treesheets-arm64`.

Die Anpassungen werden durch `scripts/patch_android.py` und `scripts/export_patch.py` auf den frischen Checkout angewendet. Die Originalquellen bleiben unverändert im Upstream. Bei einem neuen Upstream-Stand müssen die Patch-Anker und die native Schnittstelle geprüft werden.

## Änderungen

- Android: Standardordner `/storage/emulated/0/Documents/treesheets` statt privatem App-Verzeichnis. Die vorhandenen Öffnen- und Speichern-Dialoge verwenden diesen Ordner.
- Die App fordert bei Android 11 und neuer die Sonderberechtigung „Zugriff auf alle Dateien“ über die Systemeinstellungen an. Diese muss manuell erteilt werden. Ohne Freigabe ist der direkte Zugriff nicht möglich. Die Berechtigung ist weitreichend; für eine Play-Store-Veröffentlichung gelten zusätzliche Einschränkungen.
- Mobile Exportoberfläche: XML, HTML (Tabellen, mit Bildern, Aufzählung, Gliederung), eingerückter Text, CSV und TSV. Der native Export verwendet die Exportlogik des Desktop-Programms. HTML mit Bildern erzeugt zusätzliche Bilddateien im Zielordner.
- Export überschreibt die Quelldatei nicht automatisch; vorhandene Zieldateien erfordern eine Bestätigung.
- Nur Android ARM64 wird als APK gebaut.

## Stand und offene Punkte

Die Änderungen sind noch nicht durch einen erfolgreichen CI-Build oder einen Gerätetest bestätigt. Insbesondere fehlen bisher die mobilen Exporte für Bild, SVG und PDF; diese gehören beim Desktop ebenfalls zu den Exportformaten. Der Build ist daher noch nicht vollständig im Sinne der Anforderung „alle unterstützten Formate“. Die Berechtigungsbehandlung für Android 9/10 und das Verhalten bei verweigerter Freigabe müssen ebenfalls geprüft werden.

## Testplan

1. Actions-Build ausführen und APK installieren.
2. Speicherfreigabe erteilen, eine neue Datei speichern, App neu starten und Datei wieder öffnen.
3. Datei mit Text, Umlauten, verschachtelten Zellen und Bildern öffnen.
4. Jedes Exportformat erzeugen und mit externen Programmen prüfen; HTML mit Bildern samt Neben-Dateien prüfen.
5. Abbruch und Überschreiben prüfen. APK auf ARM64 und Android 14 testen.
