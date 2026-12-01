# VPN Super Unlimited Proxy — Quick Settings tile

A standalone add-on for the already-patched, merged APK of VPN Super Unlimited Proxy 2.36.0 (23600). It is not a selectable Morphe Manager patch. It keeps the existing DEX and resources intact and adds one DEX and one manifest service.

The system tile uses the app's monochrome key icon. On a tap, the app opens and handles Connect or Disconnect through the same activity route as its own widget. Android's normal first-time VPN consent still applies. Add **VPN Super** in the system Quick Settings editor. No extra notification is created by this add-on; the VPN app can still show its usual status notification.

Build with a JDK, Python 3.8+, Android API 34+ platform jar and Android SDK Build Tools 34+:

    ANDROID_JAR=/path/to/android.jar BUILD_TOOLS=/path/to/build-tools/34.0.0 \
      ./build.sh input.apk output.apk your-signing-key.p12

A build can replace an installed APK only if both use the same signing key. Keep your own key for future upgrades. Never commit the APK or keystore here.
