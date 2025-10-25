# Flutter Hello World Setup Guide

## Prerequisites

Your friend needs to install Flutter first. Here's how:

### 1. Install Flutter

**Windows:**
1. Download Flutter SDK from https://flutter.dev/docs/get-started/install/windows
2. Extract to `C:\flutter`
3. Add `C:\flutter\bin` to PATH environment variable

**macOS:**
1. Download Flutter SDK from https://flutter.dev/docs/get-started/install/macos
2. Extract to `/Users/[username]/flutter`
3. Add to PATH in `~/.zshrc` or `~/.bash_profile`:
   ```bash
   export PATH="$PATH:/Users/[username]/flutter/bin"
   ```

**Linux:**
1. Download Flutter SDK from https://flutter.dev/docs/get-started/install/linux
2. Extract to `/home/[username]/flutter`
3. Add to PATH in `~/.bashrc`:
   ```bash
   export PATH="$PATH:/home/[username]/flutter/bin"
   ```

### 2. Verify Installation

```bash
flutter doctor
```

This command will show what's missing and needs to be installed.

### 3. Enable Web Support

```bash
flutter config --enable-web
```

## Running the Hello World App

### Step 1: Copy the Project Files

Your friend needs these files:

**lib/main.dart** (the main app code)
**pubspec.yaml** (dependencies)

### Step 2: Get Dependencies

```bash
flutter pub get
```

### Step 3: Run the App

**Option 1 - Web (easiest):**
```bash
flutter run -d chrome
```

**Option 2 - Any available device:**
```bash
flutter run
```

**Option 3 - Web server:**
```bash
flutter run -d web-server
```

## Troubleshooting

### Common Issues:

1. **"Flutter not found"**
   - Make sure Flutter is added to PATH
   - Restart terminal/command prompt
   - Run `flutter doctor` to verify

2. **"No devices found"**
   - Run `flutter devices` to see available devices
   - For web: `flutter config --enable-web`
   - For mobile: Connect phone with USB debugging enabled

3. **"Dependencies issues"**
   - Run `flutter clean`
   - Run `flutter pub get`
   - Try again

4. **"Chrome not found"**
   - Install Google Chrome
   - Or use: `flutter run -d web-server` and open localhost URL

### Commands to Fix Common Problems:

```bash
# Clean project
flutter clean

# Get dependencies
flutter pub get

# Check available devices
flutter devices

# Run flutter doctor for diagnostics
flutter doctor -v
```

## Alternative: Online Flutter Editor

If installation is difficult, your friend can try:
1. Go to https://dartpad.dev
2. Paste the main.dart code
3. Click "Run" to see it in browser

## The Complete Code Files

Your friend needs to create these exact files:
