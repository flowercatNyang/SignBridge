import 'package:flutter/material.dart';
import 'src/signbridge_app.dart';
import 'src/assistant_connection.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await loadAssistantConnection();
  runApp(const SignBridgeApp());
}
