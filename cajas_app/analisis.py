"""Análisis comparativo automático de las tres cajas (respuestas con valores numéricos)."""
from __future__ import annotations

import copy

from .modelo import calcular


def _nombre(j, r):
    return f"Caja {j + 1} ({r.p.nombre})"


def _sensibilidad(res, campo, factor):
    """Recalcula con un parámetro multiplicado por ``factor``."""
    p = copy.copy(res.p)
    setattr(p, campo, getattr(p, campo) * factor)
    return calcular(p)


def generar_informe(lista, condiciones: str) -> str:
    L = []
    w = L.append
    w(f"ANÁLISIS COMPARATIVO — {condiciones}")
    w("=" * 78)
    p0 = lista[0].p
    w(f"Condiciones de la caja 1: n = {p0.rpm_min:.0f}–{p0.rpm_max:.0f} rpm, n_ref = {p0.rpm_ref:.0f} rpm, "
      f"i_d = {p0.i_dif:.3f}, r_d = {p0.radio:.3f} m, η = {p0.eta_total:.3f}")
    w("")
    w(f"{'Caja':<8}{'z':>3}{'i_1':>8}{'i_z':>8}{'Abert.':>8}{'φ med':>8}{'Δn med':>9}"
      f"{'T_r 1.ª':>10}{'v máx':>9}")
    w(f"{'':<8}{'':>3}{'':>8}{'':>8}{'':>8}{'':>8}{'[rpm]':>9}{'[N·m]':>10}{'[km/h]':>9}")
    for j, r in enumerate(lista):
        w(f"Caja {j + 1:<3}{len(r.marchas):>3}{r.marchas[0].i_caja:>8.3f}{r.marchas[-1].i_caja:>8.3f}"
          f"{r.abertura:>8.2f}{r.escalonamiento_medio:>8.3f}{r.caida_media:>9.0f}"
          f"{r.marchas[0].t_rueda_real:>10.0f}{r.marchas[-1].v_max:>9.1f}")
    w("")

    def mejor(f, maximo=True):
        orden = sorted(range(len(lista)), key=lambda j: f(lista[j]), reverse=maximo)
        return orden[0], orden

    # 1
    j, _ = mejor(lambda r: r.marchas[0].t_rueda_real)
    r = lista[j]
    w("1) ¿Mayor multiplicación del torque en primera marcha?")
    w(f"   {_nombre(j, r)}: i_1·i_d = {r.marchas[0].i_total:.2f}, T_rueda = {r.marchas[0].t_rueda_real:.0f} N·m "
      f"a {r.p.rpm_ref:.0f} rpm (con pérdidas).")
    for k, o in enumerate(lista):
        if k != j:
            w(f"   Caja {k + 1}: i_total 1.ª = {o.marchas[0].i_total:.2f}, T_rueda = {o.marchas[0].t_rueda_real:.0f} N·m.")
    # 2
    j, _ = mejor(lambda r: r.marchas[-1].v_max)
    r = lista[j]
    w("2) ¿Mayor velocidad teórica al mismo régimen?")
    w(f"   {_nombre(j, r)}: última marcha i = {r.marchas[-1].i_caja:.3f} → v = {r.marchas[-1].v_max:.1f} km/h "
      f"a {r.p.rpm_max:.0f} rpm.")
    # 3
    j, _ = mejor(lambda r: r.caida_media, maximo=False)
    r = lista[j]
    w("3) ¿Menor caída de revoluciones en los cambios?")
    w(f"   {_nombre(j, r)}: caída media {r.caida_media:.0f} rpm (cambio a {r.p.rpm_cambio:.0f} rpm).")
    for k, o in enumerate(lista):
        caidas = ", ".join(f"{m.caida_rpm:.0f}" for m in o.marchas if m.caida_rpm is not None)
        w(f"   Caja {k + 1}: caídas por cambio [rpm] = {caidas}")
    # 4
    w("4) Diferencias en el escalonamiento:")
    for k, o in enumerate(lista):
        phis = [m.escalonamiento for m in o.marchas if m.escalonamiento]
        tipo = "progresivo (φ decrece hacia marchas altas)" if all(a >= b - 1e-3 for a, b in zip(phis, phis[1:])) \
            else "no estrictamente progresivo"
        w(f"   Caja {k + 1}: φ = {', '.join(f'{x:.3f}' for x in phis)}; φ medio geométrico = "
          f"{o.escalonamiento_medio:.3f}; abertura i_1/i_z = {o.abertura:.2f}; {tipo}.")
    w("   Un φ menor implica marchas más cercanas (menor caída de rpm); una abertura mayor cubre")
    w("   un rango más amplio de velocidades y pendientes.")
    # 5
    jc, _ = mejor(lambda r: r.marchas[0].i_total)
    jl, _ = mejor(lambda r: r.marchas[-1].i_total, maximo=False)
    w("5) Relaciones más cortas / más largas:")
    w(f"   Más cortas (mayor i_total en 1.ª): Caja {jc + 1} (i_total = {lista[jc].marchas[0].i_total:.2f}).")
    w(f"   Más largas (menor i_total en la última): Caja {jl + 1} (i_total = {lista[jl].marchas[-1].i_total:.2f}).")
    # 6
    jcarga, _ = mejor(lambda r: r.marchas[0].i_total * r.abertura)
    w("6) Más adecuada para transporte de carga:")
    w(f"   Caja {jcarga + 1}: mayor torque disponible en arranque y mayor abertura "
      f"({lista[jcarga].abertura:.2f}), lo que permite arrancar con carga y en pendiente.")
    # 7
    jcar, _ = mejor(lambda r: r.marchas[-1].v_max / max(r.caida_media, 1))
    w("7) Más adecuada para desplazamiento en carretera:")
    w(f"   Caja {jcar + 1}: última marcha larga (v máx {lista[jcar].marchas[-1].v_max:.1f} km/h) y "
      f"caída media de {lista[jcar].caida_media:.0f} rpm → menor régimen de crucero y menor consumo.")
    # 8
    r = lista[0]
    r2 = _sensibilidad(r, "i_dif", 1.10)
    w("8) Influencia de la relación del diferencial (ejemplo caja 1, i_d +10 %):")
    w(f"   i_d {r.p.i_dif:.3f} → {r2.p.i_dif:.3f}: T_rueda 1.ª {r.marchas[0].t_rueda_real:.0f} → "
      f"{r2.marchas[0].t_rueda_real:.0f} N·m (+10 %); v máx {r.marchas[-1].v_max:.1f} → "
      f"{r2.marchas[-1].v_max:.1f} km/h ({(r2.marchas[-1].v_max / r.marchas[-1].v_max - 1) * 100:.1f} %).")
    w("   El torque en rueda es proporcional a i_d y la velocidad inversamente proporcional.")
    # 9
    r3 = _sensibilidad(r, "radio", 1.05)
    w("9) Influencia del diámetro del neumático (ejemplo caja 1, radio +5 %):")
    w(f"   r_d {r.p.radio:.3f} → {r3.p.radio:.3f} m: v máx {r.marchas[-1].v_max:.1f} → "
      f"{r3.marchas[-1].v_max:.1f} km/h (+5 %); fuerza de tracción en 1.ª {r.marchas[0].fuerza_real:.0f} → "
      f"{r3.marchas[0].fuerza_real:.0f} N ({(r3.marchas[0].fuerza_real / r.marchas[0].fuerza_real - 1) * 100:.1f} %).")
    w("   El torque en el eje no cambia, pero la fuerza de tracción F = T/r disminuye y el velocímetro")
    w("   y el escalonamiento en km/h se desplazan proporcionalmente al radio.")
    # 10
    w("10) Limitaciones del modelo:")
    for t in ("Modelo cuasi-estático: no considera inercias de masas rotativas ni tiempos de cambio.",
              "No incluye resistencias al avance (aerodinámica, rodadura, pendiente): la velocidad",
              "    máxima es cinemática (a rpm máx.), no la velocidad real alcanzable.",
              "Eficiencia constante: en la realidad depende de la carga, la marcha, la temperatura y el aceite.",
              "Radio de rodadura constante: varía con la presión, la carga, la velocidad y el desgaste.",
              "No considera patinamiento del embrague ni deslizamiento del neumático.",
              "Curva de torque a plena carga (o constante si no hay datos reales)."):
        w(f"   • {t}" if not t.startswith("    ") else f"     {t.strip()}")
    return "\n".join(L)
