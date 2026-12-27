import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:file_picker/file_picker.dart';
import 'package:dio/dio.dart';

import '../../core/storage/local_prefs.dart';
import '../../app/dashboard_shell.dart' show words;
import '../../shared/voice_api.dart';

class EvidenceTile extends ConsumerStatefulWidget {
  const EvidenceTile({
    super.key,
    required this.path,
    required this.label,
    required this.revision,
    required this.meta,
    required this.editable,
    required this.locked,
    required this.placeholder,
    required this.reload,
  });
  final String path, label;
  final int revision;
  final Map? meta;
  final bool editable, locked, placeholder;
  final Future<void> Function() reload;
  @override
  ConsumerState<EvidenceTile> createState() => _Evidence();
}

class _Evidence extends ConsumerState<EvidenceTile> {
  bool working = false;
  String? error;
  Future<void> act(String action) async {
    final w = widget;
    final t = words(ref.read(languageProvider));
    setState(() {
      working = true;
      error = null;
    });
    try {
      if (action == 'get') {
        final data = Uint8List.fromList(
          (await VoiceApi.call(w.path, bytes: true) as List).cast<int>(),
        );
        final ext = switch (w.meta?['media']) {
          'image/png' => 'png',
          'application/pdf' => 'pdf',
          _ => 'jpg',
        };
        await FilePicker.saveFile(
          mimeType: w.meta!['media'],
          fileName: '${w.path.split('/').last}.$ext',
          bytes: data,
        );

        return;
      }
      Uint8List? bytes;
      if (action == 'put') {
        final result = await FilePicker.pickFile(
          type: FileType.custom,
          allowedExtensions: ['jpg', 'jpeg', 'png', 'pdf'],
        );
        if (result == null || !mounted) return;
        if (await result.length() > 5242880) throw const FormatException();
        bytes = await result.readAsBytes();
        if (bytes.isEmpty || bytes.length > 5242880)
          throw const FormatException();
      }
      if (!mounted) return;
      final confirm = action == 'delete'
          ? t('Remove file|फ़ाइल हटाएँ|फाइल हटवा|File hatao')
          : w.meta == null
          ? t('Upload file|फ़ाइल भेजें|फाइल अपलोड करा|File upload karo')
          : t('Replace file|फ़ाइल बदलें|फाइल बदला|File badlo');
      if (await showDialog<bool>(
                context: context,
                builder: (ctx) => AlertDialog(
                  title: Text(confirm),
                  content: Text(w.label),
                  actions: [
                    TextButton(
                      onPressed: () => Navigator.pop(ctx, false),
                      child: Text(t('Cancel|रद्द करें|रद्द करा|Cancel')),
                    ),
                    FilledButton(
                      onPressed: () => Navigator.pop(ctx, true),
                      child: Text(confirm),
                    ),
                  ],
                ),
              ) !=
              true ||
          !mounted)
        return;
      await VoiceApi.call(
        '${w.path}?revision=${w.revision}',
        method: action.toUpperCase(),
        body: bytes,
      );
      if (mounted) await w.reload();
    } catch (e) {
      if (!mounted) return;
      final status = e is DioException ? e.response?.statusCode : null;
      error = e is FormatException || [413, 415, 422].contains(status)
          ? 'Check file format, size and storage limit.|फ़ाइल का प्रकार, आकार और जगह जाँचें।|फाइलचा प्रकार, आकार व जागा तपासा.|File format, size aur storage dekho.'
          : status == 503
          ? 'Storage unavailable|स्टोरेज उपलब्ध नहीं|साठवण उपलब्ध नाही|Storage available nahi hai'
          : 'Refresh and retry|रीफ़्रेश करके फिर कोशिश करें|रीफ्रेश करून पुन्हा प्रयत्न करा|Refresh karke retry karo';
      if (status == 409) await w.reload();
    } finally {
      if (mounted) setState(() => working = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = words(ref.watch(languageProvider));
    final disabled = working || widget.locked;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(
                  widget.meta == null
                      ? Icons.attach_file
                      : Icons.check_circle_outline,
                  color: Theme.of(context).colorScheme.primary,
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    widget.label,
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                ),
              ],
            ),
            Text(
              widget.meta != null
                  ? '${t("Uploaded|अपलोड हुआ|अपलोड झाले|Upload hua")} · ${(widget.meta!["size"] / 1024).ceil()} KB'
                  : widget.placeholder
                  ? t(
                      'Demo placeholder only|सिर्फ़ डेमो प्रविष्टि|फक्त डेमो नोंद|Sirf demo entry',
                    )
                  : 'JPEG / PNG / PDF · 5 MB',
            ),
            if (working) const LinearProgressIndicator(),
            if (error != null)
              Text(
                t(error!),
                style: TextStyle(color: Theme.of(context).colorScheme.error),
              ),
            Wrap(
              children: [
                if (widget.editable)
                  TextButton.icon(
                    onPressed: disabled ? null : () => act('put'),
                    icon: const Icon(Icons.upload_file),
                    label: Text(
                      t(
                        widget.meta == null
                            ? 'Upload|अपलोड करें|अपलोड करा|Upload karo'
                            : 'Replace|बदलें|बदला|Badlo',
                      ),
                    ),
                  ),
                if (widget.meta != null) ...[
                  TextButton(
                    onPressed: disabled ? null : () => act('get'),
                    child: Text(
                      t('Download|डाउनलोड करें|डाउनलोड करा|Download karo'),
                    ),
                  ),
                  if (widget.editable)
                    TextButton(
                      onPressed: disabled ? null : () => act('delete'),
                      child: Text(t('Remove|हटाएँ|हटवा|Hatao')),
                    ),
                ],
              ],
            ),
          ],
        ),
      ),
    );
  }
}
