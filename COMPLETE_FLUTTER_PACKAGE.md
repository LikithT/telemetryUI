# Complete Flutter Hello World Package for Your Friend

## Quick Start (Easiest Way)

Tell your friend to try this online first: **https://dartpad.dev**
- Copy the `main.dart` code below
- Paste it and click "Run"
- No installation needed!

## Files Your Friend Needs

### 1. Create a new folder called `my_flutter_app`

### 2. Inside that folder, create these files:

**File: `pubspec.yaml`** (in root folder)
```yaml
name: my_flutter_app
description: "A simple Flutter Hello World app."
publish_to: 'none'

version: 1.0.0+1

environment:
  sdk: '>=3.0.0 <4.0.0'

dependencies:
  flutter:
    sdk: flutter
  cupertino_icons: ^1.0.2

dev_dependencies:
  flutter_test:
    sdk: flutter
  flutter_lints: ^2.0.0

flutter:
  uses-material-design: true
```

**File: `lib/main.dart`** (create `lib` folder first)
```dart
import 'package:flutter/material.dart';

void main() {
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Hello World App',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: Colors.deepPurple),
        useMaterial3: true,
      ),
      home: const MyHomePage(title: 'Flutter Hello World'),
    );
  }
}

class MyHomePage extends StatefulWidget {
  const MyHomePage({super.key, required this.title});

  final String title;

  @override
  State<MyHomePage> createState() => _MyHomePageState();
}

class _MyHomePageState extends State<MyHomePage> {
  int _counter = 0;

  void _incrementCounter() {
    setState(() {
      _counter++;
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        backgroundColor: Theme.of(context).colorScheme.inversePrimary,
        title: Text(widget.title),
      ),
      body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: <Widget>[
            const Text(
              'Hello World!',
              style: TextStyle(
                fontSize: 32,
                fontWeight: FontWeight.bold,
                color: Colors.deepPurple,
              ),
            ),
            const SizedBox(height: 20),
            const Text(
              'You have pushed the button this many times:',
            ),
            Text(
              '$_counter',
              style: Theme.of(context).textTheme.headlineMedium,
            ),
          ],
        ),
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: _incrementCounter,
        tooltip: 'Increment',
        child: const Icon(Icons.add),
      ),
    );
  }
}
```

## Folder Structure
```
my_flutter_app/
├── pubspec.yaml
└── lib/
    └── main.dart
```

## Commands for Your Friend

**1. Install Flutter first:**
- Windows: https://docs.flutter.dev/get-started/install/windows
- Mac: https://docs.flutter.dev/get-started/install/macos
- Linux: https://docs.flutter.dev/get-started/install/linux

**2. Enable web support:**
```bash
flutter config --enable-web
```

**3. Navigate to the app folder:**
```bash
cd my_flutter_app
```

**4. Get dependencies:**
```bash
flutter pub get
```

**5. Run the app:**
```bash
flutter run -d chrome
```

## If It Still Doesn't Work

**Try these commands in order:**
```bash
flutter doctor
flutter clean
flutter pub get
flutter run -d web-server
```

**Alternative - Use online editor:**
1. Go to https://dartpad.dev
2. Copy the main.dart content
3. Paste and click "Run"
4. No installation needed!

## Common Errors & Fixes

**"Flutter command not found"**
- Flutter not installed or not in PATH
- Restart terminal after installation

**"No connected devices"**
- Run: `flutter config --enable-web`
- Or: `flutter run -d web-server`

**"Failed to build"**
- Run: `flutter clean && flutter pub get`
- Check Flutter version: `flutter --version`

**"Chrome not found"**
- Install Google Chrome
- Or use web-server option

Your friend should be able to run this simple Hello World app with these instructions!
