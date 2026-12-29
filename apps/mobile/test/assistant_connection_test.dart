import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:testsign/src/assistant_connection.dart';

void main() {
  testWidgets('connection settings reject public HTTP before saving',
      (tester) async {
    await tester.pumpWidget(MaterialApp(
        home: Builder(
            builder: (context) => TextButton(
                onPressed: () => editAssistantConnection(context),
                child: const Text('Open')))));
    await tester.tap(find.text('Open'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField).first, 'http://example.org');
    expect(tester.widget<TextField>(find.byType(TextField).last).obscureText,
        isTrue);
    await tester.tap(find.text('연결 확인 및 저장'));
    await tester.pumpAndSettle();
    expect(find.textContaining('외부 서버는 HTTPS'), findsOneWidget);
    expect(assistantBaseUrl, 'http://127.0.0.1:8000');
  });

  test('accepts local HTTP and remote HTTPS origins', () {
    for (final address in [
      '127.0.0.1',
      '10.0.2.2',
      '192.168.0.10',
      '172.31.0.1'
    ]) {
      expect(assistantOrigin('http://$address:8000/').origin,
          'http://$address:8000');
    }
    expect(assistantOrigin('https://example.org').host, 'example.org');
  });

  test('rejects public HTTP, credentials, paths and invalid ports', () {
    for (final input in [
      'http://example.org',
      'http://172.32.0.1',
      'http://192.168.256.0',
      'http://user@localhost',
      'http://localhost/health',
      'http://localhost:99999',
      'https://example.org?token=secret',
      'ftp://localhost'
    ]) {
      expect(() => assistantOrigin(input), throwsFormatException,
          reason: input);
    }
  });

  test('health requires a successful SignBridge status response', () {
    expect(isAssistantHealthy(200, '{"status":"ok"}'), isTrue);
    expect(isAssistantHealthy(503, '{"status":"ok"}'), isFalse);
    expect(isAssistantHealthy(200, '<html>'), isFalse);
    expect(isAssistantHealthy(200, '{}'), isFalse);
  });
}
