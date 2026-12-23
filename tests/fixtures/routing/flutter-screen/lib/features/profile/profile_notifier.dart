import 'package:flutter_riverpod/flutter_riverpod.dart';

class Profile {
  const Profile(this.name);
  final String name;
}

class ProfileNotifier extends AsyncNotifier<Profile> {
  @override
  Future<Profile> build() async => const Profile('Ada');
}

final profileNotifierProvider = AsyncNotifierProvider<ProfileNotifier, Profile>(ProfileNotifier.new);
