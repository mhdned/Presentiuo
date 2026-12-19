#!/usr/bin/env bash
# Build the APK without Android Studio or Gradle.
#
# Requirements:
#   - JDK 17 (JAVA_HOME or `java` on PATH)
#   - Android SDK command-line tools with build-tools;34.0.0 and platforms;android-34
#     (ANDROID_SDK, default: $HOME/Android/Sdk)
#   - curl, unzip, zip
#
# Usage:
#   JAVA_HOME=/path/to/jdk17 ANDROID_SDK=/path/to/android-sdk scripts/build_apk.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ANDROID_SDK="${ANDROID_SDK:-$HOME/Android/Sdk}"
if [ ! -d "$ANDROID_SDK" ]; then
    echo "Android SDK not found at '$ANDROID_SDK'. Set ANDROID_SDK." >&2
    exit 1
fi
ANDROID_SDK="$(cd "$ANDROID_SDK" && pwd)"

if [ -z "${JAVA_HOME:-}" ]; then
    if command -v java >/dev/null 2>&1; then
        JAVA_HOME="$(dirname "$(dirname "$(readlink -f "$(command -v java)")")")"
    else
        echo "JDK not found. Set JAVA_HOME to a JDK 17 installation." >&2
        exit 1
    fi
fi
export JAVA_HOME
export PATH="$JAVA_HOME/bin:$PATH"
JAVA="$JAVA_HOME/bin/java"
JAVAC="$JAVA_HOME/bin/javac"
JAR="$JAVA_HOME/bin/jar"
KEYTOOL="$JAVA_HOME/bin/keytool"

BUILD_TOOLS="$ANDROID_SDK/build-tools/34.0.0"
PLATFORM_JAR="$ANDROID_SDK/platforms/android-34/android.jar"
for f in "$JAVA" "$JAVAC" "$JAR" "$KEYTOOL" \
         "$BUILD_TOOLS/aapt2" "$BUILD_TOOLS/d8" "$BUILD_TOOLS/zipalign" \
         "$BUILD_TOOLS/apksigner" "$PLATFORM_JAR"; do
    if [ ! -e "$f" ]; then
        echo "Missing build tool: $f" >&2
        exit 1
    fi
done

TFLITE_VERSION="2.16.1"
DEPS="$ROOT/build/deps"
mkdir -p "$DEPS"
if [ ! -f "$DEPS/tflite.aar" ]; then
    echo "Downloading TensorFlow Lite $TFLITE_VERSION ..."
    curl -fL --retry 3 -o "$DEPS/tflite.aar" \
        "https://repo1.maven.org/maven2/org/tensorflow/tensorflow-lite/$TFLITE_VERSION/tensorflow-lite-$TFLITE_VERSION.aar"
fi
if [ ! -f "$DEPS/tflite-api.aar" ]; then
    curl -fL --retry 3 -o "$DEPS/tflite-api.aar" \
        "https://repo1.maven.org/maven2/org/tensorflow/tensorflow-lite-api/$TFLITE_VERSION/tensorflow-lite-api-$TFLITE_VERSION.aar"
fi
rm -rf "$DEPS/tflite"
mkdir -p "$DEPS/tflite/impl" "$DEPS/tflite/api"
unzip -q -o "$DEPS/tflite.aar" classes.jar 'jni/*' -d "$DEPS/tflite/impl"
unzip -q -o "$DEPS/tflite-api.aar" classes.jar -d "$DEPS/tflite/api"
TF_IMPL_JAR="$DEPS/tflite/impl/classes.jar"
TF_API_JAR="$DEPS/tflite/api/classes.jar"

BUILD="$ROOT/build/work"
rm -rf "$BUILD"
mkdir -p "$BUILD/gen" "$BUILD/classes" "$BUILD/dex" "$BUILD/stage" "$ROOT/output"

echo "[1/6] Compiling resources ..."
"$BUILD_TOOLS/aapt2" compile --dir "$ROOT/app/res" -o "$BUILD/res.zip"
"$BUILD_TOOLS/aapt2" link \
    -o "$BUILD/base.apk" \
    -I "$PLATFORM_JAR" \
    --manifest "$ROOT/app/AndroidManifest.xml" \
    -R "$BUILD/res.zip" \
    -A "$ROOT/app/assets" \
    --java "$BUILD/gen" \
    --min-sdk-version 24 \
    --target-sdk-version 34 \
    --version-code 1 \
    --version-name 1.0 \
    --auto-add-overlay

echo "[2/6] Compiling Java sources ..."
find "$ROOT/app/src" "$BUILD/gen" -name '*.java' -print | sed 's/.*/"&"/' > "$BUILD/sources.txt"
"$JAVAC" -encoding UTF-8 -source 8 -target 8 -Xlint:-options \
    -bootclasspath "$PLATFORM_JAR" \
    -classpath "$TF_IMPL_JAR:$TF_API_JAR" \
    -d "$BUILD/classes" @"$BUILD/sources.txt"

echo "[3/6] Dexing (d8) ..."
"$JAR" cf "$BUILD/app.jar" -C "$BUILD/classes" .
"$BUILD_TOOLS/d8" --release --min-api 24 \
    --lib "$PLATFORM_JAR" \
    --output "$BUILD/dex" \
    "$BUILD/app.jar" "$TF_IMPL_JAR" "$TF_API_JAR"

echo "[4/6] Packaging APK ..."
cp "$BUILD/dex/classes.dex" "$BUILD/stage/classes.dex"
mkdir -p "$BUILD/stage/lib"
cp -r "$DEPS/tflite/impl/jni/"* "$BUILD/stage/lib/"
(cd "$BUILD/stage" && zip -q -X -r "$BUILD/base.apk" classes.dex lib)

echo "[5/6] Aligning ..."
"$BUILD_TOOLS/zipalign" -f 4 "$BUILD/base.apk" "$BUILD/aligned.apk"

echo "[6/6] Signing ..."
KEYSTORE="$ROOT/build/debug.keystore"
if [ ! -f "$KEYSTORE" ]; then
    "$KEYTOOL" -genkeypair -keystore "$KEYSTORE" \
        -storepass android -keypass android -alias androiddebugkey \
        -keyalg RSA -keysize 2048 -validity 10000 \
        -dname "CN=Android Debug,O=Android,C=US" >/dev/null 2>&1
fi
OUT="$ROOT/output/EmotionCamera-debug.apk"
"$BUILD_TOOLS/apksigner" sign \
    --ks "$KEYSTORE" \
    --ks-pass pass:android \
    --key-pass pass:android \
    --ks-key-alias androiddebugkey \
    --out "$OUT" \
    "$BUILD/aligned.apk"
"$BUILD_TOOLS/apksigner" verify "$OUT"

echo
echo "Built: $OUT"
ls -lh "$OUT"
