// Edición de una caja (dientes, relaciones, motor, neumático, eficiencias, fuentes) y su documentación.
import 'dart:io';

import 'package:file_picker/file_picker.dart';
import 'package:material_ui/material_ui.dart';
import 'package:share_plus/share_plus.dart';
import 'package:url_launcher/url_launcher.dart';

import '../datos/proyecto.dart';
import '../motor/hoja.dart';
import '../motor/modelo.dart';
import 'comun.dart';

/// «31:41 13:46» si hay dientes (conductor:conducido), o la relación («4.68»).
String textoRelacion(Map? g) {
  if (g == null || g.isEmpty) return '';
  final pares = (g['pares'] as List?) ?? const [];
  if (pares.isNotEmpty) return pares.map((p) => '${(p[0] as num).toInt()}:${(p[1] as num).toInt()}').join(' ');
  return _corto(((g['relacion'] ?? 1) as num).toDouble());
}

String _corto(double v) => v.toStringAsFixed(4).replaceFirst(RegExp(r'\.?0+$'), '');

/// Interpreta lo escrito para una marcha: pares de dientes o relación directa.
(List<List<int>>, double) leerRelacion(String texto, [String nombre = '']) {
  final quien = nombre.isEmpty ? '' : '$nombre: ';
  final fichas = texto.trim().split(RegExp(r'[\s;,·]+')).where((f) => f.isNotEmpty).toList();
  if (fichas.isEmpty) throw FormatException('${quien}escriba la relación o los dientes (p. ej. 31:41 13:46).');
  if (fichas.any((f) => f.contains(':'))) {
    final pares = <List<int>>[];
    for (final f in fichas) {
      final partes = f.split(':');
      final a = partes.length == 2 ? int.tryParse(partes[0]) : null, b = partes.length == 2 ? int.tryParse(partes[1]) : null;
      if (a == null || b == null || a <= 0 || b <= 0) {
        throw FormatException('$quien«$f» no es un par de dientes válido (use conductor:conducido).');
      }
      pares.add([a, b]);
    }
    return (pares, relacionDesdePares(pares));
  }
  if (fichas.length != 1) throw FormatException('${quien}escriba un solo número o pares de dientes con «:».');
  final rel = double.tryParse(fichas.first);
  if (rel == null || rel <= 0) throw FormatException('$quien«${fichas.first}» no es una relación válida.');
  return (<List<int>>[], rel);
}

/// «750:150 1250:210 …» (rpm:N·m) → lista de puntos; vacío = torque constante.
List<List<double>> leerCurva(String texto) {
  final out = <List<double>>[];
  for (final f in texto.trim().split(RegExp(r'[\s;]+')).where((f) => f.isNotEmpty)) {
    final partes = f.split(':');
    final a = partes.length == 2 ? double.tryParse(partes[0]) : null, b = partes.length == 2 ? double.tryParse(partes[1]) : null;
    if (a == null || b == null || a <= 0 || b <= 0) throw FormatException('Curva de torque: «$f» debe ser rpm:N·m.');
    out.add([a, b]);
  }
  if (out.length == 1) throw const FormatException('La curva de torque necesita al menos dos puntos (o ninguno).');
  return out;
}

class EditorCaja extends StatefulWidget {
  final Proyecto p;
  final int i;
  const EditorCaja(this.p, this.i, {super.key});
  @override
  State<EditorCaja> createState() => _EditorCajaState();
}

class _EditorCajaState extends State<EditorCaja> {
  late Caja c;
  final ctl = <String, TextEditingController>{};
  final marchas = <TextEditingController>[];
  String? error;
  List<String> avisos = [];

  TextEditingController _t(String clave, Object? valor) =>
      ctl[clave] = TextEditingController(text: valor == null ? '' : (valor is num ? _corto(valor.toDouble()) : '$valor'));

  @override
  void initState() {
    super.initState();
    c = widget.p.copiaDeCaja(widget.i);
    final v = (c['vehiculo'] as Map?) ?? {};
    final m = c['motor'] as Map, neu = c['neumatico'] as Map, ef = c['eficiencia'] as Map;
    _t('nombre', c['nombre']);
    for (final k in ['marca', 'modelo', 'anio', 'motor', 'codigo_transmision']) {
      _t('v_$k', v[k]);
    }
    _t('fuente', c['fuente']);
    _t('pagina', c['pagina']);
    _t('procedencia', c['procedencia']);
    _t('supuestos', ((c['supuestos'] as List?) ?? const []).join('\n'));
    for (final g in c['marchas'] as List) {
      marchas.add(TextEditingController(text: textoRelacion(g as Map)));
    }
    _t('reversa', textoRelacion(c['reversa'] as Map?));
    _t('intermedio', (c['reversa'] as Map?)?['intermedio']);
    _t('diferencial', textoRelacion(c['diferencial'] as Map));
    for (final k in ['rpm_min', 'rpm_max', 'rpm_ref', 'rpm_cambio', 'torque_max']) {
      _t(k, m[k]);
    }
    _t('curva', ((m['curva_torque'] as List?) ?? const []).map((pt) => '${_corto((pt[0] as num).toDouble())}:${_corto((pt[1] as num).toDouble())}').join(' '));
    _t('designacion', neu['designacion']);
    for (final k in ['ancho', 'perfil', 'rin']) {
      _t(k, neu[k]);
    }
    _t('factor_rodadura', neu['factor_rodadura'] ?? factorDinamico);
    _t('factor_estatico', neu['factor_estatico'] ?? factorEstatico);
    _t('radio_manual', neu['radio_manual'] ?? 0);
    _t('eta_caja', ef['caja']);
    _t('eta_dif', ef['diferencial']);
  }

  double _num(String clave, String nombre, {bool cero = false}) {
    final v = double.tryParse(ctl[clave]!.text.trim().replaceAll(',', '.'));
    if (v == null || v < 0 || (!cero && v == 0)) throw FormatException('$nombre: valor no válido.');
    return v;
  }

  /// Construye la caja con lo escrito; lanza FormatException con un mensaje claro.
  Caja _leer() {
    final n = widget.p.copiaDeCaja(widget.i);
    n['nombre'] = ctl['nombre']!.text.trim().isEmpty ? c['nombre'] : ctl['nombre']!.text.trim();
    n['vehiculo'] = {for (final k in ['marca', 'modelo', 'anio', 'motor', 'codigo_transmision']) k: ctl['v_$k']!.text.trim()};
    n['fuente'] = ctl['fuente']!.text.trim();
    n['pagina'] = ctl['pagina']!.text.trim();
    n['procedencia'] = ctl['procedencia']!.text.trim();
    n['supuestos'] = ctl['supuestos']!.text.split('\n').map((s) => s.trim()).where((s) => s.isNotEmpty).toList();
    n['datos_ejemplo'] = c['datos_ejemplo'] == true;
    var cambioDientes = marchas.length != (c['marchas'] as List).length;

    Map actualizar(Map? original, String texto, String nombre) {
      final (pares, rel) = leerRelacion(texto, nombre);
      final g = original == null ? <String, dynamic>{} : Map<String, dynamic>.from(original);
      final antes = [for (final p in (g['pares'] as List?) ?? const []) '${p[0]}:${p[1]}'].join(' ');
      if (antes != pares.map((p) => '${p[0]}:${p[1]}').join(' ')) {
        cambioDientes = true;
        g.remove('z');
      }
      g['pares'] = pares;
      g['relacion'] = double.parse(rel.toStringAsFixed(6));
      return g;
    }

    final originales = c['marchas'] as List;
    n['marchas'] = [
      for (var k = 0; k < marchas.length; k++)
        actualizar(k < originales.length ? originales[k] as Map : null, marchas[k].text, '${k + 1}.ª')..['nombre'] = '${k + 1}.ª'
    ];
    if (ctl['reversa']!.text.trim().isEmpty) {
      n['reversa'] = null;
    } else {
      final r = actualizar(c['reversa'] as Map?, ctl['reversa']!.text, 'Marcha atrás');
      final inter = int.tryParse(ctl['intermedio']!.text.trim());
      if (inter != null && inter > 0) {
        r['intermedio'] = inter;
      } else {
        r.remove('intermedio');
      }
      n['reversa'] = r;
    }
    n['diferencial'] = actualizar(c['diferencial'] as Map, ctl['diferencial']!.text, 'Diferencial');
    if (cambioDientes) {
      // Los pares escritos ya no corresponden a la tabla Z1…Zn de la hoja original.
      n.remove('dientes');
      for (final g in [...n['marchas'] as List, ?n['reversa']]) {
        (g as Map).remove('z');
      }
      (n['reversa'] as Map?)?.remove('z_intermedio');
    }
    final curva = leerCurva(ctl['curva']!.text);
    n['motor'] = {
      ...(c['motor'] as Map),
      'rpm_min': _num('rpm_min', 'Régimen mínimo'),
      'rpm_max': _num('rpm_max', 'Régimen máximo'),
      'rpm_ref': _num('rpm_ref', 'Régimen de referencia'),
      'rpm_cambio': _num('rpm_cambio', 'Régimen de cambio'),
      'torque_max': _num('torque_max', 'Torque máximo'),
      'curva_torque': curva,
      'curva_es_real': curva.isNotEmpty && (c['motor'] as Map)['curva_es_real'] == true,
    };
    n['neumatico'] = {
      ...(c['neumatico'] as Map),
      'designacion': ctl['designacion']!.text.trim(),
      'ancho': _num('ancho', 'Ancho'),
      'perfil': _num('perfil', 'Perfil'),
      'rin': _num('rin', 'Rin'),
      'factor_rodadura': _num('factor_rodadura', 'Factor R dinámico'),
      'factor_estatico': _num('factor_estatico', 'Factor R estático'),
      'radio_manual': _num('radio_manual', 'Radio manual', cero: true),
    };
    n['eficiencia'] = {'caja': _num('eta_caja', 'Eficiencia de la caja'), 'diferencial': _num('eta_dif', 'Eficiencia del grupo final')};
    return n;
  }

  Future<void> _guardar() async {
    try {
      final n = _leer();
      final (err, adv) = validarParametros(parametrosDesdeCaja(n));
      if (err.isNotEmpty) throw FormatException(err.first);
      await widget.p.reemplazarCaja(widget.i, n);
      if (!mounted) return;
      aviso(context, adv.isEmpty ? 'Datos guardados y recalculados.' : 'Guardado. ${adv.join(' ')}');
      Navigator.of(context).pop();
    } on FormatException catch (e) {
      setState(() => error = e.message);
    }
  }

  void _aplicarDesignacion() {
    try {
      final d = interpretarDesignacion(ctl['designacion']!.text);
      setState(() {
        ctl['ancho']!.text = _corto(d['ancho'] as double);
        if (d['perfil'] != null) ctl['perfil']!.text = _corto(d['perfil'] as double);
        ctl['rin']!.text = _corto(d['rin'] as double);
        error = d['tipo'] == 'sesgado' ? 'Neumático sesgado: ingrese el radio manual para usarlo en los cálculos.' : null;
      });
    } on FormatException catch (e) {
      setState(() => error = e.message);
    }
  }

  Widget _campo(String clave, String etiqueta, {bool numero = true, String? ayuda, int lineas = 1}) => Padding(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 5),
        child: TextField(
          controller: ctl[clave],
          maxLines: lineas,
          keyboardType: numero ? const TextInputType.numberWithOptions(decimal: true) : TextInputType.text,
          decoration: InputDecoration(labelText: etiqueta, helperText: ayuda, border: const OutlineInputBorder(), isDense: true),
        ),
      );

  Widget _fila(List<Widget> campos) => Row(crossAxisAlignment: CrossAxisAlignment.start, children: [for (final w in campos) Expanded(child: w)]);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text('Caja ${widget.i + 1}'), actions: [
        IconButton(
            tooltip: 'Restablecer los datos incluidos',
            icon: const Icon(Icons.restore),
            onPressed: () async {
              final ok = await showDialog<bool>(
                  context: context,
                  builder: (d) => AlertDialog(
                        title: const Text('Restablecer caja'),
                        content: const Text('Se perderán los cambios de esta caja y se recuperarán los datos originales.'),
                        actions: [
                          TextButton(onPressed: () => Navigator.pop(d, false), child: const Text('Cancelar')),
                          FilledButton(onPressed: () => Navigator.pop(d, true), child: const Text('Restablecer')),
                        ],
                      ));
              if (ok == true) {
                await widget.p.restablecerCaja(widget.i);
                if (context.mounted) Navigator.of(context).pop();
              }
            }),
      ]),
      floatingActionButton: FloatingActionButton.extended(onPressed: _guardar, icon: const Icon(Icons.check), label: const Text('Guardar y calcular')),
      body: ListView(padding: const EdgeInsets.only(bottom: 96), children: [
        if (error != null)
          Card(
            color: Theme.of(context).colorScheme.errorContainer,
            child: ListTile(leading: const Icon(Icons.error_outline), title: Text(error!)),
          ),
        const Encabezado('Identificación'),
        _campo('nombre', 'Nombre de la caja', numero: false),
        _fila([_campo('v_marca', 'Marca', numero: false), _campo('v_modelo', 'Modelo', numero: false)]),
        _fila([_campo('v_anio', 'Año', numero: false), _campo('v_motor', 'Motorización', numero: false)]),
        _campo('v_codigo_transmision', 'Código de transmisión', numero: false),
        SwitchListTile(
          title: const Text('Datos de ejemplo (no verificados)'),
          subtitle: const Text('Desactive solo cuando los datos provengan de una fuente técnica real verificada.'),
          value: c['datos_ejemplo'] == true,
          onChanged: (v) => setState(() => c['datos_ejemplo'] = v),
        ),
        const Encabezado('Relaciones de la caja'),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16),
          child: Text('Escriba los dientes conductor:conducido de cada par (p. ej. 31:41 13:46) o la relación del '
              'fabricante (p. ej. 1 para la directa).', style: Theme.of(context).textTheme.bodySmall),
        ),
        for (var k = 0; k < marchas.length; k++)
          Padding(
            padding: const EdgeInsets.fromLTRB(12, 6, 4, 0),
            child: Row(children: [
              SizedBox(width: 40, child: Text('${k + 1}.ª', style: const TextStyle(fontWeight: FontWeight.bold))),
              Expanded(
                child: TextField(
                  controller: marchas[k],
                  onChanged: (_) => setState(() {}),
                  decoration: InputDecoration(border: const OutlineInputBorder(), isDense: true, suffixText: _vistaPrevia(marchas[k].text)),
                ),
              ),
              IconButton(
                  tooltip: 'Quitar marcha',
                  icon: const Icon(Icons.remove_circle_outline),
                  onPressed: marchas.length <= 2 ? null : () => setState(() => marchas.removeAt(k))),
            ]),
          ),
        Align(
          alignment: Alignment.centerLeft,
          child: Padding(
            padding: const EdgeInsets.fromLTRB(12, 6, 12, 0),
            child: OutlinedButton.icon(
                onPressed: marchas.length >= 10 ? null : () => setState(() => marchas.add(TextEditingController(text: '1'))),
                icon: const Icon(Icons.add),
                label: const Text('Agregar marcha')),
          ),
        ),
        _fila([
          _campo('reversa', 'Marcha atrás (vacío = sin reversa)', numero: false),
          _campo('intermedio', 'Piñón loco [dientes]', ayuda: 'No altera la relación'),
        ]),
        _campo('diferencial', 'Diferencial (Zp:Zc o relación)', numero: false),
        const Encabezado('Motor'),
        _fila([_campo('rpm_min', 'rpm mínimas'), _campo('rpm_max', 'rpm máximas')]),
        _fila([_campo('rpm_ref', 'rpm de referencia'), _campo('rpm_cambio', 'rpm de cambio')]),
        _campo('torque_max', 'Torque máximo [N·m]'),
        _campo('curva', 'Curva de torque rpm:N·m (vacío = torque constante)', numero: false,
            ayuda: 'Ejemplo: 1000:180 2000:240 3000:250 4000:220', lineas: 2),
        const Encabezado('Neumático'),
        Row(children: [
          Expanded(child: _campo('designacion', 'Designación (p. ej. 195/70 R14 86 H)', numero: false)),
          Padding(padding: const EdgeInsets.only(right: 12), child: FilledButton.tonal(onPressed: _aplicarDesignacion, child: const Text('Aplicar'))),
        ]),
        _fila([_campo('ancho', 'Ancho [mm]'), _campo('perfil', 'Perfil [%]'), _campo('rin', 'Rin [pulg]')]),
        _fila([_campo('factor_rodadura', 'Factor R dinámico'), _campo('factor_estatico', 'Factor R estático')]),
        _campo('radio_manual', 'Radio manual [m] (0 = calcular)'),
        const Encabezado('Eficiencia mecánica'),
        _fila([_campo('eta_caja', 'Caja η_c'), _campo('eta_dif', 'Grupo final η_d')]),
        const Encabezado('Fuente y supuestos'),
        _campo('fuente', 'Fuente documental', numero: false, lineas: 2),
        _campo('pagina', 'Página de referencia', numero: false),
        _campo('procedencia', 'Procedencia', numero: false, lineas: 2),
        _campo('supuestos', 'Supuestos (uno por línea)', numero: false, lineas: 5),
      ]),
    );
  }

  String _vistaPrevia(String texto) {
    try {
      return 'i = ${leerRelacion(texto).$2.toStringAsFixed(4)}';
    } on FormatException {
      return 'revisar';
    }
  }
}

class DocumentacionCaja extends StatelessWidget {
  final Proyecto p;
  final int i;
  const DocumentacionCaja(this.p, this.i, {super.key});

  @override
  Widget build(BuildContext context) => ListenableBuilder(
        listenable: p,
        builder: (context, _) {
          final c = p.cajas[i];
          final v = (c['vehiculo'] as Map?) ?? const {};
          final adjuntos = (c['adjuntos'] as List?) ?? const [];
          String val(Object? x) => x == null || '$x'.isEmpty ? '—' : '$x';
          return Scaffold(
            appBar: AppBar(title: Text('Fuentes · Caja ${i + 1}')),
            body: ListView(padding: const EdgeInsets.only(bottom: 24), children: [
              Padding(padding: const EdgeInsets.fromLTRB(16, 12, 16, 0), child: EstadoDatos(c)),
              const Encabezado('Vehículo'),
              for (final (et, k) in [('Marca', 'marca'), ('Modelo', 'modelo'), ('Año', 'anio'), ('Motorización', 'motor'), ('Código de transmisión', 'codigo_transmision')])
                ListTile(dense: true, title: Text(et), trailing: Text(val(v[k]))),
              const Encabezado('Fuente documental'),
              ListTile(title: const Text('Fuente'), subtitle: Text(val(c['fuente']))),
              ListTile(title: const Text('Página de referencia'), subtitle: Text(val(c['pagina']))),
              ListTile(title: const Text('Procedencia'), subtitle: Text(val(c['procedencia']))),
              const Encabezado('Supuestos utilizados'),
              for (final s in (c['supuestos'] as List?) ?? const [])
                ListTile(dense: true, leading: const Icon(Icons.info_outline, size: 18), title: Text('$s')),
              Encabezado('Documentos técnicos adjuntos',
                  accion: FilledButton.tonalIcon(
                      icon: const Icon(Icons.attach_file, size: 18),
                      label: const Text('Adjuntar'),
                      onPressed: () async {
                        final r = await FilePicker.pickFiles();
                        if (r.isEmpty || r.first.path == null) return;
                        final f = r.first;
                        await p.adjuntar(i, f.path!, f.name);
                        if (context.mounted) aviso(context, '«${f.name}» asociado a la caja ${i + 1}.');
                      })),
              if (adjuntos.isEmpty)
                const ListTile(dense: true, title: Text('Sin documentos. Adjunte el manual o la ficha técnica original.')),
              for (final a in adjuntos)
                ListTile(
                  leading: const Icon(Icons.insert_drive_file_outlined),
                  title: Text(a['nombre'] as String),
                  subtitle: Text('Adjuntado el ${a['fecha']}'),
                  onTap: () => SharePlus.instance.share(ShareParams(files: [XFile(a['ruta'] as String)])),
                  trailing: IconButton(
                      tooltip: 'Quitar',
                      icon: const Icon(Icons.delete_outline),
                      onPressed: () => p.quitarAdjunto(i, a as Map)),
                ),
              const Encabezado('Buscar información técnica'),
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 16),
                child: Text('Abre en el navegador una búsqueda de manuales de taller y fichas técnicas del vehículo '
                    '(requiere conexión). Los datos encontrados deben verificarse antes de cargarlos.',
                    style: Theme.of(context).textTheme.bodySmall),
              ),
              Padding(
                padding: const EdgeInsets.all(12),
                child: FilledButton.icon(
                  icon: const Icon(Icons.travel_explore),
                  label: const Text('Buscar manuales técnicos'),
                  onPressed: () async {
                    final marca = '${v['marca'] ?? ''}'.replaceAll(RegExp(r'[()]'), '').trim();
                    final modelo = '${v['modelo'] ?? ''}'.replaceAll(RegExp(r'[()]'), '').trim();
                    if (marca.isEmpty || marca == 'marca' || modelo.isEmpty || modelo == 'modelo') {
                      aviso(context, 'Indique la marca y el modelo del vehículo en «Editar datos».');
                      return;
                    }
                    final anio = '${v['anio'] ?? ''}'.replaceAll(RegExp(r'[^0-9]'), '');
                    // Misma consulta que la versión de escritorio.
                    final consulta = '"$marca" "$modelo" $anio workshop service manual transmission gear ratios final drive';
                    await launchUrl(Uri.https('www.google.com', '/search', {'q': consulta}), mode: LaunchMode.externalApplication);
                  },
                ),
              ),
            ]),
          );
        },
      );
}

/// Exporta un archivo de texto y abre el diálogo de compartir del sistema.
Future<void> compartirArchivo(String nombre, String contenido, String asunto) async {
  final dir = await Directory.systemTemp.createTemp('gearlab');
  final f = File('${dir.path}/$nombre');
  await f.writeAsString(contenido);
  await SharePlus.instance.share(ShareParams(files: [XFile(f.path)], subject: asunto));
}
