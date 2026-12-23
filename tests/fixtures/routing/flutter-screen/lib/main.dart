import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'features/profile/profile_screen.dart';

void main() => runApp(const ProviderScope(child: MaterialApp(home: ProfileScreen())));
