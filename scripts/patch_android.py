#!/usr/bin/env python3
"""Apply Android-only changes to the pinned upstream checkout."""
from pathlib import Path
import sys
p = Path(sys.argv[1]) / "mobile"

def replace(path, old, new):
    f = p / path
    s = f.read_text()
    if s.count(old) != 1:
        raise RuntimeError(f"Expected one match in {f}: {old!r}")
    f.write_text(s.replace(old, new))

replace("android/app/src/main/AndroidManifest.xml",
        '<application',
        '<uses-permission android:name="android.permission.MANAGE_EXTERNAL_STORAGE" />\n    <application')
replace("android/app/src/main/kotlin/com/strlen/treesheets/MainActivity.kt",
        'import io.flutter.embedding.android.FlutterActivity\n\nclass MainActivity : FlutterActivity()',
        '''import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel
import android.os.Build
import android.os.Environment
import android.content.Intent
import android.net.Uri
import android.provider.Settings

class MainActivity : FlutterActivity() {
    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "treesheets/storage")
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "hasAccess" -> result.success(Build.VERSION.SDK_INT < 30 || Environment.isExternalStorageManager())
                    "requestAccess" -> {
                        if (Build.VERSION.SDK_INT >= 30 && !Environment.isExternalStorageManager()) {
                            try {
                                startActivity(Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION,
                                    Uri.parse("package:" + packageName)
                                ))
                            } catch (e: Exception) {
                                result.error("settings", e.toString(), null)
                                return@setMethodCallHandler
                            }
                        }
                        result.success(true)
                    }
                    else -> result.notImplemented()
                }
            }
    }
}''')

replace("lib/main.dart",
        'Future<String> _folder() async => (await getApplicationDocumentsDirectory()).path;',
        '''Future<String> _folder() async {
    if (Platform.isAndroid) {
      final dir = Directory('/storage/emulated/0/Documents/treesheets');
      await dir.create(recursive: true);
      return dir.path;
    }
    return (await getApplicationDocumentsDirectory()).path;
  }''')

replace("lib/main.dart", '    if (_ios) {\n      _documents.setMethodCallHandler',
        '''    if (Platform.isAndroid) {
      WidgetsBinding.instance.addPostFrameCallback((_) async {
        const channel = MethodChannel('treesheets/storage');
        if (await channel.invokeMethod<bool>('hasAccess') != true && mounted) {
          await channel.invokeMethod('requestAccess');
        }
      });
    }
    if (_ios) {
      _documents.setMethodCallHandler''')

# Install the standalone vector PDF renderer into the upstream Flutter app.
pdf_source = Path(__file__).with_name("pdf_export.dart")
(p / "lib" / "pdf_export.dart").write_text(pdf_source.read_text())
replace("pubspec.yaml", "  image: ^4.13.1", "  image: ^4.13.1\n  pdf: ^3.14.0")
replace("lib/main.dart", "import 'core.dart';", "import 'core.dart';\nimport 'package:pdf/pdf.dart';\nimport 'package:pdf/widgets.dart' as pw;")



exec((Path(__file__).parent / "export_patch.py").read_text())

# Add the PDF handler after the PNG/text export patch, which also extends _new().
replace("lib/main.dart", "  void _new() => _show(Sheet.create(3, 3));", """  Future<void> _exportPdf() async {
    final currentName = sheet.name;
    final baseName = currentName.endsWith('.cts')
        ? currentName.substring(0, currentName.length - 4)
        : currentName;
    final name = await _ask('Export PDF', 'Name of the exported file',
        text: '$baseName.pdf');
    if (name == null || name.trim().isEmpty) return;
    if (name.contains('/') || name.contains(String.fromCharCode(92))) {
      _redraw('Please enter a filename, not a path');
      return;
    }
    final filename = name.toLowerCase().endsWith('.pdf') ? name : '$name.pdf';
    final path = '${await _folder()}/$filename';
    if (await File(path).exists()) {
      if (!mounted) return;
      final overwrite = await showDialog<bool>(context: context, builder: (context) => AlertDialog(
        title: const Text('Replace file?'), content: Text(filename), actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Cancel')),
          TextButton(onPressed: () => Navigator.pop(context, true), child: const Text('Replace')),
        ]));
      if (overwrite != true) return;
    }
    try {
      final size = sheet.size;
      if (size.width <= 0 || size.height <= 0) {
        throw StateError('The document has no drawable area.');
      }
      final ops = sheet.render(Offset.zero & size);

      // Use the very same operation painter as the on-screen view. Load every
      // referenced image before painting, because the screen painter normally
      // loads images asynchronously over subsequent frames.
      await SheetPainter.prepareImages(ops);

      // Render at up to 192 dpi while bounding memory use and Flutter's image
      // dimensions. The PDF contains the exact Flutter-rendered page as an image.
      const maxPixels = 16000000.0;
      const maxDimension = 12000.0;
      final scale = [
        2.0,
        sqrt(maxPixels / (size.width * size.height)),
        maxDimension / size.width,
        maxDimension / size.height,
      ].reduce((a, b) => a < b ? a : b);
      if (!scale.isFinite || scale <= 0) {
        throw StateError('The document is too large to render.');
      }
      final pixelWidth = (size.width * scale).round().clamp(1, 12000).toInt();
      final pixelHeight = (size.height * scale).round().clamp(1, 12000).toInt();
      final recorder = ui.PictureRecorder();
      final canvas = ui.Canvas(recorder);
      canvas.scale(scale);
      SheetPainter(ops, scale).paint(canvas, size);
      final picture = recorder.endRecording();
      Uint8List png;
      try {
        final image = await picture.toImage(pixelWidth, pixelHeight);
        try {
          final data = await image.toByteData(format: ui.ImageByteFormat.png);
          if (data == null) throw StateError('Could not encode the PDF page.');
          png = data.buffer.asUint8List(data.offsetInBytes, data.lengthInBytes);
        } finally {
          image.dispose();
        }
      } finally {
        picture.dispose();
      }

      final pageWidth = size.width * 0.75;
      final pageHeight = size.height * 0.75;
      final document = pw.Document(compress: true);
      document.addPage(pw.Page(
        pageFormat: PdfPageFormat(pageWidth, pageHeight, marginAll: 0),
        margin: pw.EdgeInsets.zero,
        build: (_) => pw.Image(pw.MemoryImage(png), fit: pw.BoxFit.fill),
      ));
      final bytes = await document.save();
      await File(path).writeAsBytes(bytes, flush: true);
      if (mounted) _redraw('Exported $filename (${pixelWidth} × ${pixelHeight} px)');
    } catch (e) {
      if (mounted) _redraw('PDF export failed: $e');
    }
  }

  void _new() => _show(Sheet.create(3, 3));""")

# Add the PDF item after export_patch.py has installed the Export submenu.
replace("lib/main.dart",
        "              MenuItemButton(onPressed: _openSearch, child: const Text('Search')),",
        "              MenuItemButton(onPressed: _exportPdf, child: const Text('Export PDF…')),\n              MenuItemButton(onPressed: _openSearch, child: const Text('Search')),")
