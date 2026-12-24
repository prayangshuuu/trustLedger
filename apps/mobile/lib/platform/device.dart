import 'package:flutter/foundation.dart';
import 'package:geolocator/geolocator.dart';
import 'package:image_picker/image_picker.dart' hide PickedFile;

import 'web_bridge.dart';

/// Photo from the camera or gallery: the browser's picker on the web, the phone's own elsewhere.
Future<PickedFile?> pickPhoto({required bool camera}) async {
  if (kIsWeb) return pickFile(accept: 'image/jpeg,image/png,image/webp,application/pdf', camera: camera);
  final photo = await ImagePicker().pickImage(
    source: camera ? ImageSource.camera : ImageSource.gallery,
    maxWidth: 2000,
    maxHeight: 2000,
  );
  return photo == null ? null : PickedFile(photo.name, await photo.readAsBytes());
}

/// Current position, or null when location is off or the borrower said no.
Future<({double lat, double lon})?> currentPosition() async {
  try {
    if (!await Geolocator.isLocationServiceEnabled()) return null;
    var permission = await Geolocator.checkPermission();
    if (permission == LocationPermission.denied) permission = await Geolocator.requestPermission();
    if (permission != LocationPermission.always && permission != LocationPermission.whileInUse) return null;
    final p = await Geolocator.getCurrentPosition(
      locationSettings: const LocationSettings(timeLimit: Duration(seconds: 20)),
    );
    return (lat: p.latitude, lon: p.longitude);
  } catch (_) {
    return null;
  }
}
