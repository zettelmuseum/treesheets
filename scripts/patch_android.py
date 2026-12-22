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

exec((Path(__file__).parent / "export_patch.py").read_text())
