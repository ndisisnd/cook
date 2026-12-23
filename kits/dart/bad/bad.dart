class User {
  String? nickname = null;
  final String name;

  User(String name) : this.name = name {}

  @override
  bool operator ==(Object other) => other is User && other.name == name;
}

Future<void> save(User user) async {}

void avoidVoid() async {
  save(new User('a'));
}

load(json) {
  final items = [];
  try {
    final String name = json['name'];
    return name;
  } catch (e) {
    throw e;
  }
}

String swallow(String s) {
  try {
    return s.trim();
  } catch (e) {
    return '';
  }
}
