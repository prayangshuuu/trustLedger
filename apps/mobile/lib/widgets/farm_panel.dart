import 'package:flutter/material.dart';

import '../design/theme.dart';
import '../l10n.dart';
import '../platform/device.dart';
import '../state/app_state.dart';
import 'common.dart';

const _crops = ['boro', 'aman'];

/// Rice farmers: checks the field on satellite images and shows a 12-month cash-flow forecast.
class FarmPanel extends StatefulWidget {
  const FarmPanel({super.key, required this.state});

  final AppState state;

  @override
  State<FarmPanel> createState() => _FarmPanelState();
}

class _FarmPanelState extends State<FarmPanel> {
  final _area = TextEditingController();
  final _lat = TextEditingController();
  final _lon = TextEditingController();
  final _picked = {'aman'};
  bool _busy = false;
  bool _noLocation = false;

  AppState get s => widget.state;

  @override
  void dispose() {
    _area.dispose();
    _lat.dispose();
    _lon.dispose();
    super.dispose();
  }

  double _num(TextEditingController c) => double.tryParse(c.text.trim()) ?? 0;

  bool get _inBangladesh => _num(_lat) >= 20.5 && _num(_lat) <= 26.7 && _num(_lon) >= 88 && _num(_lon) <= 92.7;

  bool get _valid => _num(_area) > 0 && _num(_area) <= 2000 && _inBangladesh && _picked.isNotEmpty;

  Future<void> _locate() async {
    setState(() => _busy = true);
    final p = await currentPosition();
    if (!mounted) return;
    setState(() {
      _busy = false;
      _noLocation = p == null;
      if (p != null) {
        _lat.text = p.lat.toStringAsFixed(3);
        _lon.text = p.lon.toStringAsFixed(3);
      }
    });
  }

  Future<void> _check() async {
    setState(() => _busy = true);
    try {
      s.farm = await s.api.assessFarm(s.userId!, _num(_lat), _num(_lon), _num(_area), _picked.toList());
    } catch (e) {
      if (mounted) showError(context, s, e);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Widget _field(String key, TextEditingController c, String label) => TextField(
    key: Key(key),
    controller: c,
    keyboardType: const TextInputType.numberWithOptions(decimal: true),
    decoration: InputDecoration(labelText: s.t(label), border: const OutlineInputBorder()),
    onChanged: (_) => setState(() {}),
  );

  @override
  Widget build(BuildContext context) {
    final farm = s.farm;
    final months = ((farm?['months'] as List?) ?? []).cast<Map<String, dynamic>>().where(
      (m) => (m['income_bdt'] as num) > 0 || (m['cost_bdt'] as num) > 0,
    );
    String taka(Object? v) => (v as num) > 0 ? money(v, s.lang) : '–';
    return Card(
      key: const Key('farm_panel'),
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: TSpace.sm),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              s.t('src_farm'),
              style: const TextStyle(fontWeight: TFont.semibold, fontSize: TType.titleSmall),
            ),
            const SizedBox(height: TSpace.xs),
            Text(s.t('farm_intro'), style: const TextStyle(color: TColor.lightTextMuted)),
            for (final crop in _crops)
              CheckboxListTile(
                key: Key('crop_$crop'),
                contentPadding: EdgeInsets.zero,
                controlAffinity: ListTileControlAffinity.leading,
                title: Text(s.t('crop_$crop')),
                value: _picked.contains(crop),
                onChanged: (on) => setState(() => on! ? _picked.add(crop) : _picked.remove(crop)),
              ),
            _field('farm_area', _area, 'farm_area'),
            const SizedBox(height: TSpace.sm),
            Row(
              children: [
                Expanded(child: _field('farm_lat', _lat, 'latitude')),
                const SizedBox(width: TSpace.sm),
                Expanded(child: _field('farm_lon', _lon, 'longitude')),
              ],
            ),
            if (_lat.text.isNotEmpty && _lon.text.isNotEmpty && !_inBangladesh)
              Text(s.t('farm_outside'), style: const TextStyle(color: TColor.warn)),
            if (_noLocation) Text(s.t('farm_no_location'), style: const TextStyle(color: TColor.warn)),
            const SizedBox(height: TSpace.sm),
            Wrap(
              spacing: TSpace.sm,
              runSpacing: TSpace.sm,
              children: [
                OutlinedButton.icon(
                  key: const Key('farm_here'),
                  onPressed: _busy ? null : _locate,
                  icon: const Icon(Icons.my_location),
                  label: Text(s.t('farm_here')),
                ),
                OutlinedButton(
                  key: const Key('farm_check'),
                  onPressed: _valid && !_busy ? _check : null,
                  child: Text(s.t('farm_check')),
                ),
              ],
            ),
            if (_busy) ...[
              const SizedBox(height: TSpace.sm),
              const LinearProgressIndicator(),
              Text(s.t('farm_checking')),
            ],
            if (!_busy && farm != null) ...[
              for (final c in (farm['seasons'] as List).cast<Map<String, dynamic>>())
                ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: Icon(
                    c['status'] == 'seen' ? Icons.check_circle : Icons.info_outline,
                    color: c['status'] == 'seen' ? TColor.good : TColor.warn,
                  ),
                  title: Text('${s.t('crop_${c['crop']}')}: ${s.t('farm_${c['status']}')}'),
                ),
              for (final m in months)
                Row(
                  children: [
                    Expanded(child: Text(monthName(m['month'] as String, s.lang))),
                    Expanded(child: Text('${s.t('farm_income')} ${taka(m['income_bdt'])}')),
                    Expanded(child: Text('${s.t('farm_cost')} ${taka(m['cost_bdt'])}')),
                  ],
                ),
              if (months.isNotEmpty) Text(s.t('farm_estimate'), style: const TextStyle(color: TColor.lightTextMuted)),
            ],
          ],
        ),
      ),
    );
  }
}
