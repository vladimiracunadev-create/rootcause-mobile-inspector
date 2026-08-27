/// Evidencia portable — backup completo, restauración y borrado.
///
/// "La evidencia es tuya" en serio: sobrevive a desinstalar y a cambiar
/// de teléfono (backup JSON exportable/importable) y desaparece cuando
/// tú lo decides (borrado desde la app, sin desinstalar).
library;

import 'dart:convert';
import 'dart:io';

/// Backup, restauración y borrado de la evidencia del usuario.
///
/// Las rutas de destino de [restoreBackup] salen SIEMPRE del mapa interno
/// de archivos conocidos, nunca del contenido del backup: un archivo
/// manipulado no puede escribir fuera de esas rutas.
class EvidenceService {
  const EvidenceService(this.directoryPath);

  final String directoryPath;

  static const int backupFormatVersion = 1;

  /// La configuración viaja en el backup pero NO se borra con la evidencia:
  /// borrar evidencia no es resetear la app.
  static const _configFile = 'rootcause-config.json';

  /// Archivos de EVIDENCIA: viajan en el backup **y** se borran con
  /// «Borrar evidencia».
  ///
  /// Una sola lista para las dos operaciones, a propósito. Cuando estaban
  /// duplicadas, `rootcause-usage-baseline.json` se quedó fuera de ambas:
  /// no se respaldaba y sobrevivía al borrado. Añadir un archivo aquí lo
  /// incorpora a las dos a la vez.
  static const _evidenceFiles = <String, String>{
    'history': 'rootcause-history.jsonl',
    'baseline': 'rootcause-apps-baseline.json',
    'usage': 'rootcause-usage-baseline.json',
    'nearby': 'rootcause-nearby.json',
    'crashlog': 'rootcause-crashlog.txt',
  };

  /// Contenido de un backup: la configuración más toda la evidencia.
  static const _backupFiles = <String, String>{
    'config': _configFile,
    ..._evidenceFiles,
  };

  /// Prefijos de los archivos que genera el usuario (exports, informes y
  /// backups previos). También son evidencia y también se borran.
  static const _generatedPrefixes = <String>[
    'rootcause-snapshot-',
    'rootcause-backup-',
    'rootcause-informe-',
  ];

  /// Crea el archivo de backup en el sandbox y devuelve su ruta.
  ///
  /// Las claves ausentes en un backup antiguo simplemente no se restauran,
  /// así que añadir archivos a [_evidenceFiles] es un cambio aditivo y no
  /// invalida los backups ya exportados.
  Future<String> writeBackup({required int nowMillis}) async {
    final bundle = <String, Object?>{
      'rootcauseBackup': backupFormatVersion,
      'exportedAtMillis': nowMillis,
    };
    for (final entry in _backupFiles.entries) {
      final file = File('$directoryPath/${entry.value}');
      bundle[entry.key] = await file.exists()
          ? await file.readAsString()
          : null;
    }
    final out = File('$directoryPath/rootcause-backup-$nowMillis.json');
    await out.writeAsString(jsonEncode(bundle), flush: true);
    return out.path;
  }

  /// Restaura un backup. Devuelve `false` si el contenido no es un
  /// backup válido (nunca escribe a medias: valida antes de tocar disco).
  Future<bool> restoreBackup(String content) async {
    Object? decoded;
    try {
      decoded = jsonDecode(content);
    } on FormatException {
      return false;
    }
    if (decoded is! Map<String, dynamic> ||
        decoded['rootcauseBackup'] is! num) {
      return false;
    }
    for (final entry in _backupFiles.entries) {
      final data = decoded[entry.key];
      final file = File('$directoryPath/${entry.value}');
      if (data is String) {
        await file.writeAsString(data, flush: true);
      }
    }
    return true;
  }

  /// Borra toda la evidencia: historial, baselines (apps y uso), cercanía,
  /// registro de errores y los archivos que el usuario generó (exports,
  /// informes y backups previos).
  ///
  /// La configuración se conserva (idioma, umbrales, modo de vista):
  /// borrar evidencia no es resetear la app.
  Future<void> wipeEvidence() async {
    final dir = Directory(directoryPath);
    if (!await dir.exists()) return;
    for (final name in _evidenceFiles.values) {
      final file = File('$directoryPath/$name');
      if (await file.exists()) await file.delete();
    }
    await for (final entity in dir.list()) {
      if (entity is File) {
        final name = entity.uri.pathSegments.last;
        if (_generatedPrefixes.any(name.startsWith)) {
          await entity.delete();
        }
      }
    }
  }
}
