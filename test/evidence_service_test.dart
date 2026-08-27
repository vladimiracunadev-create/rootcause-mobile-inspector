/// Tests de la evidencia portable: backup, restauración y borrado.
///
/// El motivo de que existan: hasta v0.8.0 `EvidenceService` era el único
/// módulo con lógica de negocio y CERO pruebas, y ahí se escondía el fallo
/// que estos tests fijan — `rootcause-usage-baseline.json` no viajaba en el
/// backup y sobrevivía a «Borrar evidencia».
library;

import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:rootcause_mobile_inspector/platform/evidence_service.dart';

/// Los cinco archivos de evidencia más la configuración: exactamente lo que
/// debe viajar en un backup. Si se añade uno nuevo al servicio y no aquí,
/// estos tests fallan — que es justo lo que se quiere.
const _evidence = <String, String>{
  'rootcause-history.jsonl': '{"timestampMillis":1}\n',
  'rootcause-apps-baseline.json': '{"createdMillis":1,"packages":{}}',
  'rootcause-usage-baseline.json': '{"packages":{"com.ejemplo":[]}}',
  'rootcause-nearby.json': '{"devices":[]}',
  'rootcause-crashlog.txt': '=== error de ejemplo ===\n',
};
const _configName = 'rootcause-config.json';
const _configBody = '{"languageCode":"es","memoryWarningPct":25}';

Future<Directory> _seedSandbox() async {
  final dir = await Directory.systemTemp.createTemp('rootcause-evidence-');
  for (final entry in _evidence.entries) {
    await File('${dir.path}/${entry.key}').writeAsString(entry.value);
  }
  await File('${dir.path}/$_configName').writeAsString(_configBody);
  return dir;
}

Future<bool> _exists(Directory dir, String name) =>
    File('${dir.path}/$name').exists();

void main() {
  group('EvidenceService — borrado', () {
    test('borra TODA la evidencia, incluida la línea base de uso', () async {
      final dir = await _seedSandbox();
      addTearDown(() => dir.delete(recursive: true));

      await EvidenceService(dir.path).wipeEvidence();

      for (final name in _evidence.keys) {
        expect(
          await _exists(dir, name),
          isFalse,
          reason: '$name debería haberse borrado con la evidencia',
        );
      }
    });

    test(
      'conserva la configuración: borrar evidencia no es resetear',
      () async {
        final dir = await _seedSandbox();
        addTearDown(() => dir.delete(recursive: true));

        await EvidenceService(dir.path).wipeEvidence();

        expect(await _exists(dir, _configName), isTrue);
        expect(
          await File('${dir.path}/$_configName').readAsString(),
          _configBody,
        );
      },
    );

    test('borra exports, informes y backups previos del usuario', () async {
      final dir = await _seedSandbox();
      addTearDown(() => dir.delete(recursive: true));
      const generated = [
        'rootcause-snapshot-1700000000000.json',
        'rootcause-informe-1700000000000.pdf',
        'rootcause-backup-1700000000000.json',
      ];
      for (final name in generated) {
        await File('${dir.path}/$name').writeAsString('x');
      }
      // Un archivo ajeno no se toca: el borrado es selectivo, no un rm -rf.
      await File('${dir.path}/otra-app.txt').writeAsString('intacto');

      await EvidenceService(dir.path).wipeEvidence();

      for (final name in generated) {
        expect(await _exists(dir, name), isFalse, reason: name);
      }
      expect(await _exists(dir, 'otra-app.txt'), isTrue);
    });

    test('sin directorio no lanza', () async {
      final dir = await Directory.systemTemp.createTemp('rootcause-none-');
      await dir.delete();
      await expectLater(EvidenceService(dir.path).wipeEvidence(), completes);
    });
  });

  group('EvidenceService — backup y restauración', () {
    test('el backup incluye la configuración y TODA la evidencia', () async {
      final dir = await _seedSandbox();
      addTearDown(() => dir.delete(recursive: true));

      final path = await EvidenceService(
        dir.path,
      ).writeBackup(nowMillis: 1700000000000);
      final bundle =
          jsonDecode(await File(path).readAsString()) as Map<String, dynamic>;

      expect(bundle['rootcauseBackup'], EvidenceService.backupFormatVersion);
      expect(bundle['exportedAtMillis'], 1700000000000);
      expect(bundle['config'], _configBody);
      expect(bundle['history'], _evidence['rootcause-history.jsonl']);
      expect(bundle['baseline'], _evidence['rootcause-apps-baseline.json']);
      expect(bundle['usage'], _evidence['rootcause-usage-baseline.json']);
      expect(bundle['nearby'], _evidence['rootcause-nearby.json']);
      expect(bundle['crashlog'], _evidence['rootcause-crashlog.txt']);
    });

    test('backup + borrado + restauración devuelve todo tal cual', () async {
      final dir = await _seedSandbox();
      addTearDown(() => dir.delete(recursive: true));
      final service = EvidenceService(dir.path);

      final path = await service.writeBackup(nowMillis: 1700000000000);
      final backup = await File(path).readAsString();
      await service.wipeEvidence();

      expect(await service.restoreBackup(backup), isTrue);
      for (final entry in _evidence.entries) {
        expect(
          await File('${dir.path}/${entry.key}').readAsString(),
          entry.value,
          reason: '${entry.key} no se restauró con su contenido original',
        );
      }
    });

    test('un archivo ausente viaja como null y no se restaura', () async {
      final dir = await _seedSandbox();
      addTearDown(() => dir.delete(recursive: true));
      await File('${dir.path}/rootcause-nearby.json').delete();
      final service = EvidenceService(dir.path);

      final path = await service.writeBackup(nowMillis: 1);
      // Se lee ANTES de borrar: el propio archivo de backup vive en el
      // sandbox y `wipeEvidence` también se lleva los backups previos.
      final backup = await File(path).readAsString();
      final bundle = jsonDecode(backup) as Map<String, dynamic>;
      expect(bundle['nearby'], isNull);

      await service.wipeEvidence();
      expect(await service.restoreBackup(backup), isTrue);
      expect(await _exists(dir, 'rootcause-nearby.json'), isFalse);
    });

    test('rechaza contenido inválido SIN escribir nada', () async {
      final dir = await Directory.systemTemp.createTemp('rootcause-restore-');
      addTearDown(() => dir.delete(recursive: true));
      final service = EvidenceService(dir.path);

      for (final invalid in const [
        'esto no es json',
        '[]',
        '"una cadena"',
        '{}', // falta rootcauseBackup
        '{"rootcauseBackup":"1"}', // presente pero no numérico
      ]) {
        expect(
          await service.restoreBackup(invalid),
          isFalse,
          reason: 'debería rechazar: $invalid',
        );
      }
      expect(await dir.list().isEmpty, isTrue);
    });

    test('un backup previo sin la clave nueva sigue restaurando', () async {
      // Compatibilidad: los backups exportados antes de que la línea base de
      // uso entrara al formato no tienen la clave `usage`. Deben restaurar
      // el resto sin fallar.
      final dir = await Directory.systemTemp.createTemp('rootcause-legacy-');
      addTearDown(() => dir.delete(recursive: true));

      final legacy = jsonEncode({
        'rootcauseBackup': 1,
        'exportedAtMillis': 1,
        'config': _configBody,
        'history': _evidence['rootcause-history.jsonl'],
        'baseline': _evidence['rootcause-apps-baseline.json'],
        'nearby': _evidence['rootcause-nearby.json'],
        'crashlog': _evidence['rootcause-crashlog.txt'],
      });

      expect(await EvidenceService(dir.path).restoreBackup(legacy), isTrue);
      expect(await _exists(dir, 'rootcause-history.jsonl'), isTrue);
      expect(await _exists(dir, 'rootcause-usage-baseline.json'), isFalse);
    });
  });
}
