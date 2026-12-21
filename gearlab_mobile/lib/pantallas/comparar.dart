// Comparación de las tres cajas: condiciones equivalentes o propias, gráfica 8 y las diez preguntas.
import 'package:material_ui/material_ui.dart';

import '../datos/proyecto.dart';
import '../motor/analisis.dart';
import '../motor/modelo.dart';
import 'caja.dart';
import 'comun.dart';
import 'graficas.dart';

String textoCondiciones(Proyecto p) {
  final c = p.comunes;
  String f(String k, [int d = 0]) => c[k]!.toStringAsFixed(d);
  return p.condicionesEquivalentes
      ? 'Condiciones equivalentes: ${f('rpm_min')}–${f('rpm_max')} rpm, T = ${f('torque')} N·m, r = ${f('radio', 2)} m, i_d = ${f('i_dif', 2)}'
      : 'Condiciones propias de cada vehículo';
}

List<Resultados> resultadosComparacion(Proyecto p) =>
    [for (final c in p.cajas) calcular(parametrosDesdeCaja(c, p.condicionesEquivalentes ? p.comunes : null))];

class PantallaComparar extends StatelessWidget {
  final Proyecto p;
  const PantallaComparar(this.p, {super.key});

  static const _campos = [
    ('rpm_min', 'rpm mínimas'), ('rpm_max', 'rpm máximas'), ('rpm_ref', 'rpm de referencia'), ('rpm_cambio', 'rpm de cambio'),
    ('torque', 'Torque [N·m]'), ('radio', 'Radio de rodadura [m]'), ('i_dif', 'Diferencial i_d'),
    ('eta_caja', 'Eficiencia caja'), ('eta_dif', 'Eficiencia grupo final'),
  ];

  @override
  Widget build(BuildContext context) {
    final condiciones = textoCondiciones(p);
    final lista = resultadosComparacion(p);
    final informe = generarInforme(lista, condiciones);
    final horizontal = MediaQuery.orientationOf(context) == Orientation.landscape;
    return ListView(padding: const EdgeInsets.only(bottom: 24), children: [
      Padding(
        padding: const EdgeInsets.fromLTRB(12, 12, 12, 0),
        child: SegmentedButton<bool>(
          segments: const [
            ButtonSegment(value: true, label: Text('Equivalentes'), icon: Icon(Icons.balance)),
            ButtonSegment(value: false, label: Text('Propias'), icon: Icon(Icons.directions_car)),
          ],
          selected: {p.condicionesEquivalentes},
          onSelectionChanged: (s) {
            p.condicionesEquivalentes = s.first;
            p.guardarAjustes();
          },
        ),
      ),
      Padding(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 0),
        child: Text(
            p.condicionesEquivalentes
                ? 'Mismo régimen, torque, radio, diferencial y eficiencia: solo cambian las relaciones de cada caja.'
                : 'Cada caja con su motor, neumático, diferencial y eficiencias originales.',
            style: Theme.of(context).textTheme.bodySmall),
      ),
      if (p.condicionesEquivalentes)
        ExpansionTile(
          title: const Text('Condiciones comunes'),
          subtitle: Text(condiciones, style: Theme.of(context).textTheme.bodySmall),
          children: [
            Wrap(children: [
              for (final (k, et) in _campos)
                SizedBox(
                  width: 170,
                  child: Padding(
                    padding: const EdgeInsets.all(6),
                    child: TextFormField(
                      initialValue: '${p.comunes[k]}',
                      keyboardType: const TextInputType.numberWithOptions(decimal: true),
                      decoration: InputDecoration(labelText: et, isDense: true, border: const OutlineInputBorder()),
                      onFieldSubmitted: (t) {
                        final v = double.tryParse(t.replaceAll(',', '.'));
                        final valido = v != null && v > 0 && (!k.startsWith('eta') || v <= 1);
                        if (!valido) return aviso(context, '$et: valor no válido.');
                        final prueba = Map.of(p.comunes)..[k] = v;
                        final (err, _) = validarParametros(parametrosDesdeCaja(p.cajas.first, prueba));
                        if (err.isNotEmpty) return aviso(context, err.first);
                        p.comunes = prueba;
                        p.guardarAjustes();
                      },
                    ),
                  ),
                ),
            ]),
            TextButton(
                onPressed: () {
                  p.comunes = Map.of(comunesPredeterminados);
                  p.guardarAjustes();
                },
                child: const Text('Valores predeterminados')),
          ],
        ),
      const Encabezado('Resumen'),
      TablaAdaptable(const ['Caja', 'Marchas', 'i total 1.ª', 'i total últ.', 'Abertura', 'φ medio', 'Caída media [rpm]', 'T eje 1.ª [N·m]', 'v máx [km/h]'], [
        for (var j = 0; j < lista.length; j++)
          [
            'Caja ${j + 1}', '${lista[j].marchas.length}', n(lista[j].marchas.first.iTotal), n(lista[j].marchas.last.iTotal, 3),
            n(lista[j].abertura), n(lista[j].escalonamientoMedio, 3), n(lista[j].caidaMedia, 0),
            n(lista[j].marchas.first.tRuedaReal, 0), n(lista[j].marchas.last.vMax, 1),
          ]
      ]),
      const Encabezado('8. Comparación gráfica'),
      for (var k = 0; k < titulosComparacion.length; k++)
        Card(clipBehavior: Clip.antiAlias, child: VistaGrafica(graficaComparacion(k, lista, condiciones), alto: horizontal ? 240 : 280)),
      Encabezado('Análisis: las diez preguntas',
          accion: IconButton(
              tooltip: 'Compartir el análisis',
              icon: const Icon(Icons.ios_share),
              onPressed: () => compartirArchivo('GEARLAB_analisis.txt', informe, 'Análisis comparativo GEARLAB'))),
      Padding(
        padding: const EdgeInsets.symmetric(horizontal: 12),
        child: Text('Respuestas generadas a partir de los resultados calculados.', style: Theme.of(context).textTheme.bodySmall),
      ),
      for (var j = 0; j < lista.length; j++)
        ListTile(dense: true, title: Text('Caja ${j + 1} = ${lista[j].p.nombre}')),
      Card(
        child: SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          padding: const EdgeInsets.all(12),
          child: SelectableText(informe, style: const TextStyle(fontFamily: 'monospace', fontSize: 11.5, height: 1.35)),
        ),
      ),
    ]);
  }
}
