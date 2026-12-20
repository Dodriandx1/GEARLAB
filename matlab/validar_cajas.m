function resultados = validar_cajas(ruta_json, ruta_csv_python, ruta_salida, graficar)
%VALIDAR_CAJAS  Validación independiente (MATLAB / GNU Octave) del software.
%
%   Calcula de forma independiente, en MATLAB/Octave, los parámetros de
%   cada marcha de las tres cajas de cambios a partir del mismo archivo de
%   datos que usa la aplicación en Python, y los compara con los resultados
%   exportados por el software (archivo validacion_python.csv).
%
%   Uso:
%     validar_cajas                                   % usa ../datos/*.json
%     validar_cajas('cajas_usuario.json')
%     validar_cajas('cajas_usuario.json', 'validacion_python.csv')
%     validar_cajas(json, csv, 'validacion_matlab.csv', true)   % con gráficas
%
%   Desde la línea de comandos:
%     octave-cli --eval "validar_cajas('datos.json','validacion_python.csv','salida.csv')"
%     matlab -batch "validar_cajas('datos.json','validacion_python.csv','salida.csv')"
%
%   Ecuaciones (las mismas del informe):
%     i_k = prod(z_conducido ./ z_conductor)        relación de la marcha
%     i_t = i_k * i_d                               relación total
%     n_s = n_ref / i_k                             rpm eje de salida
%     r_d = f * (25.4*D + 2*B*H/100) / 2000         radio de rodadura [m]
%     v   = (2*pi*n_ref/60) * r_d / i_t * 3.6       velocidad [km/h]
%     T_r = T_m(n_ref) * i_t * eta_c * eta_d        torque en el eje motriz
%     phi = i_k / i_(k+1)                           escalonamiento
%     n_2 = n_cambio / phi                          rpm tras el cambio
%
%   Compatible con MATLAB R2016b o posterior y GNU Octave 7 o posterior.

    aqui = fileparts(mfilename('fullpath'));
    if nargin < 1 || isempty(ruta_json)
        ruta_json = fullfile(aqui, '..', 'datos', 'cajas_usuario.json');
        if ~exist(ruta_json, 'file')
            ruta_json = fullfile(aqui, '..', 'datos', 'cajas_predeterminadas.json');
        end
    end
    if nargin < 2, ruta_csv_python = ''; end
    if nargin < 3 || isempty(ruta_salida), ruta_salida = 'validacion_matlab.csv'; end
    if nargin < 4, graficar = false; end

    datos = jsondecode(fileread(ruta_json));
    cajas = como_lista(datos.cajas);

    python = struct('caja', {}, 'marcha', {}, 'valores', {});
    if ~isempty(ruta_csv_python) && exist(ruta_csv_python, 'file')
        python = leer_csv_python(ruta_csv_python);
    end

    fid = fopen(ruta_salida, 'w');
    fprintf(fid, 'caja;marcha;magnitud;matlab;python;error_pct;cumple\n');
    magnitudes = {'relacion', 'n_salida', 'velocidad', 'torque', 'v_max'};
    resultados = {};
    total = 0; fallas = 0; error_max = 0;

    fprintf('\n=== VALIDACIÓN INDEPENDIENTE EN MATLAB/OCTAVE ===\n');
    fprintf('Datos: %s\n', ruta_json);
    for j = 1:numel(cajas)
        c = cajas{j};
        r = calcular_caja(c);
        resultados{j} = r; %#ok<AGROW>
        fprintf('\nCaja %d: %s\n', j, c.nombre);
        fprintf('  i_d = %.4f   r_d = %.4f m   eta = %.4f   n_ref = %g rpm   T_m = %.2f N.m\n', ...
                r.i_d, r.radio, r.eta, r.n_ref, r.t_motor);
        fprintf('  %-6s %9s %9s %10s %10s %11s %10s %8s %9s\n', 'Marcha', 'i_k', 'i_t', ...
                'n_s[rpm]', 'v[km/h]', 'T_r[N.m]', 'vmax', 'phi', 'caida');
        for k = 1:numel(r.marchas)
            m = r.marchas(k);
            fprintf('  %-6s %9.4f %9.4f %10.1f %10.2f %11.1f %10.2f %8.3f %9.0f\n', m.nombre, ...
                    m.relacion, m.i_total, m.n_salida, m.velocidad, m.torque, m.v_max, m.phi, m.caida);
            fila_py = buscar(python, sprintf('Caja %d', j), m.nombre);
            for q = 1:numel(magnitudes)
                vm = m.(magnitudes{q});
                if isempty(fila_py)
                    fprintf(fid, 'Caja %d;%s;%s;%.6f;;;\n', j, m.nombre, magnitudes{q}, vm);
                else
                    vp = fila_py.valores(q);
                    e = abs(vm - vp) / abs(vm) * 100;
                    ok = e <= 1.0;
                    total = total + 1; fallas = fallas + ~ok; error_max = max(error_max, e);
                    fprintf(fid, 'Caja %d;%s;%s;%.6f;%.6f;%.6f;%d\n', j, m.nombre, magnitudes{q}, vm, vp, e, ok);
                end
            end
        end
    end
    fclose(fid);

    if total > 0
        fprintf('\nComparación con el software (Python): %d/%d valores cumplen error <= 1 %%', ...
                total - fallas, total);
        fprintf('  (error máximo %.6f %%)\n', error_max);
    else
        fprintf('\n(No se indicó el CSV del software: solo se muestran los cálculos de MATLAB/Octave.)\n');
    end
    fprintf('Resultados escritos en: %s\n', ruta_salida);

    if graficar
        graficar_resultados(resultados, cajas);
    end
end

% -------------------------------------------------------------------------
function r = calcular_caja(c)
    mot = c.motor;
    neu = c.neumatico;
    r.n_ref = mot.rpm_ref;
    r.n_max = mot.rpm_max;
    r.n_cambio = mot.rpm_cambio;
    r.i_d = relacion(c.diferencial);
    r.eta = c.eficiencia.caja * c.eficiencia.diferencial;
    if isfield(neu, 'radio_manual') && ~isempty(neu.radio_manual) && neu.radio_manual > 0
        r.radio = neu.radio_manual;
    else
        r.radio = neu.factor_rodadura * (25.4 * neu.rin + 2 * neu.ancho * neu.perfil / 100) / 2000;
    end
    usar_curva = ~isfield(mot, 'usar_curva') || mot.usar_curva;
    curva = [];
    if usar_curva && isfield(mot, 'curva_torque')
        curva = mot.curva_torque;
    end
    if size(curva, 1) >= 2
        curva = sortrows(curva, 1);
        n = min(max(r.n_ref, curva(1, 1)), curva(end, 1));
        r.t_motor = interp1(curva(:, 1), curva(:, 2), n, 'linear');
    else
        r.t_motor = mot.torque_max;
    end
    lista = como_lista(c.marchas);
    z = numel(lista);
    rel = zeros(1, z);
    for k = 1:z
        rel(k) = relacion(lista{k});
    end
    for k = 1:z
        m.nombre = lista{k}.nombre;
        m.relacion = rel(k);
        m.i_total = rel(k) * r.i_d;
        m.n_salida = r.n_ref / rel(k);
        m.velocidad = (2 * pi * r.n_ref / 60) * r.radio / m.i_total * 3.6;
        m.v_max = (2 * pi * r.n_max / 60) * r.radio / m.i_total * 3.6;
        m.torque = r.t_motor * m.i_total * r.eta;
        if k < z
            m.phi = rel(k) / rel(k + 1);
            m.caida = r.n_cambio - r.n_cambio / m.phi;
        else
            m.phi = NaN;
            m.caida = NaN;
        end
        r.marchas(k) = m;
    end
end

function i = relacion(g)
    % Relación a partir de los pares (conductor, conducido) o del valor dado.
    p = [];
    if isfield(g, 'pares'), p = g.pares; end
    if iscell(p), p = cell2mat(p(:)); end
    if isempty(p)
        i = g.relacion;
    else
        p = reshape(p, [], 2);
        i = prod(p(:, 2) ./ p(:, 1));
    end
end

function L = como_lista(x)
    % jsondecode devuelve arreglos de estructuras o celdas según el caso.
    if iscell(x)
        L = x(:)';
    else
        L = cell(1, numel(x));
        for k = 1:numel(x), L{k} = x(k); end
    end
end

function filas = leer_csv_python(ruta)
    filas = struct('caja', {}, 'marcha', {}, 'valores', {});
    fid = fopen(ruta, 'r');
    fgetl(fid);   % encabezado: caja;marcha;relacion;n_salida;velocidad;torque;v_max
    while true
        linea = fgetl(fid);
        if ~ischar(linea), break; end
        if isempty(strtrim(linea)), continue; end
        partes = strsplit(linea, ';');
        f.caja = strtrim(partes{1});
        f.marcha = strtrim(partes{2});
        f.valores = str2double(partes(3:7));
        filas(end + 1) = f; %#ok<AGROW>
    end
    fclose(fid);
end

function f = buscar(filas, caja, marcha)
    f = [];
    for k = 1:numel(filas)
        if strcmp(filas(k).caja, caja) && strcmp(filas(k).marcha, marcha)
            f = filas(k);
            return;
        end
    end
end

function graficar_resultados(resultados, cajas)
    colores = [0.145 0.490 0.878; 0.957 0.447 0.188; 0.000 0.722 0.580];
    figure('Name', 'Validación MATLAB/Octave');
    subplot(1, 2, 1); hold on;
    for j = 1:numel(resultados)
        bar_x = (1:numel(resultados{j}.marchas)) + (j - 2) * 0.25;
        bar(bar_x, [resultados{j}.marchas.relacion], 0.25, 'FaceColor', colores(j, :));
    end
    title('Relación de transmisión por marcha'); xlabel('Marcha'); ylabel('i [-]'); grid on;
    legend(arrayfun(@(k) sprintf('Caja %d', k), 1:numel(cajas), 'UniformOutput', false));
    subplot(1, 2, 2); hold on;
    for j = 1:numel(resultados)
        plot(1:numel(resultados{j}.marchas), [resultados{j}.marchas.v_max], '-o', ...
             'Color', colores(j, :), 'LineWidth', 2);
    end
    title('Velocidad máxima teórica por marcha'); xlabel('Marcha'); ylabel('v [km/h]'); grid on;
end
