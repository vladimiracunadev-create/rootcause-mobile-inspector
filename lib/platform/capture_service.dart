/// Flujo de captura unificado — lo ejecutan la app abierta y el Worker de
/// segundo plano con EXACTAMENTE la misma política: colecta, baseline de
/// apps, motor de reglas con historial, persistencia y detección de
/// transición a crítico. Cero copias que puedan divergir.
library;

import 'dart:io';

import '../core/baseline_store.dart';
import '../core/config_store.dart';
import '../core/history_store.dart';
import '../core/models.dart';
import '../core/rule_engine.dart';
import '../core/snapshot_json.dart';
import '../core/usage_baseline.dart';
import 'collectors.dart';

/// Resultado completo de una captura: lo que la UI y el Worker necesitan
/// para decidir qué mostrar y qué notificar.
class CaptureOutcome {
  const CaptureOutcome({
    required this.snapshot,
    required this.verdict,
    required this.history,
    required this.wentCritical,
    this.baselineDiff = const BaselineDiff(),
    this.usageAnomalies = const [],
    this.recentInstalls = const {},
  });

  final Snapshot snapshot;
  final Verdict verdict;
  final List<HistoryRow> history;

  /// `true` solo en la TRANSICIÓN a crítico (la captura anterior no lo
  /// era): así la alerta avisa una vez, no cada 15 minutos.
  final bool wentCritical;

  /// Ciclo de vida de apps desde la captura anterior (nuevas /
  /// actualizadas / eliminadas).
  final BaselineDiff baselineDiff;

  /// Apps que se despegaron de su propio hábito de consumo en esta captura.
  final List<AppUsageAnomaly> usageAnomalies;

  /// Paquetes instalados dentro de la ventana de correlación temporal.
  final Set<String> recentInstalls;

  /// Apps nuevas con superficie riesgosa o sideload — el caso que
  /// merece notificación aunque el veredicto global no sea crítico.
  List<AppRisk> get riskyNewApps => baselineDiff.newApps
      .where((a) => a.severity != Severity.normal || a.sideloaded)
      .toList();

  /// Reevalúa ESTA captura con umbrales nuevos, sin volver a colectar.
  ///
  /// Conserva el contexto que la captura ya había reunido (apps nuevas,
  /// escaladas de permisos, anomalías de consumo e instalaciones
  /// recientes). Reevaluar sin él haría desaparecer de la pantalla cuatro
  /// familias de hallazgo —`new-apps`, `perm-escalation`,
  /// `app-usage-anomaly` y `load-rising-suspect`— con solo tocar un ajuste,
  /// y `new-apps` es transitorio: no volvería a reportarse nunca.
  ///
  /// [history] debe EXCLUIR esta misma captura si ya se anexó al historial;
  /// si no, la serie de tendencia la contaría dos veces.
  Verdict reevaluate(
    RuleThresholds thresholds, {
    List<HistoryRow> history = const [],
  }) => RuleEngine(thresholds: thresholds).evaluate(
    snapshot,
    history: history,
    newApps: baselineDiff.newApps,
    permGains: baselineDiff.permissionGains,
    usageAnomalies: usageAnomalies,
    recentInstalls: recentInstalls,
  );
}

/// La única política de captura del sistema.
///
/// Con [directoryPath] nulo se evalúa en vivo sin persistir nada, que es
/// el modo que usan los tests de widget.
class CaptureService {
  const CaptureService(this.collectors);

  final PlatformCollectors collectors;

  Future<CaptureOutcome> capture({
    required AppConfig config,
    String? directoryPath,
  }) async {
    final snapshot = await collectors.collect();

    var prior = const <HistoryRow>[];
    var diff = const BaselineDiff();
    var usageAnomalies = const <AppUsageAnomaly>[];
    var recentInstalls = const <String>{};
    HistoryStore? store;
    if (directoryPath != null) {
      store = HistoryStore(directoryPath);
      try {
        prior = await store.recent();
        final baseline = BaselineStore(directoryPath);
        diff = await baseline.diffAndUpdate(
          snapshot.apps,
          nowMillis: snapshot.timestampMillis,
          auditSupported: snapshot.device.appsAuditSupported,
        );
        // Después del diff: una app recién instalada ya tiene su fecha
        // registrada y puede correlacionarse con el deterioro de recursos.
        recentInstalls = await baseline.installedWithin(
          RuleEngine.installCorrelationWindow,
          nowMillis: snapshot.timestampMillis,
        );
        usageAnomalies = await UsageBaselineStore(directoryPath)
            .updateAndDetect(
              snapshot.apps,
              nowMillis: snapshot.timestampMillis,
              auditSupported: snapshot.device.appsAuditSupported,
            );
      } on FileSystemException {
        // Sin historial/baseline no se bloquea el diagnóstico en vivo.
      }
    }

    final verdict = RuleEngine(thresholds: config.thresholds).evaluate(
      snapshot,
      history: prior,
      newApps: diff.newApps,
      permGains: diff.permissionGains,
      usageAnomalies: usageAnomalies,
      recentInstalls: recentInstalls,
    );

    final wentCritical =
        verdict.severity == Severity.critical &&
        (prior.isEmpty || prior.first.severity != Severity.critical);

    var history = prior;
    if (store != null) {
      try {
        // La captura se sella al anexarse (cadena de hashes) — ver
        // HistoryStore.append.
        await store.append(SnapshotJson.toMap(snapshot, verdict, diff: diff));
        history = await store.recent();
      } on FileSystemException {
        history = prior;
      }
    }

    return CaptureOutcome(
      snapshot: snapshot,
      verdict: verdict,
      history: history,
      wentCritical: wentCritical,
      baselineDiff: diff,
      usageAnomalies: usageAnomalies,
      recentInstalls: recentInstalls,
    );
  }
}
