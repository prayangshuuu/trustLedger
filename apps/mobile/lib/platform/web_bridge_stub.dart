import 'dart:async';
import 'dart:typed_data';

import 'package:file_selector/file_selector.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// A file chosen on the phone or dropped in the browser.
class PickedFile {
  PickedFile(this.name, this.bytes);

  final String name;
  final Uint8List bytes;
}

const pdfFile = 'application/pdf';

// The phone's encrypted storage (Keychain, Android Keystore), read once at start
const _storage = FlutterSecureStorage();
final _values = <String, String>{};

Future<void> loadSession() async {
  try {
    _values.addAll(await _storage.readAll());
  } catch (_) {
    // no secure storage here: the borrower signs in again next time
  }
}

String? sessionGet(String key) => _values[key];

void sessionSet(String key, String? value) {
  value == null ? _values.remove(key) : _values[key] = value;
  unawaited((value == null ? _storage.delete(key: key) : _storage.write(key: key, value: value)).catchError((_) {}));
}

/// Opens the phone's file browser for a PDF or for message exports. [camera] only matters in a browser.
Future<PickedFile?> pickFile({required String accept, bool camera = false}) async {
  final file = await openFile(
    acceptedTypeGroups: [
      if (accept == pdfFile)
        const XTypeGroup(extensions: ['pdf'], mimeTypes: ['application/pdf'], uniformTypeIdentifiers: ['com.adobe.pdf'])
      else
        const XTypeGroup(
          extensions: ['txt', 'csv', 'xml'],
          mimeTypes: ['text/plain', 'text/csv', 'text/comma-separated-values', 'text/xml', 'application/xml'],
          uniformTypeIdentifiers: ['public.plain-text', 'public.comma-separated-values-text', 'public.xml'],
        ),
    ],
  );
  return file == null ? null : PickedFile(file.name, await file.readAsBytes());
}

/// Starts listening for files dropped anywhere on the page; only browsers have this.
void Function() listenForDrops(void Function(PickedFile file) onFile) => () {};
