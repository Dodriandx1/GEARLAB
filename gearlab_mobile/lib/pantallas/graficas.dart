// Las ocho gráficas del docente, dibujadas con fl_chart a partir de los resultados calculados:
// valores al tocar, zoom con dos dedos, pantalla completa y exportación a PNG.
import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/rendering.dart';
import 'package:material_ui/material_ui.dart';
import 'package:path_provider/path_provider.dart';
import 'package:share_plus/share_plus.dart';
import 'dart:io';

import '../motor/modelo.dart';

const coloresSerie = [
  Color(0xFF2878E0), Color(0xFFF26B2E), Color(0xFF14B89A), Color(0xFFF2A007),
  Color(0xFFE5609C), Color(0xFF138D2E), Color(0xFF7C4DFF), Color(0xFF8D6E63),
];

const titulosGraficas = [
  '1. Relación de transmisión por marcha',
  '2. Velocidad del vehículo vs. rpm',
  '3. Torque en el eje motriz vs. rpm',
  '4. Torque disponible vs. velocidad',
  '5. Escalonamiento (dientes de sierra)',
  '6. Velocidad máxima teórica por marcha',
  '7. Multiplicación del torque por marcha',
];

const titulosComparacion = [
  '8a. Relaciones de transmisión',
  '8b. Velocidad máxima por marcha',
  '8c. Torque en la rueda por marcha',
  '8d. Escalonamiento φ por cambio',
  '8e. Dientes de sierra de las tres cajas',
];

class Serie {
  final String nombre;
  final Color color;
  final List<double> x, y;
  final bool discontinua;
  final bool enLeyenda;
  Serie(this.nombre, this.color, this.x, this.y, {this.discontinua = false, this.enLeyenda = true});
}

class SerieBarras {
  final String nombre;
  final Color? color; // null = un color por barra
  final List<double> valores;
  SerieBarras(this.nombre, this.color, this.valores);
}

/// Descripción completa de una gráfica (independiente del widget que la dibuja).
class Grafica {
  final String titulo, subtitulo, ejeX, ejeY;
  final List<String> etiquetas; // barras
  final List<SerieBarras> barras;
  final List<Serie> lineas;
  final int decimales;
  final bool puntos;
  Grafica.barras(this.titulo, this.subtitulo, this.etiquetas, this.barras, this.ejeX, this.ejeY, [this.decimales = 2])
      : lineas = const [],
        puntos = false;
  Grafica.lineas(this.titulo, this.subtitulo, this.lineas, this.ejeX, this.ejeY, {this.puntos = false, this.decimales = 1})
      : etiquetas = const [],
        barras = const [];
  bool get esBarras => barras.isNotEmpty;
}

/// Gráficas 1–7 de una caja.
Grafica graficaCaja(int k, Resultados r) {
  final p = r.p;
  final nombres = [for (final m in r.marchas) m.marcha];
  final sub = p.nombre;
  final curva = p.curva.descripcion;
  switch (k) {
    case 0:
      return Grafica.barras(titulosGraficas[0], sub, [...nombres, if (r.reversa != null) 'R'], [
        SerieBarras('i caja', null, [for (final m in r.marchas) m.iCaja, if (r.reversa != null) r.reversa!.iCaja])
      ], 'Marcha', 'Relación i [-]', 3);
    case 1:
    case 2:
    case 3:
      final (rpm, cur) = curvas(p, 60);
      final series = [
        for (var j = 0; j < cur.length; j++)
          Serie(cur[j].marcha, coloresSerie[j % coloresSerie.length], k == 3 ? cur[j].v : rpm,
              k == 1 ? cur[j].v : cur[j].tRuedaReal)
      ];
      return switch (k) {
        1 => Grafica.lineas(titulosGraficas[1], sub, series, 'Régimen del motor [rpm]', 'Velocidad [km/h]'),
        2 => Grafica.lineas(titulosGraficas[2], '$sub · real (η = ${p.etaTotal.toStringAsFixed(3)}) · $curva', series,
            'Régimen del motor [rpm]', 'Torque en el eje [N·m]', decimales: 0),
        _ => Grafica.lineas(titulosGraficas[3], '$sub · $curva', series, 'Velocidad [km/h]', 'Torque en el eje [N·m]',
            decimales: 0),
      };
    case 4:
      final (v, n) = diagramaSierra(p);
      return Grafica.lineas(titulosGraficas[4], '$sub · cambio a ${p.rpmCambio.toStringAsFixed(0)} rpm', [
        for (var j = 0; j < nombres.length; j++)
          Serie(nombres[j], coloresSerie[j % coloresSerie.length], v.sublist(2 * j, 2 * j + 2), n.sublist(2 * j, 2 * j + 2)),
        for (var j = 0; j + 1 < nombres.length; j++)
          Serie('Cambio ${nombres[j]}→${nombres[j + 1]}', Colors.grey, [v[2 * j + 1], v[2 * j + 2]],
              [n[2 * j + 1], n[2 * j + 2]], discontinua: true, enLeyenda: false),
      ], 'Velocidad [km/h]', 'Régimen del motor [rpm]', decimales: 0);
    case 5:
      return Grafica.barras(titulosGraficas[5], '$sub · a ${p.rpmMax.toStringAsFixed(0)} rpm', nombres,
          [SerieBarras('v máx', null, [for (final m in r.marchas) m.vMax])], 'Marcha', 'Velocidad [km/h]', 1);
    default:
      return Grafica.barras(titulosGraficas[6], '$sub · a ${p.rpmRef.toStringAsFixed(0)} rpm', nombres, [
        SerieBarras('Teórico', const Color(0xFF9FB7D3), [for (final m in r.marchas) m.tRuedaTeo]),
        SerieBarras('Real', const Color(0xFF14B89A), [for (final m in r.marchas) m.tRuedaReal]),
      ], 'Marcha', 'Torque en el eje [N·m]', 0);
  }
}

/// Gráfica 8 (a–e): comparación de las tres cajas.
Grafica graficaComparacion(int k, List<Resultados> lista, String condiciones) {
  final zmax = lista.map((r) => r.marchas.length).reduce(math.max);
  final etq = [for (var j = 0; j < zmax; j++) '${j + 1}.ª'];
  List<double> col(Resultados r, double Function(ResultadoMarcha) f) =>
      [for (var j = 0; j < zmax; j++) j < r.marchas.length ? f(r.marchas[j]) : 0];
  switch (k) {
    case 0:
    case 1:
    case 2:
      final (f, ylab, dec) = [
        ((ResultadoMarcha m) => m.iCaja, 'Relación i [-]', 2),
        ((ResultadoMarcha m) => m.vMax, 'Velocidad máx. [km/h]', 0),
        ((ResultadoMarcha m) => m.tRuedaReal, 'Torque en la rueda [N·m]', 0),
      ][k];
      return Grafica.barras(titulosComparacion[k], condiciones, etq, [
        for (var j = 0; j < lista.length; j++) SerieBarras('Caja ${j + 1}', coloresSerie[j], col(lista[j], f))
      ], 'Marcha', ylab, dec);
    case 3:
      return Grafica.lineas(titulosComparacion[3], condiciones, [
        for (var j = 0; j < lista.length; j++)
          Serie('Caja ${j + 1}', coloresSerie[j], [for (var q = 1; q < lista[j].marchas.length; q++) q.toDouble()],
              [for (var q = 0; q + 1 < lista[j].marchas.length; q++) lista[j].marchas[q].escalonamiento!])
      ], 'Cambio k → k+1', 'φ = i_k / i_k+1', puntos: true, decimales: 3);
    default:
      return Grafica.lineas(titulosComparacion[4], condiciones, [
        for (var j = 0; j < lista.length; j++)
          () {
            final (v, n) = diagramaSierra(lista[j].p);
            return Serie('Caja ${j + 1}', coloresSerie[j], v, n);
          }()
      ], 'Velocidad [km/h]', 'Régimen del motor [rpm]', decimales: 0);
  }
}

String _num(double v, int dec) => v.toStringAsFixed(dec);

/// Paso "redondo" para las marcas de los ejes.
double _paso(double rango) {
  if (rango <= 0) return 1;
  final bruto = rango / 5;
  final base = math.pow(10, (math.log(bruto) / math.ln10).floor()).toDouble();
  for (final m in [1, 2, 2.5, 5, 10]) {
    if (bruto <= m * base) return m * base;
  }
  return 10 * base;
}

class VistaGrafica extends StatelessWidget {
  final Grafica g;
  final double alto;
  final bool conAcciones;
  final GlobalKey _clave = GlobalKey();
  VistaGrafica(this.g, {super.key, this.alto = 320, this.conAcciones = true});

  @override
  Widget build(BuildContext context) {
    final esquema = Theme.of(context).colorScheme;
    final texto = Theme.of(context).textTheme;
    final leyenda = g.esBarras
        ? [for (final s in g.barras) if (s.color != null) (s.nombre, s.color!)]
        : [for (final s in g.lineas) if (s.enLeyenda) (s.nombre, s.color)];
    return RepaintBoundary(
      key: _clave,
      child: Container(
        color: esquema.surfaceContainerLowest,
        padding: const EdgeInsets.fromLTRB(12, 10, 12, 8),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Expanded(child: Text(g.titulo, style: texto.titleSmall?.copyWith(fontWeight: FontWeight.bold))),
            if (conAcciones) ...[
              IconButton(
                  tooltip: 'Pantalla completa',
                  visualDensity: VisualDensity.compact,
                  icon: const Icon(Icons.open_in_full, size: 20),
                  onPressed: () => Navigator.of(context).push(MaterialPageRoute(
                      builder: (_) => Scaffold(
                          appBar: AppBar(title: Text(g.titulo)),
                          body: SafeArea(
                              child: Padding(
                                  padding: const EdgeInsets.all(8),
                                  child: LayoutBuilder(
                                      builder: (c, s) => VistaGrafica(g, alto: s.maxHeight - 90, conAcciones: false)))))))),
              IconButton(
                  tooltip: 'Exportar PNG',
                  visualDensity: VisualDensity.compact,
                  icon: const Icon(Icons.ios_share, size: 20),
                  onPressed: () => exportarPng(context)),
            ],
          ]),
          Text(g.subtitulo, style: texto.bodySmall?.copyWith(color: esquema.onSurfaceVariant)),
          const SizedBox(height: 8),
          SizedBox(height: alto, child: g.esBarras ? _barras(context) : _lineas(context)),
          if (leyenda.length > 1)
            Padding(
              padding: const EdgeInsets.only(top: 6),
              child: Wrap(spacing: 12, runSpacing: 4, children: [
                for (final (n, c) in leyenda)
                  Row(mainAxisSize: MainAxisSize.min, children: [
                    Container(width: 12, height: 12, color: c),
                    const SizedBox(width: 4),
                    Text(n, style: texto.bodySmall),
                  ])
              ]),
            ),
          Text('Toque un punto para ver su valor · pellizque para ampliar',
              style: texto.labelSmall?.copyWith(color: esquema.outline)),
        ]),
      ),
    );
  }

  FlTitlesData _titulos(BuildContext context, double pasoY, {Widget Function(double, TitleMeta)? inferior}) {
    final estilo = Theme.of(context).textTheme.labelSmall;
    return FlTitlesData(
      topTitles: const AxisTitles(),
      rightTitles: const AxisTitles(),
      leftTitles: AxisTitles(
          axisNameWidget: Text(g.ejeY, style: estilo),
          axisNameSize: 18,
          sideTitles: SideTitles(
              showTitles: true,
              reservedSize: 46,
              interval: pasoY,
              // fl_chart rotula también el borde (p. ej. 5.3) aunque no sea múltiplo del paso y se encima.
              getTitlesWidget: (v, meta) => (v == meta.max || v == meta.min) && ((v / pasoY) - (v / pasoY).round()).abs() > 1e-6
                  ? const SizedBox.shrink()
                  : defaultGetTitle(v, meta))),
      bottomTitles: AxisTitles(
          axisNameWidget: Text(g.ejeX, style: estilo),
          axisNameSize: 18,
          sideTitles: SideTitles(showTitles: true, reservedSize: 26, getTitlesWidget: inferior ?? defaultGetTitle)),
    );
  }

  Widget _barras(BuildContext context) {
    final grupos = <BarChartGroupData>[];
    final n = g.barras.length;
    var ymax = 0.0;
    for (var i = 0; i < g.etiquetas.length; i++) {
      grupos.add(BarChartGroupData(x: i, barsSpace: 2, barRods: [
        for (var s = 0; s < n; s++)
          BarChartRodData(
              toY: g.barras[s].valores[i],
              color: g.barras[s].color ?? coloresSerie[i % coloresSerie.length],
              width: n == 1 ? 22 : (40 / n).clamp(6, 16),
              borderRadius: const BorderRadius.vertical(top: Radius.circular(3)))
      ]));
      for (final s in g.barras) {
        ymax = math.max(ymax, s.valores[i]);
      }
    }
    final paso = _paso(ymax);
    return BarChart(
      BarChartData(
        barGroups: grupos,
        maxY: (ymax / paso).ceil() * paso + paso * 0.3,
        gridData: FlGridData(drawVerticalLine: false, horizontalInterval: paso),
        borderData: FlBorderData(show: false),
        titlesData: _titulos(context, paso,
            inferior: (v, meta) => SideTitleWidget(
                meta: meta,
                child: Text(v.toInt() < g.etiquetas.length ? g.etiquetas[v.toInt()] : '',
                    style: Theme.of(context).textTheme.labelSmall))),
        barTouchData: BarTouchData(
          touchTooltipData: BarTouchTooltipData(
            getTooltipItem: (grupo, gi, barra, bi) => BarTooltipItem(
                '${g.etiquetas[grupo.x]}${n > 1 ? ' · ${g.barras[bi].nombre}' : ''}\n${_num(barra.toY, g.decimales)}',
                const TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 12)),
          ),
        ),
      ),
      transformationConfig: const FlTransformationConfig(scaleAxis: FlScaleAxis.horizontal, minScale: 1, maxScale: 6),
    );
  }

  Widget _lineas(BuildContext context) {
    final todosX = [for (final s in g.lineas) ...s.x], todosY = [for (final s in g.lineas) ...s.y];
    final xmin = todosX.reduce(math.min), xmax = todosX.reduce(math.max);
    final ymin = math.min(0.0, todosY.reduce(math.min)), ymax = todosY.reduce(math.max);
    final pasoY = _paso(ymax - ymin), pasoX = _paso(xmax - xmin);
    return LineChart(
      LineChartData(
        minX: g.puntos ? xmin - 0.3 : xmin,
        maxX: g.puntos ? xmax + 0.3 : xmax,
        minY: ymin,
        maxY: (ymax / pasoY).ceil() * pasoY,
        gridData: FlGridData(horizontalInterval: pasoY, verticalInterval: pasoX),
        borderData: FlBorderData(show: false),
        titlesData: _titulos(context, pasoY),
        lineBarsData: [
          for (final s in g.lineas)
            LineChartBarData(
              spots: [for (var i = 0; i < s.x.length; i++) FlSpot(s.x[i], s.y[i])],
              color: s.color,
              barWidth: s.discontinua ? 1.2 : 2.4,
              dashArray: s.discontinua ? [5, 4] : null,
              dotData: FlDotData(show: g.puntos),
            )
        ],
        lineTouchData: LineTouchData(
          touchTooltipData: LineTouchTooltipData(
            fitInsideHorizontally: true,
            fitInsideVertically: true,
            getTooltipItems: (puntos) => [
              for (final t in puntos)
                LineTooltipItem(
                    '${g.lineas[t.barIndex].nombre}: ${_num(t.y, g.decimales)} @ ${_num(t.x, g.puntos ? 0 : 1)}',
                    TextStyle(color: g.lineas[t.barIndex].color, fontWeight: FontWeight.bold, fontSize: 11))
            ],
          ),
        ),
      ),
      transformationConfig: const FlTransformationConfig(scaleAxis: FlScaleAxis.free, minScale: 1, maxScale: 8),
    );
  }

  Future<void> exportarPng(BuildContext context) async {
    final objeto = _clave.currentContext?.findRenderObject() as RenderRepaintBoundary?;
    if (objeto == null) return;
    final imagen = await objeto.toImage(pixelRatio: 3);
    final datos = await imagen.toByteData(format: ui.ImageByteFormat.png);
    if (datos == null) return;
    final nombre = g.titulo.replaceAll(RegExp(r'[^A-Za-z0-9]+'), '_');
    final f = File('${(await getTemporaryDirectory()).path}/GEARLAB_$nombre.png');
    await f.writeAsBytes(datos.buffer.asUint8List());
    await SharePlus.instance.share(ShareParams(files: [XFile(f.path)], text: g.titulo));
  }
}
