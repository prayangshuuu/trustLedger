import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';

import '../design/theme.dart';
import '../l10n.dart';
import '../platform/device.dart';
import '../platform/web_bridge.dart';
import '../router.dart';
import '../state/app_state.dart';
import '../widgets/common.dart';
import '../widgets/bank_panels.dart';
import '../widgets/farm_panel.dart';
import 'scaffold.dart';

class ConnectDataScreen extends StatefulWidget {
  const ConnectDataScreen({super.key, required this.state});

  final AppState state;

  @override
  State<ConnectDataScreen> createState() => _ConnectDataScreenState();
}

class _ConnectDataScreenState extends State<ConnectDataScreen> {
  bool _uploading = false;
  bool _importing = false;
  final _paste = TextEditingController();
  void Function()? _stopDrops;

  AppState get s => widget.state;

  @override
  void initState() {
    super.initState();
    // Web: a bill photo can be dropped anywhere on the page
    if (kIsWeb) _stopDrops = listenForDrops((f) => _upload(f.bytes, f.name, detect: true));
  }

  @override
  void dispose() {
    _stopDrops?.call();
    _paste.dispose();
    super.dispose();
  }

  bool get _account => s.personaKey == 'real_user';

  Future<void> _importSampleSms() async {
    final raw = await rootBundle.loadString('assets/demo/moon_sms.json');
    final lines = ((jsonDecode(raw) as Map<String, dynamic>)['sms'] as List).cast<String>();
    if (_account) return _readSms(rawText: lines.join('\n'));
    setState(() => s.sms = lines);
  }

  /// Accounts: the server turns messages into transactions, which the borrower then checks.
  Future<void> _readSms({String? rawText, List<int>? bytes, String? filename}) async {
    setState(() => _importing = true);
    try {
      final res = await s.api.uploadSms(s.userId!, rawText: rawText, bytes: bytes, filename: filename);
      final rows = (res['transactions'] as List).cast<Map<String, dynamic>>();
      s.sms = [for (final row in rows) '${row['txn_id']}'];
      s.setTransactions(Source.sms, rows);
      _paste.clear();
    } catch (e) {
      if (mounted) showError(context, s, e);
    } finally {
      if (mounted) setState(() => _importing = false);
    }
  }

  void _usePasted(String text) {
    if (text.trim().isEmpty) return;
    if (_account) {
      _readSms(rawText: text);
    } else {
      setState(() => s.sms = text.split(RegExp(r'\r?\n')).map((l) => l.trim()).where((l) => l.isNotEmpty).toList());
    }
  }

  Future<void> _pickSmsFile() async {
    final f = await pickFile(accept: '.txt,.csv,.xml,text/plain,text/csv,text/xml');
    if (f == null) return;
    if (_account) return _readSms(bytes: f.bytes, filename: f.name);
    _usePasted(utf8.decode(f.bytes, allowMalformed: true));
  }

  Future<void> _uploadSample() async {
    final bytes = await rootBundle.load('assets/demo/desco_bill.jpg');
    await _upload(bytes.buffer.asUint8List(), 'desco_bill.jpg');
  }

  Future<void> _pickPhoto({required bool camera}) async {
    final f = await pickPhoto(camera: camera);
    if (f != null) await _upload(f.bytes, f.name, detect: true);
  }

  Future<void> _upload(List<int> bytes, String name, {bool detect = false}) async {
    setState(() => _uploading = true);
    try {
      final doc = await s.api.uploadDocument(s.userId!, bytes, name, documentType: detect ? null : 'utility_bill');
      setState(() {
        s.lastDocument = doc;
        if (doc['extracted_fields'] != null) {
          s.extractedBills.add({
            'document_type': doc['document_type'],
            ...(doc['extracted_fields'] as Map<String, dynamic>),
          });
        }
      });
    } catch (e) {
      if (mounted) showError(context, s, e);
    } finally {
      if (mounted) setState(() => _uploading = false);
    }
  }

  Widget _status(bool done) => done
      ? const Icon(Icons.check_circle, color: TColor.good, semanticLabel: 'done')
      : const Icon(Icons.add, color: TColor.ink, semanticLabel: 'add');

  @override
  Widget build(BuildContext context) {
    final fields = s.lastDocument?['extracted_fields'] as Map<String, dynamic>?;
    final docAmount = fields?['amount_bdt'];
    final docLabel = fields == null
        ? null
        : s.lastDocument?['document_type'] == 'khata_page'
        ? '${s.t('khata_done')}: ${num2((fields['entries'] as List? ?? []).length, s.lang)} ${s.t('khata_entries')}'
        : '${s.t('bill_done')}: ${fields['provider'] ?? fields['merchant_or_platform'] ?? ''}'
              '${docAmount is num ? ' · ${money(docAmount, s.lang)}' : ''}';
    return ListenableBuilder(
      listenable: s,
      builder: (context, _) => TLScaffold(
        state: s,
        title: s.t('connect_title'),
        body: ListView(
          padding: const EdgeInsets.all(TSpace.lg),
          children: [
            Text(s.t('connect_intro'), style: const TextStyle(color: TColor.lightTextMuted)),
            const SizedBox(height: TSpace.sm),
            if (s.consents.contains('sms')) ...[
              Card(
                child: ListTile(
                  key: const Key('import_sms'),
                  leading: const Icon(Icons.sms_outlined),
                  title: Text(s.t(s.isSampleBorrower ? 'import_sms' : 'src_sms')),
                  subtitle: s.sms.isEmpty ? null : Text('${num2(s.sms.length, s.lang)} ${s.t('sms_loaded')}'),
                  trailing: _importing
                      ? const SizedBox(width: 24, height: 24, child: CircularProgressIndicator(strokeWidth: 2))
                      : s.isSampleBorrower || s.sms.isNotEmpty
                      ? _status(s.sms.isNotEmpty)
                      : null,
                  onTap: _importing || !s.isSampleBorrower ? null : _importSampleSms,
                ),
              ),
              if (kIsWeb || _account)
                Card(
                  child: Padding(
                    padding: const EdgeInsets.symmetric(vertical: TSpace.sm),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(s.t('web_sms_note'), style: const TextStyle(color: TColor.lightTextMuted)),
                        const SizedBox(height: TSpace.sm),
                        TextField(
                          key: const Key('sms_paste'),
                          controller: _paste,
                          minLines: 3,
                          maxLines: 6,
                          decoration: InputDecoration(
                            hintText: s.t('paste_sms_hint'),
                            border: const OutlineInputBorder(),
                          ),
                        ),
                        const SizedBox(height: TSpace.sm),
                        Wrap(
                          spacing: TSpace.sm,
                          children: [
                            OutlinedButton(
                              key: const Key('use_pasted'),
                              onPressed: _importing ? null : () => _usePasted(_paste.text),
                              child: Text(s.t('use_pasted')),
                            ),
                            OutlinedButton.icon(
                              key: const Key('sms_txt'),
                              onPressed: _importing ? null : _pickSmsFile,
                              icon: const Icon(Icons.upload_file),
                              label: Text(s.t('upload_txt')),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                ),
            ],
            if (s.consents.contains('sms') && _account) StatementPanel(state: s),
            if ((s.consents.contains('ocr') || s.consents.contains('bills')) && !s.ocrAvailable)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: TSpace.md),
                child: Text(s.t('ocr_unavailable'), style: const TextStyle(color: TColor.warn)),
              )
            else if (s.consents.contains('ocr') || s.consents.contains('bills'))
              Card(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    ListTile(
                      key: const Key('upload_bill'),
                      leading: const Icon(Icons.receipt_long_outlined),
                      title: Text(s.t('upload_bill')),
                      subtitle: docLabel == null ? null : Text(docLabel),
                      trailing: _uploading
                          ? const SizedBox(width: 24, height: 24, child: CircularProgressIndicator(strokeWidth: 2))
                          : s.isSampleBorrower || fields != null
                          ? _status(fields != null)
                          : null,
                      onTap: _uploading || !s.isSampleBorrower ? null : _uploadSample,
                    ),
                    Padding(
                      padding: const EdgeInsets.only(bottom: TSpace.lg),
                      child: Row(
                        children: [
                          Expanded(
                            child: OutlinedButton.icon(
                              key: const Key('pick_photo'),
                              onPressed: _uploading ? null : () => _pickPhoto(camera: false),
                              icon: const Icon(Icons.photo_library_outlined),
                              label: Text(s.t('choose_photo')),
                            ),
                          ),
                          const SizedBox(width: TSpace.sm),
                          Expanded(
                            child: OutlinedButton.icon(
                              key: const Key('camera_photo'),
                              onPressed: _uploading ? null : () => _pickPhoto(camera: true),
                              icon: const Icon(Icons.photo_camera_outlined),
                              label: Text(s.t('take_photo')),
                            ),
                          ),
                        ],
                      ),
                    ),
                    if (kIsWeb)
                      Padding(
                        padding: const EdgeInsets.only(bottom: TSpace.lg),
                        child: Text(
                          s.t('drop_hint'),
                          style: const TextStyle(color: TColor.lightTextMuted, fontSize: TType.bodySmall),
                        ),
                      ),
                  ],
                ),
              ),
            if (s.consents.contains('bank')) ...[
              if (s.bankAvailable || s.sampleSession) BankPanel(state: s),
              if (s.tillAvailable || s.sampleSession) TillPanel(state: s),
            ],
            if (s.consents.contains('farm')) FarmPanel(state: s),
          ],
        ),
        bottom: FilledButton(
          key: const Key('get_score'),
          onPressed: _importing || _uploading
              ? null
              : () {
                  if (_account && (s.extractedTransactions.isNotEmpty || s.extractedBills.isNotEmpty)) {
                    context.push(Routes.review);
                  } else {
                    context.push(Routes.processing);
                  }
                },
          child: Text(
            _account && (s.extractedTransactions.isNotEmpty || s.extractedBills.isNotEmpty)
                ? s.t('review_title')
                : s.t('get_score'),
          ),
        ),
      ),
    );
  }
}
