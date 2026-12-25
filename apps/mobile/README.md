# SignBridge mobile app

Follow the [project setup guide](../../README.md) to configure the assistant server and build Android or run the web preview. The [interaction guide](../../docs/HANDS_FREE_ASSISTANT.md) describes supported sign combinations and confirmations.

The Flutter UI lives in `lib/`. Android camera inference and system actions live in `android/`, and the browser implementation lives in `web/`. The model configuration in `assets/models/sign_model.json` selects the bundled classifier and label dictionary.

Run `flutter test` here for widget tests. From the repository root, run `node --test apps/mobile/test/sign_features_test.mjs` to verify the browser feature pipeline against the shared fixtures.
