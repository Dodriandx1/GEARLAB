// Piezas de interfaz compartidas.
import 'package:material_ui/material_ui.dart';

import '../motor/modelo.dart';

class Encabezado extends StatelessWidget {
  final String texto;
  final Widget? accion;
  const Encabezado(this.texto, {super.key, this.accion});
  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.fromLTRB(16, 18, 12, 6),
        child: Row(children: [
          Expanded(
              child: Text(texto,
                  style: Theme.of(context).textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.bold, color: Theme.of(context).colorScheme.primary))),
          ?accion,
        ]),
      );
}

class Cifra extends StatelessWidget {
  final String valor, etiqueta;
  const Cifra(this.valor, this.etiqueta, {super.key});
  @override
  Widget build(BuildContext context) => Expanded(
        child: Column(children: [
          Text(valor,
              style: Theme.of(context).textTheme.titleMedium?.copyWith(
                  fontWeight: FontWeight.bold, color: Theme.of(context).colorScheme.secondary)),
          Text(etiqueta, style: Theme.of(context).textTheme.labelSmall),
        ]),
      );
}

/// Indicador de verificación: las cajas con datos de ejemplo no se presentan como datos oficiales.
class EstadoDatos extends StatelessWidget {
  final Caja caja;
  const EstadoDatos(this.caja, {super.key});
  @override
  Widget build(BuildContext context) {
    final ejemplo = caja['datos_ejemplo'] == true;
    final esquema = Theme.of(context).colorScheme;
    return Chip(
      visualDensity: VisualDensity.compact,
      avatar: Icon(ejemplo ? Icons.warning_amber_rounded : Icons.verified_outlined, size: 18,
          color: ejemplo ? Colors.orange.shade800 : esquema.secondary),
      label: Text(ejemplo ? 'Datos de ejemplo — no verificados' : 'Datos de la fuente indicada'),
      backgroundColor: ejemplo ? Colors.orange.withValues(alpha: 0.12) : esquema.secondaryContainer.withValues(alpha: 0.5),
    );
  }
}

/// Tabla que se desplaza en horizontal cuando no cabe (teléfonos) y ocupa el ancho en tablets.
class TablaAdaptable extends StatelessWidget {
  final List<String> columnas;
  final List<List<String>> filas;
  const TablaAdaptable(this.columnas, this.filas, {super.key});
  @override
  Widget build(BuildContext context) => LayoutBuilder(
        builder: (context, limites) => SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          padding: const EdgeInsets.symmetric(horizontal: 8),
          child: ConstrainedBox(
            constraints: BoxConstraints(minWidth: limites.maxWidth - 16),
            child: DataTable(
              columnSpacing: 18,
              headingRowHeight: 40,
              dataRowMinHeight: 34,
              dataRowMaxHeight: 40,
              headingTextStyle: Theme.of(context).textTheme.labelMedium?.copyWith(fontWeight: FontWeight.bold),
              columns: [for (final c in columnas) DataColumn(label: Text(c), numeric: c != columnas.first)],
              rows: [for (final f in filas) DataRow(cells: [for (final v in f) DataCell(Text(v))])],
            ),
          ),
        ),
      );
}

String n(double? v, [int dec = 2]) => v == null ? '—' : v.toStringAsFixed(dec);

/// Muestra un mensaje breve.
void aviso(BuildContext context, String texto) =>
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(texto)));
