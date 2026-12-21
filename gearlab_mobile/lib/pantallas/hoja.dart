// Hoja de cálculo con el formato y procedimiento de la hoja del docente.
import 'package:material_ui/material_ui.dart';

import '../datos/proyecto.dart';
import '../motor/hoja.dart';
import 'comun.dart';

class PantallaHoja extends StatefulWidget {
  final Proyecto p;
  const PantallaHoja(this.p, {super.key});
  @override
  State<PantallaHoja> createState() => _PantallaHojaState();
}

class _PantallaHojaState extends State<PantallaHoja> {
  final rpm = TextEditingController(), par = TextEditingController();
  int? cajaMostrada;

  void _cargarValores() {
    final (r, t) = valoresPorDefecto(widget.p.caja);
    rpm.text = r.toStringAsFixed(r == r.roundToDouble() ? 0 : 2);
    par.text = t.toStringAsFixed(t == t.roundToDouble() ? 0 : 2);
    cajaMostrada = widget.p.seleccionada;
  }

  @override
  Widget build(BuildContext context) {
    if (cajaMostrada != widget.p.seleccionada) _cargarValores();
    final n_ = double.tryParse(rpm.text.replaceAll(',', '.')), t = double.tryParse(par.text.replaceAll(',', '.'));
    final valido = n_ != null && n_ > 0 && t != null && t > 0;
    final h = valido ? calcularHoja(widget.p.caja, n_, t) : null;
    final texto = Theme.of(context).textTheme;
    return ListView(padding: const EdgeInsets.only(bottom: 24), children: [
      Padding(
        padding: const EdgeInsets.fromLTRB(12, 12, 12, 0),
        child: Row(children: [
          for (final (c, et) in [(rpm, 'RPM del motor'), (par, 'Par motor [N·m]')])
            Expanded(
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 4),
                child: TextField(
                  controller: c,
                  keyboardType: const TextInputType.numberWithOptions(decimal: true),
                  onChanged: (_) => setState(() {}),
                  decoration: InputDecoration(labelText: et, border: const OutlineInputBorder(), isDense: true),
                ),
              ),
            ),
          IconButton(
            tooltip: 'Guardar estos valores en la caja',
            icon: const Icon(Icons.save_outlined),
            onPressed: !valido
                ? null
                : () async {
                    widget.p.caja['hoja'] = {'rpm_motor': n_, 'par_motor': t};
                    await widget.p.guardar();
                    if (context.mounted) aviso(context, 'Valores de la hoja guardados.');
                  },
          ),
        ]),
      ),
      if (h == null)
        const ListTile(title: Text('Las rpm y el par deben ser números positivos.'))
      else ...[
        const Encabezado('1. Relación de transmisión en la caja'),
        TablaAdaptable(const ['Marcha', 'Engranajes', 'Relación', 'RPM salida', 'Par salida [N·m]', 'Par real [N·m]'], [
          for (final f in h.filas)
            [f.marcha, f.formula, '${n(f.iCaja)} : 1', n(f.rpmSalida, 0), n(f.parSalida), n(f.parSalidaReal)]
        ]),
        if (h.dientes.isNotEmpty) ...[
          const Encabezado('Número de dientes'),
          TablaAdaptable(const ['Engranaje', 'Dientes'], [for (final (z, d) in h.dientes) [z, '$d']]),
        ],
        const Encabezado('2. Relación del diferencial'),
        ListTile(
          title: Text('i_difer = ${h.zp != null ? '${h.zc} / ${h.zp} = ' : ''}${n(h.iDif, 4)}'),
          subtitle: Text(h.zp != null ? 'Corona Zc = ${h.zc} · piñón de ataque Zp = ${h.zp}' : 'Relación ingresada'),
        ),
        const Encabezado('3–5. Relación total, árbol de accionamiento y velocidad'),
        TablaAdaptable(const ['Marcha', 'i total', 'n árbol [rpm]', 'Vv [km/h]'], [
          for (final f in h.filas) [f.marcha, n(f.iTotal), n(f.nArbol, 1), n(f.vv)]
        ]),
        const Encabezado('6. Neumático'),
        TablaAdaptable(const ['Radio', 'Valor [mm]'], [
          ['R nominal', n(h.radios['r_nominal'], 1)],
          ['R estático', n(h.radios['r_estatico'], 1)],
          ['R dinámico (usado en Vv)', n(h.radios['r_dinamico'], 1)],
        ]),
        Padding(
          padding: const EdgeInsets.all(16),
          child: Text('Vv = 2·π·R_din·n_M·6·10⁻⁵ / i_total · η de la caja en el par real = ${h.etaCaja}', style: texto.bodySmall),
        ),
      ],
    ]);
  }
}
