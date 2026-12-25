import 'package:biometric_signature/biometric_signature.dart';

/// What the server checks: the public key, and its signature over a one-time challenge.
typedef Proof = ({String publicKey, String signature});

/// The check did not succeed. [l10nKey] says what to tell the borrower.
class BiometricException implements Exception {
  BiometricException(this.l10nKey);
  final String l10nKey;
}

/// A key in the phone's secure hardware that only a fingerprint or face unlocks. No PIN fallback.
class Biometrics {
  final _plugin = BiometricSignature();

  Future<Proof> sign({required String account, required String challenge, required String prompt}) async {
    final alias = 'trustledger-$account';
    var signed = await _sign(alias, challenge, prompt);
    // First time here, or the fingerprints on this phone changed: make a new key
    if (signed.code == BiometricError.keyNotFound || signed.code == BiometricError.keyInvalidated) {
      final made = await _plugin.createKeys(
        keyAlias: alias,
        keyFormat: KeyFormat.base64,
        config: CreateKeysConfig(
          keyTypes: [KeyType.ecdsaP256],
          useDeviceCredentials: false,
          setInvalidatedByBiometricEnrollment: true,
        ),
      );
      if (made.code != BiometricError.success) throw BiometricException(_message(made.code));
      signed = await _sign(alias, challenge, prompt);
    }
    if (signed.code != BiometricError.success) throw BiometricException(_message(signed.code));
    return (publicKey: signed.publicKey!, signature: signed.signature!);
  }

  Future<SignatureResult> _sign(String alias, String challenge, String prompt) => _plugin.createSignature(
    payload: challenge,
    keyAlias: alias,
    promptMessage: prompt,
    signatureFormat: SignatureFormat.base64,
    keyFormat: KeyFormat.base64,
    config: CreateSignatureConfig(allowDeviceCredentials: false),
  );

  static String _message(BiometricError? code) => switch (code) {
    BiometricError.notAvailable || BiometricError.notEnrolled || BiometricError.notSupported => 'bio_missing',
    BiometricError.lockedOut || BiometricError.lockedOutPermanent => 'try_later',
    _ => 'bio_failed',
  };
}
