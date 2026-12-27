import 'dart:typed_data';

/// Mono PCM16 at 16 kHz. Prefer quiet windows and retain one second of overlap.
Iterable<Uint8List> speechChunks(Uint8List pcm) sync* {
  const second = 32000;
  if (pcm.length.isOdd) throw const FormatException('Incomplete PCM');
  final samples = ByteData.sublistView(pcm);
  var start = 0;
  while (pcm.length - start > 28 * second) {
    var cut = start + 28 * second;
    var quietest = 600;
    for (var end = cut; end >= start + 24 * second; end -= second ~/ 10) {
      var level = 0;
      for (var i = end - second ~/ 5; i < end; i += 2) {
        level += samples.getInt16(i, Endian.little).abs();
      }
      final average = level ~/ (second ~/ 10);
      if (average < quietest) {
        quietest = average;
        cut = end;
      }
    }
    yield Uint8List.sublistView(pcm, start, cut);
    start = cut - second;
  }
  if (start < pcm.length) yield Uint8List.sublistView(pcm, start);
}

final _words = RegExp(r'[\p{L}\p{M}\p{N}\u200c\u200d]+', unicode: true);
String _key(String word) => word.toLowerCase().replaceAllMapped(
  RegExp('[०-९]'),
  (m) => (m[0]!.codeUnitAt(0) - 0x966).toString(),
);

/// Only collapse a matching multiword suffix/prefix at a known audio overlap.
String joinSpeech(String before, String after) {
  final a = before.trimRight();
  final b = after.trimLeft();
  if (a.isEmpty) return b;
  if (b.isEmpty) return a;
  final left = _words.allMatches(a).toList();
  final right = _words.allMatches(b).take(10).toList();
  for (var n = right.length; n >= 2; n--) {
    if (left.length < n) continue;
    var same = true;
    for (var i = 0; i < n; i++) {
      if (_key(left[left.length - n + i][0]!) != _key(right[i][0]!)) {
        same = false;
        break;
      }
    }
    if (same) {
      final tail = b.substring(right[n - 1].end).trimLeft();
      if (tail.isEmpty) return a;
      return RegExp(r'^[,.:;!?।]').hasMatch(tail) ? '$a$tail' : '$a $tail';
    }
  }
  return '$a $b';
}

/// Keep unfinished audio in memory so retry never resends successful clips.
class SpeechBatch {
  SpeechBatch(Uint8List pcm, this.locale) : clips = speechChunks(pcm).toList();
  final List<Uint8List> clips;
  final String locale;
  bool uncertain=false;
  int next = 0;
  String transcript = '';
  Future<void> sendNext(Future<String> Function(Uint8List, String) send) async {
    final result = await send(clips[next], locale);
    if (result.trim().isEmpty) throw const FormatException('Empty transcript');
    transcript = joinSpeech(transcript, result);
    next++;
  }
}
