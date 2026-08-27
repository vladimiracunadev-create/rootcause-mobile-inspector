import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:rootcause_mobile_inspector/core/config_store.dart';
import 'package:rootcause_mobile_inspector/core/baseline_store.dart';
import 'package:rootcause_mobile_inspector/core/models.dart';
import 'package:rootcause_mobile_inspector/core/rule_engine.dart';
import 'package:rootcause_mobile_inspector/core/usage_baseline.dart';
import 'package:rootcause_mobile_inspector/platform/capture_service.dart';
import 'package:rootcause_mobile_inspector/platform/collectors.dart';

import 'helpers.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  late Directory tmp;

  setUp(() async {
    tmp = await Directory.systemTemp.createTemp('rootcause-capture-test');
  });

  tearDown(() async {
    await tmp.delete(recursive: true);
  });

  // Sin canal nativo (tests) el colector degrada a snapshot neutro, cuyo
  // 0 % de memoria/disco produce veredicto CRÍTICO: útil justo para
  // probar la transición.
  const service = CaptureService(PlatformCollectors());

  test(
    'la PRIMERA captura crítica marca la transición (wentCritical)',
    () async {
      final outcome = await service.capture(
        config: const AppConfig(),
        directoryPath: tmp.path,
      );
      expect(outcome.verdict.severity, Severity.critical);
      expect(outcome.wentCritical, isTrue);
    },
  );

  test('crítico sostenido NO repite la alerta (solo transición)', () async {
    await service.capture(config: const AppConfig(), directoryPath: tmp.path);
    final second = await service.capture(
      config: const AppConfig(),
      directoryPath: tmp.path,
    );
    expect(second.verdict.severity, Severity.critical);
    expect(second.wentCritical, isFalse);
    expect(second.history, hasLength(2));
  });

  test('el motor genera new-apps con severidad y evidencia', () {
    const engine = RuleEngine();
    final verdict = engine.evaluate(
      buildSnapshot(),
      newApps: [
        buildAppRisk(packageName: 'com.n1', label: 'Uno', sideloaded: true),
        buildAppRisk(packageName: 'com.n2', label: 'Dos'),
      ],
    );
    final finding = verdict.findings.singleWhere((f) => f.id == 'new-apps');
    expect(finding.severity, Severity.warning);
    expect(finding.args[0], '2');
    expect(finding.args[1], contains('Uno'));
    expect(finding.args[2], '1'); // una de ellas con sideload
  });

  test('sin apps nuevas no hay hallazgo new-apps', () {
    const engine = RuleEngine();
    final verdict = engine.evaluate(buildSnapshot());
    expect(verdict.findings.where((f) => f.id == 'new-apps'), isEmpty);
  });

  group('CaptureOutcome.reevaluate — el contexto sobrevive al cambio', () {
    // Una captura con las cuatro familias de hallazgo que dependen del
    // contexto reunido durante la captura, no del snapshot.
    CaptureOutcome outcomeWithContext() {
      final espia = buildAppRisk(
        packageName: 'com.espia',
        label: 'Espía',
        specialFlags: const ['accessibility-service'],
      );
      final nueva = buildAppRisk(packageName: 'com.nueva', label: 'Nueva');
      final snapshot = buildSnapshot(apps: [espia, nueva]);
      const engine = RuleEngine();
      final anomalies = [
        AppUsageAnomaly(
          app: espia,
          metric: UsageMetric.data,
          baselineValue: 2 * 1024 * 1024,
          currentValue: 700 * 1024 * 1024,
        ),
      ];
      final verdict = engine.evaluate(
        snapshot,
        newApps: [nueva],
        permGains: [
          AppPermGain(app: espia, gained: const ['RECORD_AUDIO']),
        ],
        usageAnomalies: anomalies,
      );
      return CaptureOutcome(
        snapshot: snapshot,
        verdict: verdict,
        history: const [],
        wentCritical: false,
        baselineDiff: BaselineDiff(
          newApps: [nueva],
          permissionGains: [
            AppPermGain(app: espia, gained: const ['RECORD_AUDIO']),
          ],
        ),
        usageAnomalies: anomalies,
        recentInstalls: const {'com.nueva'},
      );
    }

    test('reevaluar con otros umbrales CONSERVA los hallazgos de contexto', () {
      final outcome = outcomeWithContext();
      final antes = outcome.verdict.findings.map((f) => f.id).toSet();
      expect(
        antes,
        containsAll(<String>[
          'new-apps',
          'perm-escalation',
          'app-usage-anomaly',
        ]),
      );

      final despues = outcome.reevaluate(
        const RuleThresholds(memoryWarningRatio: 0.9),
      );

      expect(
        despues.findings.map((f) => f.id).toSet(),
        containsAll(antes),
        reason: 'cambiar un umbral no debe borrar hallazgos ya detectados',
      );
      expect(despues.score, greaterThanOrEqualTo(outcome.verdict.score));
    });

    test('el umbral nuevo SÍ se aplica al reevaluar', () {
      final outcome = outcomeWithContext();
      expect(
        outcome.verdict.findings.where((f) => f.id == 'mem-pressure'),
        isEmpty,
      );

      // Con un umbral absurdo, el 50 % de memoria disponible del escenario
      // por defecto pasa a ser presión de memoria.
      final estricto = outcome.reevaluate(
        const RuleThresholds(memoryWarningRatio: 0.9, memoryCriticalRatio: 0.8),
      );
      expect(
        estricto.findings.where((f) => f.id == 'mem-pressure'),
        hasLength(1),
      );
    });

    test('la captura recoge anomalías e instalaciones recientes', () async {
      // En un sandbox sin apps (canal nativo ausente) ambos vienen vacíos,
      // pero el contrato existe: el contexto viaja en el resultado.
      final outcome = await service.capture(
        config: const AppConfig(),
        directoryPath: tmp.path,
      );
      expect(outcome.usageAnomalies, isEmpty);
      expect(outcome.recentInstalls, isEmpty);
    });
  });
}
