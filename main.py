"""Compilador completo: lexer -> sintáctico -> (adaptador) -> semántico -> intermedio -> MIPS."""
import sys, os
from lexer import Lexer
from sintactico import Parser
from adaptador import adaptar_ast
from semantico import AnalizadorSemantico, formatear_tabla
from intermedio import GeneradorIntermedio, formatear_codigo, formatear_cuadruplos
from mips import GeneradorMips

def main():
    args = sys.argv[1:]
    flags = {f for f in ('--tokens', '--ast', '--cuadruplos', '--asm') if f in args}
    args = [a for a in args if a not in flags]
    if len(args) != 1 or args[0].startswith('-'):
        print('Uso: python main.py archivo.txt [--tokens] [--ast] [--cuadruplos] [--asm]'); return 1
    ruta = args[0]
    try:
        with open(ruta, encoding='utf-8-sig') as archivo:
            codigo = archivo.read()
    except FileNotFoundError:
        print(f'[ERROR DE ARCHIVO] No se encontro el archivo: {ruta}')
        return 1
    except (OSError, UnicodeError, ValueError) as error:
        print(f'[ERROR DE ARCHIVO] No se pudo leer {ruta}: {error}')
        return 1

    try:
        return compilar(codigo, ruta, flags)
    except RecursionError:
        print('[ERROR DE COMPILACION] Estructura del programa demasiado profunda')
        return 1
    except (ValueError, OverflowError) as error:
        print(f'[ERROR DE COMPILACION] {error}')
        return 1


def compilar(codigo, ruta, flags):

    print('=== ANALISIS LEXICO ===')
    tokens, errs = Lexer(codigo).tokenize()
    if '--tokens' in flags:
        for t in tokens: print(t)
    for e in errs: print(e)
    print(f'Total de tokens: {len(tokens)} | errores léxicos: {len(errs)}')
    if errs: return 1

    print('\n=== ANALISIS SINTACTICO ===')
    ast, errs = Parser(tokens).parse()
    for e in errs: print(e)
    print(f'Errores sintácticos: {len(errs)}')
    if errs:
        if '--ast' in flags: print(ast.pretty())
        return 1

    if '--ast' in flags:
        print('=== AST SINTACTICO ===')
        print(ast.pretty())

    ast = adaptar_ast(ast)   # AST de la fase 2 -> contrato de semantico/intermedio/mips

    print('\n=== ANALISIS SEMANTICO ===')
    tabla, errs = AnalizadorSemantico().analizar(ast)
    for e in errs: print(f'[ERROR SEMANTICO] {e.mensaje} en [Linea {e.linea}, Col {e.columna}]')
    print(formatear_tabla(tabla))
    if '--ast' in flags:
        print('=== AST DECORADO ===')
        print(ast.mostrar_arbol())
    if errs: return 1

    gen = GeneradorIntermedio(); cuad = gen.generar(ast)
    print('\n=== CODIGO INTERMEDIO ===\n' + formatear_codigo(cuad))
    if '--cuadruplos' in flags: print(formatear_cuadruplos(cuad))
    asm = GeneradorMips(cuad, gen.tipos, gen.tipos_retorno).generar()
    salida = os.path.splitext(ruta)[0] + '.asm'
    try:
        with open(salida, 'w', encoding='utf-8') as archivo:
            archivo.write(asm)
    except (OSError, UnicodeError, ValueError) as error:
        print(f'[ERROR DE ARCHIVO] No se pudo escribir {salida}: {error}')
        return 1
    if '--asm' in flags: print(asm)
    print(f'Ensamblador generado: {salida}')
    return 0

if __name__ == '__main__':
    sys.exit(main())
