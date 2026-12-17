/// Formats integer paise into Indian Rupee notation (e.g., 595000 -> ₹5,950).
String formatIndianRupees(int paise) {
  final isNegative = paise < 0;
  final rupees = (paise.abs() / 100).round();
  final str = rupees.toString();

  if (str.length <= 3) {
    return '${isNegative ? '-' : ''}₹$str';
  }

  final lastThree = str.substring(str.length - 3);
  final rest = str.substring(0, str.length - 3);
  final buffer = StringBuffer();

  for (var i = 0; i < rest.length; i++) {
    final posFromRight = rest.length - i;
    buffer.write(rest[i]);
    if (posFromRight > 1 && posFromRight % 2 == 1) {
      buffer.write(',');
    }
  }

  return '${isNegative ? '-' : ''}₹$buffer,$lastThree';
}
