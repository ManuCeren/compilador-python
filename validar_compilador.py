"""Regresion del compilador. Ejecutar desde la raiz con Python 3.8+."""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIV = '[ERROR DE EJECUCION] Division entre cero'
VALIDOS = {
    'caso_valido': '9', 'caso_promedio_rubrica': '9',
    'caso_presentacion': '33', 'caso_recursion': '1 1\n2 2\n3 6\n4 24\n5 120',
    'caso_recursion_a': '1\n2\n6\n24\n120',
    'caso_operadores': '1\n1\n0\n1\n0\n0\n1\n1\n0\n-1\n1\n5\n1\n-3',
    'caso_limites_enteros': '2147483647\n-2147483648\n1',
    'caso_plegado_constantes': '14\n17\n-3\n1\n1\n4\n1',
    'caso_mirilla': '7\n2.5', 'declaracion_multiple': '1\n2\n3',
    'precedencia': '', 'compatibilidad_ast': '', 'sintactico_valido': '', 'caso_valido_a': '',
    'caso_error_division': DIV, 'caso_error_division_a': DIV, 'caso_error_modulo': DIV,
    'caso_error_recursion': '[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas',
    'caso_error_return': "[ERROR DE EJECUCION] La funcion 'calcular' termino sin retornar un valor",
    'for_variantes': None,
}
INVALIDOS = {
    'caso_error': ('lexico', 3), 'caso_error_lexico': ('lexico', 1),
    'caso_error_sintactico': ('sintactico', 5), 'sintactico_error': ('sintactico', 2),
    'delimitadores_error': ('sintactico', 2), 'caso_error_semantico': ('semantico', 6),
    'caso_error_rango': ('semantico', 2), 'caso_error_tipos_operadores': ('semantico', 3),
    'caso_semantico_adicional': ('semantico', 6),
}
EXTRAS = {
    'extra_float_string': ('void main() { float a = 2.5; float b = a + 2; imprimir(b); imprimir(b > a); string s = "hola" + " mundo"; imprimir(s); imprimir(s == "hola mundo"); imprimir(s != "hola"); }', '4.5\n1\nhola mundo\n1\n1'),
    'extra_div_literal': ('void main() { imprimir(8 / 0); }', DIV),
    'extra_mod_literal': ('void main() { imprimir(8 % 0); }', DIV),
    'extra_efectos': ('int a = 2; int cambiar() { a = 5; return a; } void main() { imprimir(a + cambiar()); imprimir(a); }', '7\n5'),
}

def ejecutar(args):
    return subprocess.run(args, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30, env=dict(__import__('os').environ, PYTHONIOENCODING='utf-8'))

def exigir(condicion, mensaje):
    if not condicion:
        raise RuntimeError(mensaje)

def compilar(ruta):
    return ejecutar([sys.executable, str(ROOT / 'main.py'), str(ruta), '--ast', '--cuadruplos'])

def validar(ruta, esperado, invalido=None):
    p = compilar(ruta)
    asm = ruta.with_suffix('.asm')
    exigir('Traceback' not in p.stdout + p.stderr, p.stdout + p.stderr)
    if invalido:
        fase, cantidad = invalido
        marcas = {'lexico': 'errores léxicos: ', 'sintactico': 'Errores sintácticos: '}
        correcto = p.stdout.count('[ERROR SEMANTICO]') == cantidad if fase == 'semantico' else any(l.endswith(marcas[fase] + str(cantidad)) for l in p.stdout.splitlines())
        exigir(p.returncode == 1 and correcto and not asm.exists() and '=== CODIGO INTERMEDIO ===' not in p.stdout, p.stdout + p.stderr)
        return
    exigir(p.returncode == 0 and asm.exists() and '=== AST SINTACTICO ===' in p.stdout and '=== AST DECORADO ===' in p.stdout, p.stdout + p.stderr)
    if ruta.stem == 'precedencia':
        exigir('0: resultado = 14' in p.stdout and '1: halt' in p.stdout, 'Plegado no detectado')
    if ruta.stem == 'caso_mirilla':
        instrucciones = [l.strip() for l in asm.read_text(encoding='utf-8').splitlines() if l.strip() and not l.strip().startswith('#')]
        exigir('sw $t0, -8($fp)' in instrucciones and 'lw $t0, -8($fp)' not in instrucciones, 'Mirilla entera no detectada')
        exigir('s.d $f0, -48($fp)' in instrucciones and 'l.d $f0, -48($fp)' not in instrucciones, 'Mirilla decimal no detectada')
    if esperado is not None:
        m = ejecutar(['java', '-Djava.awt.headless=true', '-jar', str(ROOT / 'Mars4_5.jar'), 'nc', '1000000', str(asm)])
        exigir(m.returncode == 0 and m.stdout.strip() == esperado and not m.stderr.strip(), 'MARS: ' + m.stdout + m.stderr + '\nEsperado: ' + repr(esperado))

def main():
    fallos = 0
    total = 0
    with tempfile.TemporaryDirectory() as tmp:
        for nombre in list(VALIDOS) + list(INVALIDOS) + list(EXTRAS):
            total += 1
            ruta = Path(tmp) / (nombre + '.txt')
            try:
                if nombre in EXTRAS:
                    fuente, esperado = EXTRAS[nombre]
                    ruta.write_text(fuente, encoding='utf-8')
                else:
                    ruta.write_bytes((ROOT / 'tests' / ruta.name).read_bytes())
                    esperado = VALIDOS.get(nombre)
                validar(ruta, esperado, INVALIDOS.get(nombre))
                print('[OK]', nombre, '(solo compilacion)' if nombre == 'for_variantes' else '')
            except (OSError, RuntimeError, subprocess.TimeoutExpired) as e:
                fallos += 1
                print('[FALLO]', nombre, str(e))
    print(f'\nTotal: {total} | Correctos: {total-fallos} | Fallos: {fallos}')
    return int(fallos != 0)

if __name__ == '__main__':
    sys.exit(main())
