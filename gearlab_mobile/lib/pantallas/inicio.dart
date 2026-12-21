// Pantalla de inicio: identidad del proyecto y panel de las tres cajas.
import 'package:material_ui/material_ui.dart';

import '../datos/proyecto.dart';
import '../motor/modelo.dart';
import 'caja.dart';
import 'comun.dart';

class Inicio extends StatelessWidget {
  final Proyecto p;
  final void Function(int) alAbrir;
  const Inicio(this.p, {super.key, required this.alAbrir});

  @override
  Widget build(BuildContext context) {
    final pr = p.contenido['proyecto'] as Map;
    final texto = Theme.of(context).textTheme;
    final ancho = MediaQuery.sizeOf(context).width;
    final columnas = ancho >= 1100 ? 3 : (ancho >= 700 ? 2 : 1);
    final tarjetas = [for (var i = 0; i < 3; i++) _TarjetaCaja(p, i, alAbrir)];
    return ListView(padding: const EdgeInsets.only(bottom: 24), children: [
      Container(
        decoration: const BoxDecoration(
            gradient: LinearGradient(colors: [Color(0xFF10243B), Color(0xFF1D3A5C)], begin: Alignment.topLeft, end: Alignment.bottomRight)),
        padding: const EdgeInsets.fromLTRB(20, 20, 20, 22),
        child: Row(children: [
          ClipRRect(borderRadius: BorderRadius.circular(14), child: Image.asset('assets/icono.png', width: 64, height: 64)),
          const SizedBox(width: 16),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(pr['titulo'] as String? ?? 'GEARLAB',
                  style: texto.titleMedium?.copyWith(color: Colors.white, fontWeight: FontWeight.bold)),
              const SizedBox(height: 4),
              Text('${(pr['autores'] as List).join(', ')}\n${pr['institucion']} · ${pr['curso']}\nDocente: ${pr['docente']}',
                  style: texto.bodySmall?.copyWith(color: const Color(0xFFA9BFD8))),
            ]),
          ),
        ]),
      ),
      const Encabezado('Las tres cajas de cambios'),
      if (columnas == 1)
        ...tarjetas
      else
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 6),
          child: Wrap(children: [for (final t in tarjetas) SizedBox(width: (ancho - (ancho >= 720 ? 100 : 12)) / columnas, child: t)]),
        ),
    ]);
  }
}

class _TarjetaCaja extends StatelessWidget {
  final Proyecto p;
  final int i;
  final void Function(int) alAbrir;
  const _TarjetaCaja(this.p, this.i, this.alAbrir);

  @override
  Widget build(BuildContext context) {
    final c = p.cajas[i];
    final esquema = Theme.of(context).colorScheme;
    final v = (c['vehiculo'] as Map?) ?? const {};
    final vehiculo = [v['marca'], v['modelo'], v['anio'], v['motor']].where((x) => x != null && '$x'.isNotEmpty).join(' · ');
    Resultados? r;
    String? error;
    try {
      r = calcular(parametrosDesdeCaja(c));
    } catch (e) {
      error = '$e';
    }
    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: () {
          p.seleccionar(i);
          alAbrir(i);
        },
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              CircleAvatar(
                  backgroundColor: esquema.primaryContainer,
                  child: Text('${i + 1}', style: TextStyle(color: esquema.onPrimaryContainer, fontWeight: FontWeight.bold))),
              const SizedBox(width: 12),
              Expanded(child: Text(c['nombre'] as String, style: Theme.of(context).textTheme.titleSmall)),
            ]),
            const SizedBox(height: 8),
            EstadoDatos(c),
            if (vehiculo.isNotEmpty) Padding(padding: const EdgeInsets.only(top: 6), child: Text(vehiculo)),
            const SizedBox(height: 10),
            if (r != null)
              Row(children: [
                Cifra(r.marchas.first.iTotal.toStringAsFixed(2), 'i total 1.ª'),
                Cifra('${r.marchas.last.vMax.toStringAsFixed(0)} km/h', 'v máx'),
                Cifra(r.abertura.toStringAsFixed(2), 'Abertura'),
                Cifra('${r.marchas.length}', 'Marchas'),
              ])
            else
              Text(error ?? '', style: TextStyle(color: esquema.error)),
            const SizedBox(height: 6),
            Wrap(spacing: 8, children: [
              FilledButton.tonalIcon(
                  icon: const Icon(Icons.edit, size: 18),
                  label: const Text('Editar datos'),
                  onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => EditorCaja(p, i)))),
              OutlinedButton.icon(
                  icon: const Icon(Icons.description_outlined, size: 18),
                  label: const Text('Fuentes y documentos'),
                  onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => DocumentacionCaja(p, i)))),
            ]),
          ]),
        ),
      ),
    );
  }
}
