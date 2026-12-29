import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'assistant_transport.dart';

const _settings = MethodChannel('signbridge/assistant-settings');
bool get _android => !kIsWeb && defaultTargetPlatform == TargetPlatform.android;
String _baseUrl = 'http://127.0.0.1:8000';
String _token = '';
String get assistantBaseUrl => _baseUrl;
String get assistantAccessToken => _token;

Uri assistantOrigin(String input) {
  final uri = Uri.tryParse(input.trim());
  if (uri == null ||
      !['http', 'https'].contains(uri.scheme) ||
      uri.host.isEmpty ||
      uri.userInfo.isNotEmpty ||
      uri.authority.contains('@') ||
      uri.hasQuery ||
      uri.hasFragment ||
      uri.port < 1 ||
      uri.port > 65535 ||
      (uri.path.isNotEmpty && uri.path != '/')) {
    throw const FormatException('서버 주소는 http(s)://주소:포트 형식이어야 합니다.');
  }
  // Plain HTTP is limited to loopback and literal private IPv4 addresses.
  if (uri.scheme == 'http' && !['localhost', '::1'].contains(uri.host)) {
    final parts = uri.host.split('.');
    final valid = parts.length == 4 &&
        parts.every((s) =>
            RegExp(r'^(0|[1-9][0-9]{0,2})$').hasMatch(s) &&
            int.parse(s) <= 255);
    if (!valid ||
        !(parts.first == '127' ||
            parts.first == '10' ||
            (parts.first == '192' && parts[1] == '168') ||
            (parts.first == '172' &&
                int.parse(parts[1]) >= 16 &&
                int.parse(parts[1]) <= 31))) {
      throw const FormatException('외부 서버는 HTTPS 주소를 사용해 주세요.');
    }
  }
  return Uri.parse(uri.origin);
}

Future<void> loadAssistantConnection() async {
  if (!_android) return;
  try {
    final saved = await _settings
        .invokeMapMethod<String, String>('loadAssistantConnection');
    if (saved != null && saved.isNotEmpty) {
      _baseUrl = assistantOrigin(saved['baseUrl']!).origin;
      _token = saved['accessToken'] ?? '';
    }
  } on PlatformException {
    // A restored device may need a new token. The settings page remains available.
  } on MissingPluginException {
    // No native storage in widget tests.
  } on FormatException {
    // Ignore obsolete or unsupported addresses.
  }
}

bool isAssistantHealthy(int status, String body) {
  if (status != 200) return false;
  try {
    final data = jsonDecode(body);
    return data is Map && data['status'] == 'ok';
  } on FormatException {
    return false;
  }
}

Future<void> _verify(Uri origin, String token) async {
  final response =
      await getAssistantHealth(origin.resolve('/v1/connection'), token);
  if (response['status'] == 401) {
    throw const FormatException('서버의 ASSISTANT_ACCESS_TOKEN과 일치하는지 확인해 주세요.');
  }
  if (response['status'] == 404) {
    throw const FormatException('PC에서 최신 SignBridge 서버를 실행해 주세요.');
  }
  if (!isAssistantHealthy(
      response['status'] as int, response['body'] as String)) {
    throw const FormatException('서버의 응답을 확인해 주세요.');
  }
}

Future<bool> checkAssistantConnection() async {
  try {
    await _verify(assistantOrigin(_baseUrl), _token);
    return true;
  } catch (_) {
    return false;
  }
}

Future<bool> editAssistantConnection(BuildContext context) async =>
    await Navigator.of(context).push<bool>(
        MaterialPageRoute(builder: (_) => const _ConnectionPage())) ??
    false;

class _ConnectionPage extends StatefulWidget {
  const _ConnectionPage();
  @override
  State<_ConnectionPage> createState() => _ConnectionPageState();
}

class _ConnectionPageState extends State<_ConnectionPage> {
  final _url = TextEditingController(text: _baseUrl);
  final _secret = TextEditingController();
  bool _saving = false;
  String? _error;

  @override
  void dispose() {
    _url.dispose();
    _secret.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      final origin = assistantOrigin(_url.text);
      // Never forward the saved credential to a different destination.
      final entered = _secret.text.trim();
      final token =
          entered.isEmpty && origin.origin == _baseUrl ? _token : entered;
      if (token.startsWith('nvapi-') || token.contains(RegExp(r'[\r\n]'))) {
        throw const FormatException('API 키가 아닌 서버 연결 토큰을 입력해 주세요.');
      }
      await _verify(origin, token);
      if (!mounted) return;
      if (_android) {
        await _settings.invokeMethod<void>('saveAssistantConnection',
            {'baseUrl': origin.origin, 'accessToken': token});
      }
      _baseUrl = origin.origin;
      _token = token;
      if (mounted) Navigator.pop(context, true);
    } on FormatException catch (e) {
      _error = e.message;
    } on PlatformException {
      _error = '연결 설정을 저장할 수 없습니다.';
    } catch (_) {
      _error = '서버 주소와 PC의 서버 실행 상태를 확인해 주세요.';
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('서버 연결 설정')),
        body: ListView(padding: const EdgeInsets.all(20), children: [
          const Text('PC에서 서버를 실행하고 주소를 입력하세요. HTTP 연결은 신뢰하는 내부망에서만 사용하세요.'),
          TextField(
              controller: _url,
              enabled: !_saving,
              keyboardType: TextInputType.url,
              decoration: const InputDecoration(
                  labelText: '서버 주소', hintText: 'http://192.168.0.10:8000')),
          TextField(
              controller: _secret,
              enabled: !_saving,
              obscureText: true,
              autocorrect: false,
              enableSuggestions: false,
              decoration: const InputDecoration(
                  labelText: '연결 토큰', hintText: 'ASSISTANT_ACCESS_TOKEN')),
          const SizedBox(height: 12),
          const Text('NVIDIA API 키는 PC에서만 사용합니다. 주소를 변경할 때는 토큰도 다시 입력하세요.'),
          if (!_android) const Text('이 환경의 연결 설정은 현재 세션에만 유지됩니다.'),
          if (_error != null)
            Text(_error!,
                style: TextStyle(color: Theme.of(context).errorColor)),
          ElevatedButton(
              onPressed: _saving ? null : _save,
              child: Text(_saving ? '연결 확인 중…' : '연결 확인 및 저장')),
        ]),
      );
}
