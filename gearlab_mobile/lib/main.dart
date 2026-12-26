import 'package:material_ui/material_ui.dart';

import 'datos/proyecto.dart';
import 'pantallas/comparar.dart';
import 'pantallas/exportar.dart';
import 'pantallas/hoja.dart';
import 'pantallas/inicio.dart';
import 'pantallas/lista_graficas.dart';
import 'pantallas/resultados.dart';

const azulGearlab = Color(0xFF10243B);
const turquesaGearlab = Color(0xFF0F9D8A);

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final proyecto = Proyecto();
  await proyecto.cargar(carpeta: await Proyecto.carpetaApp());
  runApp(GearlabApp(proyecto));
}

ThemeData temaGearlab(Brightness brillo) {
  final esquema = ColorScheme.fromSeed(
      seedColor: azulGearlab, secondary: turquesaGearlab, brightness: brillo, dynamicSchemeVariant: DynamicSchemeVariant.tonalSpot);
  return ThemeData(
    colorScheme: esquema,
    useMaterial3: true,
    // Etiquetas más pequeñas para que «Resultados» quepa en una línea en teléfonos de 320 dp.
    navigationBarTheme: const NavigationBarThemeData(labelTextStyle: WidgetStatePropertyAll(TextStyle(fontSize: 11))),
    cardTheme: const CardThemeData(margin: EdgeInsets.symmetric(horizontal: 12, vertical: 6)),
    appBarTheme: AppBarTheme(
        backgroundColor: brillo == Brightness.light ? azulGearlab : esquema.surfaceContainer,
        foregroundColor: Colors.white),
  );
}

class GearlabApp extends StatelessWidget {
  final Proyecto proyecto;
  const GearlabApp(this.proyecto, {super.key});

  @override
  Widget build(BuildContext context) => ListenableBuilder(
        listenable: proyecto,
        builder: (context, _) => MaterialApp(
          title: 'GEARLAB',
          debugShowCheckedModeBanner: false,
          theme: temaGearlab(Brightness.light),
          darkTheme: temaGearlab(Brightness.dark),
          themeMode: switch (proyecto.tema) { 'claro' => ThemeMode.light, 'oscuro' => ThemeMode.dark, _ => ThemeMode.system },
          home: Principal(proyecto),
        ),
      );
}

class Principal extends StatefulWidget {
  final Proyecto proyecto;
  const Principal(this.proyecto, {super.key});
  @override
  State<Principal> createState() => _PrincipalState();
}

class _PrincipalState extends State<Principal> {
  int pagina = 0;

  static const destinos = [
    (Icons.dashboard_outlined, Icons.dashboard, 'Inicio'),
    (Icons.table_chart_outlined, Icons.table_chart, 'Resultados'),
    (Icons.show_chart_outlined, Icons.show_chart, 'Gráficas'),
    (Icons.compare_arrows_outlined, Icons.compare_arrows, 'Comparar'),
    (Icons.grid_on_outlined, Icons.grid_on, 'Hoja'),
  ];

  @override
  Widget build(BuildContext context) {
    final p = widget.proyecto;
    final ancho = MediaQuery.sizeOf(context).width >= 720;
    final cuerpo = switch (pagina) {
      0 => Inicio(p, alAbrir: (i) => setState(() => pagina = 1)),
      1 => PantallaResultados(p),
      2 => ListaGraficas(p),
      3 => PantallaComparar(p),
      _ => PantallaHoja(p),
    };
    final porCaja = pagina == 1 || pagina == 2 || pagina == 4;
    return Scaffold(
      appBar: AppBar(
        title: const Text('GEARLAB', style: TextStyle(fontWeight: FontWeight.w800, letterSpacing: 1.5)),
        bottom: porCaja
            ? PreferredSize(
                preferredSize: const Size.fromHeight(52),
                child: Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: SegmentedButton<int>(
                    style: SegmentedButton.styleFrom(
                        backgroundColor: Colors.white12, foregroundColor: Colors.white, selectedBackgroundColor: turquesaGearlab,
                        selectedForegroundColor: Colors.white),
                    segments: [for (var i = 0; i < 3; i++) ButtonSegment(value: i, label: Text('Caja ${i + 1}'))],
                    selected: {p.seleccionada},
                    onSelectionChanged: (s) => p.seleccionar(s.first),
                  ),
                ))
            : null,
        actions: [MenuProyecto(p)],
      ),
      body: SafeArea(
        child: ancho
            ? Row(children: [
                NavigationRail(
                  selectedIndex: pagina,
                  onDestinationSelected: (i) => setState(() => pagina = i),
                  labelType: NavigationRailLabelType.all,
                  destinations: [
                    for (final (i, s, t) in destinos) NavigationRailDestination(icon: Icon(i), selectedIcon: Icon(s), label: Text(t))
                  ],
                ),
                const VerticalDivider(width: 1),
                Expanded(child: cuerpo),
              ])
            : cuerpo,
      ),
      bottomNavigationBar: ancho
          ? null
          : NavigationBar(
              selectedIndex: pagina,
              onDestinationSelected: (i) => setState(() => pagina = i),
              destinations: [for (final (i, s, t) in destinos) NavigationDestination(icon: Icon(i), selectedIcon: Icon(s), label: t)],
            ),
    );
  }
}
