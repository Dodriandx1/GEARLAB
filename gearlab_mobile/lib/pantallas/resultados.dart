// Resultados por marcha de la caja seleccionada y validación analítica (error ≤ 1 %).
import 'package:material_ui/material_ui.dart';

import '../datos/proyecto.dart';
import '../motor/modelo.dart';
import '../motor/validacion.dart';
import 'comun.dart';

const columnasResultados = [
  'Marcha', 'i caja', 'i total', 'n salida [rpm]', 'ω salida [rad/s]', 'n rueda [rpm]', 'v ref [km/h]', 'v mín [km/h]',
  'v máx [km/h]', 'T salida teo [N·m]', 'T salida real [N·m]', 'T eje teo [N·m]', 'T eje real [N·m]', 'F [N]', 'φ',
  'n tras cambio [rpm]', 'Caída [rpm]',
];

List<List<String>> filasResultados(Resultados r) => [
      for (final m in [...r.marchas, ?r.reversa])
        [
          m.marcha, n(m.iCaja, 4), n(m.iTotal, 3), n(m.nSalidaRef, 0), n(m.wSalidaRef, 1), n(m.nRuedaRef, 0), n(m.vRef, 1),
          n(m.vMin, 1), n(m.vMax, 1), n(m.tSalidaTeo, 1), n(m.tSalidaReal, 1), n(m.tRuedaTeo, 0), n(m.tRuedaReal, 0),
          n(m.fuerzaReal, 0), n(m.escalonamiento, 3), n(m.rpmTrasCambio, 0), n(m.caidaRpm, 0),
        ]
    ];

class PantallaResultados extends StatelessWidget {
  final Proyecto p;
  const PantallaResultados(this.p, {super.key});

  @override
  Widget build(BuildContext context) {
    final caja = p.caja;
    final par = parametrosDesdeCaja(caja);
    final r = calcular(par);
    final (err, adv) = validarParametros(par);
    final val = validar(caja);
    final esquema = Theme.of(context).colorScheme;
    return ListView(padding: const EdgeInsets.only(bottom: 24), children: [
      Padding(
        padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(caja['nombre'] as String, style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 4),
          EstadoDatos(caja),
        ]),
      ),
      for (final e in err) Card(color: esquema.errorContainer, child: ListTile(leading: const Icon(Icons.error_outline), title: Text(e))),
      for (final a in adv) Card(child: ListTile(leading: Icon(Icons.info_outline, color: Colors.orange.shade700), title: Text(a))),
      Card(
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 12),
          child: Column(children: [
            Row(children: [
              Cifra(n(r.marchas.first.iTotal), 'i total 1.ª'),
              Cifra('${n(r.marchas.last.vMax, 0)} km/h', 'v máx'),
              Cifra('${n(r.marchas.first.tRuedaReal, 0)} N·m', 'T eje 1.ª'),
            ]),
            const SizedBox(height: 10),
            Row(children: [
              Cifra(n(r.abertura), 'Abertura i₁/i_z'),
              Cifra(n(r.escalonamientoMedio, 3), 'φ medio'),
              Cifra('${n(r.caidaMedia, 0)} rpm', 'Caída media'),
            ]),
          ]),
        ),
      ),
      const Encabezado('Parámetros de cálculo'),
      Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16),
        child: Text(
            'i_d = ${n(par.iDif, 4)} · r_d = ${n(par.radio, 4)} m · η_c = ${par.etaCaja} · η_d = ${par.etaDif} (η = ${n(par.etaTotal, 4)})\n'
            'n = ${n(par.rpmMin, 0)}–${n(par.rpmMax, 0)} rpm · n_ref = ${n(par.rpmRef, 0)} rpm · cambio a ${n(par.rpmCambio, 0)} rpm\n'
            '${par.curva.descripcion}',
            style: Theme.of(context).textTheme.bodySmall),
      ),
      const Encabezado('Resultados por marcha (a n_ref)'),
      TablaAdaptable(columnasResultados, filasResultados(r)),
      const Encabezado('Validación analítica'),
      Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16),
        child: Text('Cálculo manual independiente (v = 0.377·r·n/i_t) frente al resultado del programa. Criterio: error ≤ 1 %.',
            style: Theme.of(context).textTheme.bodySmall),
      ),
      TablaAdaptable(const ['Marcha', 'Magnitud', 'Analítico', 'Programa', 'Error [%]', 'Estado'], [
        for (final f in val)
          [f.marcha, '${f.magnitud} [${f.unidad}]', n(f.analitico, 4), n(f.software, 4), n(f.error, 4), f.cumple ? '✔ Cumple' : '✘ No cumple']
      ]),
    ]);
  }
}
