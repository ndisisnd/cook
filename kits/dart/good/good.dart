import 'dart:async';

class User {
  const User({required this.name, this.nickname});

  final String name;
  final String? nickname;

  @override
  bool operator ==(Object other) => other is User && other.name == name;

  @override
  int get hashCode => name.hashCode;
}

Future<void> save(User user) async {}

Future<void> saveLater() async {
  unawaited(save(const User(name: 'a')));
}

String load(Map<String, Object?> json) {
  final items = <String>[];
  try {
    final name = json['name'] as String;
    items.add(name);
    return name;
  } on FormatException {
    rethrow;
  }
}
