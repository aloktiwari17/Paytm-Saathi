import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:saathi/core/config/env_config.dart';
import 'package:saathi/core/network/api_exception.dart';

/// Dedicated HTTP client for Saathi AI endpoints (`/api/v1/ai/...`).
///
/// Uses its own [Dio] instance built from [EnvConfig.apiBaseUrl] with a 45s
/// receive timeout and multipart upload support, leaving `lib/core/` untouched.
class AiApiClient {
  final Dio _dio;

  AiApiClient({Dio? dio, String? baseUrl})
      : _dio = dio ??
            Dio(
              BaseOptions(
                baseUrl: baseUrl ?? EnvConfig.apiBaseUrl,
                connectTimeout: const Duration(seconds: 10),
                sendTimeout: const Duration(seconds: 30),
                receiveTimeout: const Duration(seconds: 45),
                headers: const {'Accept': 'application/json'},
              ),
            );

  Future<Map<String, dynamic>> getJson(
    String path, {
    Map<String, dynamic>? queryParameters,
    Map<String, dynamic>? headers,
  }) async {
    try {
      final response = await _dio.get<dynamic>(
        path,
        queryParameters: queryParameters,
        options: headers != null ? Options(headers: headers) : null,
      );
      return _asJsonMap(response.data);
    } on DioException catch (e) {
      throw ApiException.fromDio(e);
    }
  }

  Future<Map<String, dynamic>> postJson(
    String path, {
    required Map<String, dynamic> body,
    Map<String, dynamic>? queryParameters,
    Map<String, dynamic>? headers,
  }) async {
    try {
      final response = await _dio.post<dynamic>(
        path,
        data: body,
        queryParameters: queryParameters,
        options: Options(
          contentType: Headers.jsonContentType,
          headers: headers,
        ),
      );
      return _asJsonMap(response.data);
    } on DioException catch (e) {
      throw ApiException.fromDio(e);
    }
  }

  Future<Map<String, dynamic>> postMultipart(
    String path, {
    required String fileField,
    required Uint8List bytes,
    required String filename,
    Map<String, dynamic>? fields,
    Map<String, dynamic>? headers,
  }) async {
    try {
      final formMap = <String, dynamic>{
        if (fields != null) ...fields,
        fileField: MultipartFile.fromBytes(bytes, filename: filename),
      };
      final response = await _dio.post<dynamic>(
        path,
        data: FormData.fromMap(formMap),
        options: Options(
          contentType: Headers.multipartFormDataContentType,
          headers: headers,
        ),
      );
      return _asJsonMap(response.data);
    } on DioException catch (e) {
      throw ApiException.fromDio(e);
    }
  }

  Future<Uint8List> postForBytes(
    String path, {
    required Map<String, dynamic> body,
    Map<String, dynamic>? headers,
  }) async {
    try {
      final response = await _dio.post<List<int>>(
        path,
        data: body,
        options: Options(
          contentType: Headers.jsonContentType,
          responseType: ResponseType.bytes,
          headers: headers,
        ),
      );
      final data = response.data;
      if (data == null) {
        throw const ApiException(
          code: 'EMPTY_AUDIO_RESPONSE',
          message: 'Server returned empty audio payload.',
          retryable: true,
        );
      }
      return Uint8List.fromList(data);
    } on DioException catch (e) {
      throw ApiException.fromDio(e);
    }
  }

  Map<String, dynamic> _asJsonMap(dynamic data) {
    if (data is Map<String, dynamic>) {
      return data;
    }
    if (data is Map) {
      return Map<String, dynamic>.from(data);
    }
    throw const ApiException(
      code: 'INVALID_JSON_RESPONSE',
      message: 'Expected a JSON object from AI service.',
      retryable: false,
    );
  }
}
