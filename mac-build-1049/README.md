# HP Map macOS build 1.0.49

This folder contains the encrypted HP Map source archive and its Mac App Store build helper. The GitHub Actions workflow signs the MAS package, validates it, and uploads it to App Store Connect only. It does not submit the app for review or release it.

Before running the workflow, add the required repository secrets described in the local setup README. The app source archive is encrypted; do not commit the decryption key or signing material.
