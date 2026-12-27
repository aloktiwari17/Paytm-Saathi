import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:saathi/shared/speech_chunks.dart';

void main() {
  test(
    'Continuous PCM survives multiple boundaries including a short tail',
    () {
      for (final seconds in [1, 27, 28, 29, 55, 56, 91, 181]) {
        final source = Uint8List(seconds * 32000)
          ..fillRange(0, seconds * 32000, 33);
        final clips = speechChunks(source).toList();
        var end = 0;
        for (final clip in clips) {
          expect(clip.offsetInBytes, end == 0 ? 0 : end - 32000);
          expect(clip.length, lessThanOrEqualTo(28 * 32000));
          end = clip.offsetInBytes + clip.length;
        }
        expect(end, source.length);
      }
    },
  );
  test('Cuts during a quiet interval and retries only failed audio', () async {
    final bytes = Uint8List(40 * 32000)
      ..fillRange(0, 40 * 32000, 33)
      ..fillRange(24 * 32000, 25 * 32000, 0);
    final batch = SpeechBatch(bytes, 'hi-IN');
    expect(batch.clips.first.length, 25 * 32000);
    await batch.sendNext((_, locale) async => 'कल पैसे कट गए');
    await expectLater(
      batch.sendNext((_, locale) async => throw Exception('offline')),
      throwsException,
    );
    expect(batch.next, 1);
    await batch.sendNext((pcm, locale) async {
      expect(pcm.offsetInBytes, 24 * 32000);
      return 'कट गए ५००० रुपये';
    });
    expect(batch.transcript, 'कल पैसे कट गए ५००० रुपये');
  });
  test('Only merge complete overlapping words', () {
    expect(
      joinSpeech('I paid the bank', 'THE BANK yesterday'),
      'I paid the bank yesterday',
    );
    expect(joinSpeech('माझे पैसे गेले', 'पैसे गेले काल'), 'माझे पैसे गेले काल');
    expect(
      joinSpeech('kal ५०० रुपये', '500 रुपये debit hue'),
      'kal ५०० रुपये debit hue',
    );
    expect(joinSpeech('not', 'not received'), 'not not received');
    expect(joinSpeech('परवा', 'परवानगीशिवाय'), 'परवा परवानगीशिवाय');
  });
}
