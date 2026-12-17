import 'package:dio/dio.dart';

/// Normalized API error returned across repositories and UI states.
class ApiException implements Exception {
  final String code;
  final String message;
  final bool retryable;

  const ApiException({
    required this.code,
    required this.message,
    this.retryable = true,
  });

  factory ApiException.fromDio(DioException error) {
    if (error.type == DioExceptionType.connectionTimeout ||
        error.type == DioExceptionType.receiveTimeout ||
        error.type == DioExceptionType.connectionError) {
      return const ApiException(
        code: 'OFFLINE_OR_TIMEOUT',
        message: 'Unable to reach Saathi server. Offline mode is active.',
        retryable: true,
      );
    }

    final data = error.response?.data;
    if (data is Map<String, dynamic> && data['error'] is Map<String, dynamic>) {
      final err = data['error'] as Map<String, dynamic>;
      return ApiException(
        code: err['code']?.toString() ?? 'SERVER_ERROR',
        message: err['message']?.toString() ?? 'Server error occurred.',
        retryable: err['retryable'] == true,
      );
    }

    return ApiException(
      code: 'HTTP_${error.response?.statusCode ?? 0}',
      message: error.message ?? 'Unexpected network error.',
      retryable: true,
    );
  }

  @override
  String toString() => 'ApiException($code): $message';
}
