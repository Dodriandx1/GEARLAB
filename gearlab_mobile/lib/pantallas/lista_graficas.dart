// Gráficas 1–7 de la caja seleccionada.
import 'package:material_ui/material_ui.dart';

import '../datos/proyecto.dart';
import '../motor/modelo.dart';
import 'graficas.dart';

class ListaGraficas extends StatelessWidget {
  final Proyecto p;
  const ListaGraficas(this.p, {super.key});

  @override
  Widget build(BuildContext context) {
    final r = calcular(parametrosDesdeCaja(p.caja));
    final horizontal = MediaQuery.orientationOf(context) == Orientation.landscape;
    return ListView.separated(
      padding: const EdgeInsets.symmetric(vertical: 8),
      itemCount: titulosGraficas.length,
      separatorBuilder: (_, _) => const SizedBox(height: 8),
      itemBuilder: (_, k) => Card(
        clipBehavior: Clip.antiAlias,
        child: VistaGrafica(graficaCaja(k, r), alto: horizontal ? 260 : 300),
      ),
    );
  }
}
