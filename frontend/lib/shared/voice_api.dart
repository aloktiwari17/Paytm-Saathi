import 'dart:async';
import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:saathi/core/config/env_config.dart';

class VoiceApi {
  static final _http = Dio(
    BaseOptions(
      baseUrl: EnvConfig.apiBaseUrl,
      connectTimeout: const Duration(seconds: 6),
      receiveTimeout: const Duration(seconds: 35),
    ),
  );
  static const _storage = FlutterSecureStorage();
  static Future<String>? _opening;
  static Future<String>? _renewing;
  static Future<void> newDemo() async {
    if(_opening!=null||_renewing!=null)throw StateError('Login in progress');
    await _issue(null);
  }

  static Future<String> _issue(String? credential) async {
    final response = await _http.post(
      credential == null ? '/auth/demo' : '/auth/renew', data: {},
      options: Options(headers: {
        if (credential != null) 'Authorization': 'Bearer $credential',
      }),
    );
    final token = response.data['access_token'] as String;
    await _storage.write(key:'saathi.renew',value:response.data['refresh_token']);
    await _storage.write(key:'saathi.demo',value:token);
    return token;
  }

  static Future<String> _login() async {
    final saved = await _storage.read(key:'saathi.demo');
    final refresh = await _storage.read(key:'saathi.renew');
    if (saved != null && refresh != null) return saved;
    // Upgrade still-valid legacy logins without creating another owner.
    return _issue(refresh ?? saved);
  }

  static Future<String> _renew(String expired) async {
    final current=await _storage.read(key:'saathi.demo');
    if(current!=null && current!=expired) return current;
    final refresh=await _storage.read(key:'saathi.renew');
    if(refresh==null)throw StateError('Demo identity unavailable');
    return _issue(refresh);
  }

  static Future<dynamic> call(
    String path, {
    Object? body,
    String? method,
    bool allowPaid = false,
    bool bytes = false,
    bool retryAuth = true,
  }) async {
    final token = await (_opening ??= _login()).whenComplete(
      () => _opening = null,
    );
    try {
      final result = await _http.request(
        path,
        data: body,
        options: Options(
          method: method ?? (body == null ? 'GET' : 'POST'),
          contentType: body is Uint8List ? 'application/octet-stream' : null,
          responseType: bytes ? ResponseType.bytes : ResponseType.json,
          headers: {
            'Authorization': 'Bearer $token',
            if (allowPaid) 'X-Allow-Paid': 'true',
          },
        ),
      );
      return result.data;
    } on DioException catch (e) {
      if (e.response?.statusCode == 401 && retryAuth) {
        await (_renewing ??= _renew(token).whenComplete(()=>_renewing=null));
        return call(path,body:body is FormData ? body.clone() : body,
          method:method,allowPaid:allowPaid,bytes:bytes,retryAuth:false);
      }
      rethrow;
    }
  }

  static Future<String> transcribe(Uint8List pcm, String locale, {bool allowPaid=false,void Function(bool)? onUncertain}) async {
    final header = ByteData(44);
    void label(int offset, String text) =>
        header.buffer.asUint8List().setAll(offset, text.codeUnits);
    void word(int offset, int value) =>
        header.setUint32(offset, value, Endian.little);
    void half(int offset, int value) =>
        header.setUint16(offset, value, Endian.little);
    label(0, 'RIFF');
    word(4, 36 + pcm.length);
    label(8, 'WAVEfmt ');
    word(16, 16);
    half(20, 1);
    half(22, 1);
    word(24, 16000);
    word(28, 32000);
    half(32, 2);
    half(34, 16);
    label(36, 'data');
    word(40, pcm.length);
    final file = MultipartFile.fromBytes(
      [...header.buffer.asUint8List(), ...pcm],
      filename: 'report.wav',
      contentType: DioMediaType('audio', 'wav'),
    );
    final result = await call(
      '/speech/transcribe',
      allowPaid: allowPaid,
      body: FormData.fromMap({'language': locale, 'file': file}),
    );
    onUncertain?.call(result['uncertain']!=false);
    return result['transcript'] as String;
  }
}
