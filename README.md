# Proyecto Final de Compiladores

Compilador para un lenguaje tipo C, escrito en Python puro (sin PLY, ANTLR, Flex ni otras librerías de análisis). Recibe un archivo fuente, realiza los análisis léxico, sintáctico y semántico, genera código intermedio y produce ensamblador MIPS32 para ejecutarlo en MARS 4.5.

## Integrantes

- Manuel de Jesus Ceren Alvarez — CA22I04002
- Fernando Josue Gonzalez Cuadra — GC22I04002
- Ronal Eduardo Cortez Mendez - CM18I04002

## Manual de usuario

### Requisitos

- Python 3.8 o superior, según el requisito académico; no requiere paquetes externos.
- Java 8 o superior y `Mars4_5.jar`.
- Entorno verificado localmente: Python 3.13.3, Java 21.0.4 y MARS 4.5.

Desde la carpeta raíz, comprobar `python --version` y `java -version`.

### Compilar un programa

```bash
python main.py tests/caso_valido.txt
```

Ejecuta todas las fases y, si no hay errores, genera `tests/caso_valido.asm` junto al fuente. El compilador devuelve 0 si tiene éxito y 1 ante los errores controlados. El código intermedio y la tabla de símbolos se imprimen por defecto. Las opciones pueden combinarse:

| Opción | Qué imprime además |
|---|---|
| `--tokens` | Lista de tokens (Fase 1) |
| `--ast` | AST sintáctico original y AST decorado con tipos si se alcanza la fase semántica; AST parcial si falla el parser |
| `--cuadruplos` | Tabla de cuádruplos (Fase 4A) |
| `--asm` | Ensamblador generado (Fase 4B) |

```bash
python main.py tests/caso_valido.txt --tokens --ast --cuadruplos --asm
```

### Ejecutar en MARS

```bash
java -jar Mars4_5.jar nc tests/caso_valido.asm
```

`nc` suprime el aviso de copyright de MARS. La salida esperada es `9`. La compilación no inicia MARS automáticamente.

Desde la interfaz gráfica: ejecutar `java -jar Mars4_5.jar`, abrir el `.asm` mediante *File > Open*, ensamblar con F3 y ejecutar con F5. La salida aparece en *Run I/O*.

### Manejo de errores del compilador

`main.py` valida los argumentos, controla errores de lectura y escritura, codificación, valores inválidos, desbordamientos de conversión y profundidad excesiva de estructuras Python. Por ejemplo:

```text
[ERROR DE ARCHIVO] No se encontro el archivo: tests/archivo_inexistente.txt
```

Los errores previstos se informan sin Traceback. Un fallo de compilación no genera un nuevo ensamblador; puede permanecer un `.asm` de una compilación anterior, por lo que debe comprobarse el éxito antes de ejecutarlo. No se ocultan indiscriminadamente los errores internos inesperados.

## Estructura

```text
main.py          Punto de entrada y control de errores
lexer.py         Fase 1: analizador léxico
sintactico.py    Fase 2: parser descendente recursivo y AST
adaptador.py     Puente entre ASTNode y NodoAST
semantico.py     Fase 3: tabla de símbolos, ámbitos y tipos
intermedio.py    Fase 4A: código de tres direcciones y cuádruplos
mips.py          Fase 4B: generación de MIPS32
GRAMATICA.md     Gramática EBNF y contrato del AST
Mars4_5.jar      Simulador MIPS
 tests/
   caso_valido.txt                 Promedio de tres notas
   caso_valido.asm                 Ensamblador generado
   caso_recursion.txt              Factorial recursivo dentro de un for
   caso_error_division.txt         División entre cero
   caso_presentacion.txt           Programa de éxito para la defensa
   caso_error_lexico.txt           Error léxico
   caso_error_sintactico.txt       Errores sintácticos múltiples
   caso_error_semantico.txt        Seis verificaciones semánticas
   caso_error_recursion.txt        Recursión sin caso base
   caso_error_return.txt           Función sin retorno en una ruta
   caso_operadores.txt             Módulo y negación lógica
   caso_error_modulo.txt           Módulo entre cero
   caso_error_tipos_operadores.txt Tipos incompatibles
   caso_error_rango.txt            Enteros fuera de rango
   caso_limites_enteros.txt        Límites válidos de MIPS32
   for_variantes.txt               Variantes sintácticas del for
```

Se incluyen otros archivos de regresión. La salida completa `tests/caso_valido_salida.txt` y la carpeta `tests/capturas/` se incluyen como evidencias de entrega. Para guardar la salida en PowerShell:

```powershell
python main.py tests/caso_valido.txt --cuadruplos | Set-Content -Encoding utf8 tests/caso_valido_salida.txt
```

## Resumen de las fases

```text
Fuente → lexer → tokens → sintactico → AST → adaptador
       → semantico → AST decorado + tabla de símbolos
       → intermedio → cuádruplos → mips → archivo.asm → MARS
```

| Fase | Entrada | Salida | Errores que detecta |
|---|---|---|---|
| 1. Léxico | Texto | Tokens | Caracteres inválidos, cadenas y comentarios sin cerrar |
| 2. Sintáctico | Tokens | AST | Tokens faltantes o inesperados |
| 3. Semántico | AST adaptado | AST tipado y tabla | Declaraciones, tipos, operadores, argumentos, retorno y rango de literales |
| 4A. Intermedio | AST decorado | Cuádruplos | Validaciones defensivas de generación |
| 4B. MIPS | Cuádruplos | `.asm` | En ejecución: división o módulo por cero, exceso de llamadas y función sin retorno |

Cada fase se ejecuta únicamente si las anteriores no reportaron errores.

## Fase 1: Análisis léxico

`lexer.py` utiliza el módulo estándar `re`. Combina patrones en una expresión regular con grupos etiquetados y prioridad definida. `Lexer(codigo).tokenize()` devuelve tokens y errores, actualizando línea y columna incluso en comentarios multilínea. Cada `Token` contiene `type`, `value`, `line` y `column`.

| Categoría | Tipos de token |
|---|---|
| Reservadas | `PR_INT PR_FLOAT PR_STRING PR_VOID PR_IF PR_ELSE PR_WHILE PR_FOR PR_RETURN` |
| Identificadores | `ID` |
| Literales | `INT_LITERAL FLOAT_LITERAL STRING_LITERAL` |
| Aritméticos | `OP_PLUS OP_MINUS OP_MUL OP_DIV OP_MOD` |
| Relacionales | `OP_EQ OP_NEQ OP_LT OP_GT OP_LE OP_GE` |
| Asignación y negación | `OP_ASSIGN OP_NOT` |
| Delimitadores | `LPAREN RPAREN LBRACE RBRACE COMMA SEMICOLON` |
| Ignorados | Espacios, tabulaciones, saltos de línea, comentarios `//` y `/* ... */` |

Los errores se acumulan para continuar el recorrido léxico. Ejemplo real de `caso_error_lexico.txt`:

```text
[ERROR LÉXICO] Carácter no reconocido '@' en Posición: [Línea 2, Col 20]
Total de tokens: 15 | errores léxicos: 1
```

## Fase 2: Análisis sintáctico

Parser descendente recursivo escrito a mano. Cada método de `Parser` reconoce una construcción de la gramática. `Parser(tokens).parse()` devuelve el AST y los errores. Compara palabras reservadas, operadores y delimitadores por lexema (`token.value`), e identificadores y literales por tipo.

Soporta declaraciones simples y múltiples, inicializadores, asignaciones, funciones, parámetros, llamadas, bloques, `if/else`, `while`, `for`, `return` y sentencias vacías. El `for` admite omitir sus tres componentes.

Precedencia de mayor a menor: primarias y llamadas; unarios `-` y `!`; `* / %`; `+ -`; `< > <= >=`; `== !=`. Los operadores binarios de un mismo nivel se agrupan de izquierda a derecha. Los paréntesis modifican el agrupamiento.

El método `synchronize()` implementa recuperación en modo pánico: avanza hasta delimitadores o puntos de inicio de sentencia para continuar después de un error.

### Ejemplo de salida con errores

`python main.py tests/caso_error_sintactico.txt` reporta cinco errores. Extracto:

```text
[ERROR SINTÁCTICO] Línea 2, Col 13: Se esperaba una expresión pero se encontró ';'
[ERROR SINTÁCTICO] Línea 3, Col 13: Se esperaba una expresión pero se encontró ';'
Errores sintácticos: 5
```

### Ejemplo de AST

Para `int x = factorial(5);`:

```text
Declaracion: int
└── Variable: x
    └── Llamada: factorial
        └── Entero: 5
```

`ASTNode` contiene `kind`, `value`, `children`, `line` y `column`. `adaptador.py` los transforma a `clase_nodo`, `valor`, `hijos`, `linea` y `columna` de `NodoAST`, que añade `tipo`. Adapta parámetros al formato `tipo nombre` y envuelve asignaciones cuando son sentencias. Así se integran las fases sin reescribir el parser.

## Fase 3: Análisis semántico

`AnalizadorSemantico.visitar()` despacha a métodos `visitar_<Tipo>` y decora las expresiones con `nodo.tipo`. `TablaSimbolos` conserva una pila de ámbitos: global, función, bloques y ciclos `for`. Los parámetros y las declaraciones directas del cuerpo comparten el ámbito de función. La búsqueda recorre desde el ámbito interno hacia el externo, permitiendo sombreado. Una función se registra antes de analizar su cuerpo, lo que permite recursión directa; no implica declaraciones adelantadas de todas las funciones. `imprimir` es predefinida, variádica y `void`.

### Reglas de tipos

| Operación | Resultado |
|---|---|
| `int op int` con `+ - * /` | `int` |
| Aritmética numérica con algún `float` | `float` por promoción |
| `int % int` | `int`, residuo de división truncada hacia cero |
| `!int`, `!float` | `int`: 1 si cero, 0 en otro caso |
| Menos unario numérico | Conserva el tipo |
| `string + string` | `string` |
| Comparaciones numéricas | `int` (0 o 1) |
| Igualdad de cadenas `== !=` | `int` |
| `float x = 1;` | Válido |
| `int x = 1.5;` | Error |

Se verifican redeclaraciones, uso de variables o funciones no declaradas, asignaciones incompatibles, operadores inválidos, cantidad y tipos de argumentos y compatibilidad del retorno. También se comprueban condiciones numéricas y el uso de llamadas `void` como expresiones.

**Errores en cascada:** una expresión inválida recibe el tipo `error`, evitando diagnósticos derivados innecesarios. Los errores independientes se acumulan.

**Rango MIPS32:** los literales enteros deben estar entre -2147483648 y 2147483647. El mínimo negativo se reconoce considerando el menos unario; no se rechaza su magnitud positiva aislada dentro de esa construcción. Los ceros iniciales se normalizan al generar código. No se garantiza detectar todos los desbordamientos aritméticos durante la ejecución.

```text
[ERROR SEMANTICO] Entero fuera del rango de MIPS32: 2147483648 en [Linea 2, Col 14]
[ERROR SEMANTICO] Entero fuera del rango de MIPS32: -2147483649 en [Linea 3, Col 14]
```

Ejemplo de tabla de símbolos de `caso_valido.txt` (extracto):

```text
Nombre    | Categoria | Tipo               | Ambito   | Linea
promedio  | funcion   | int(int, int, int) | global   | 1
nota1     | parametro | int                | promedio | 1
main      | funcion   | void()             | global   | 5
resultado | variable  | int                | main     | 9
```

## Fase 4, parte A: Código intermedio

`GeneradorIntermedio` recorre el AST decorado y emite objetos `Cuadruplo(operador, argumento1, argumento2, resultado)`. Genera temporales `t1`, `t2`, etc., etiquetas `L1`, `L2`, etc., y conversiones `itof` según `nodo.tipo`. Los nombres que colisionan se renombran con sufijos como `.1`. Los argumentos y operandos se conservan en temporales cuando es necesario preservar su valor ante efectos de otras expresiones.

### Conjunto de instrucciones

| Cuádruplo | Tres direcciones | Significado |
|---|---|---|
| `(=, a, -, x)` | `x = a` | Asignación |
| `(op, a, b, t)` con `+ - * / %` | `t = a op b` | Aritmética |
| `(op, a, b, t)` con `< > <= >= == !=` | `t = a op b` | Comparación |
| `(neg, a, -, t)` | `t = -a` | Menos unario |
| `(not, a, -, t)` | `t = !a` | Negación lógica |
| `(itof, a, -, t)` | `t = (float) a` | Promoción int a float |
| `(label, -, -, L)` | `L:` | Etiqueta |
| `(goto, -, -, L)` | `goto L` | Salto incondicional |
| `(if_false, a, -, L)` | `if_false a goto L` | Salto si cero |
| `(param, a, -, -)` | `param a` | Argumento |
| `(call, f, n, t)` | `t = call f, n` | Llamada; resultado opcional |
| `(return, a, -, -)` | `return a` | Retorno; valor opcional |
| `(func, f, params, -)` | `func f(p1, p2):` | Inicio de función |
| `(end_func, -, -, -)` | `end_func` | Fin de función |
| `(halt, -, -, -)` | `halt` | Fin del programa |

### Ejemplo comentado

Programa real `tests/caso_valido.txt`:

```c
int promedio(int nota1, int nota2, int nota3) {
    return (nota1 + nota2 + nota3) / 3;
}
void main() {
    int nota1 = 8;
    int nota2 = 9;
    int nota3 = 10;
    int resultado = promedio(nota1, nota2, nota3);
    imprimir(resultado);
}
```

Código intermedio obtenido, con comentarios explicativos añadidos:

```text
 0: call main, 0                    # entrada al programa
 1: halt                            # termina al regresar de main
 2: func promedio(nota1, nota2, nota3):
 3:     t1 = nota1 + nota2          # primera suma
 4:     t2 = t1 + nota3             # segunda suma
 5:     t3 = t2 / 3                 # división entera
 6:     return t3                   # devuelve el promedio
 7: end_func
 8: func main():
 9:     nota1 = 8
10:     nota2 = 9
11:     nota3 = 10
12:     param nota1                 # argumentos en orden
13:     param nota2
14:     param nota3
15:     t4 = call promedio, 3        # captura el retorno
16:     resultado = t4
17:     param resultado
18:     call imprimir, 1            # muestra 9
19: end_func
```

En `if`, `while` y `for`, las condiciones se traducen mediante `if_false` y etiquetas. Los ciclos regresan a la evaluación de su condición mediante `goto`; el `for` ejecuta su paso después del cuerpo.

## Fase 4, parte B: Código objeto (MIPS)

`GeneradorMips` traduce los cuádruplos a instrucciones MIPS32. `main.py` guarda el resultado en un archivo `.asm`. Los cuádruplos aparecen como comentarios en el ensamblador para facilitar el seguimiento.

### Modelo de memoria

- Globales en `.data`, con etiquetas `g_<nombre>`; cadenas en `.asciiz` y constantes decimales en `.double`.
- Locales, parámetros y temporales en la pila, direccionados desde `$fp`.
- Cada ranura de la pila ocupa 8 bytes; los enteros y punteros usan 4 y los decimales usan 8.
- Operaciones enteras en `$t0` y `$t1`; operaciones decimales en registros de punto flotante como `$f0` y `$f2`.

### Convención de llamadas y registro de activación

`param` reserva 8 bytes en la pila por argumento. `call` usa `jal f_<nombre>` y libera los argumentos al regresar. El resultado entero o puntero se devuelve en `$v0`, el decimal en `$f0`. `return` salta al epílogo de la función, que restaura `$sp`, `$fp` y `$ra` antes de `jr $ra`.

Prólogo de `promedio` (extracto):

```asm
addi $sp, $sp, -16
sw $ra, 8($sp)
sw $fp, 0($sp)
move $fp, $sp
addi $sp, $sp, -24  # tres temporales de 8 bytes
```

El prólogo también incrementa `__depth` y verifica el límite de 1000 llamadas. El epílogo decrementa el contador.

Registro de activación de `promedio(nota1, nota2, nota3)`:

```text
Direcciones altas
            ┌───────────────────────────┐
 $fp + 32   │ nota1 (parámetro 0)       │
 $fp + 24   │ nota2 (parámetro 1)       │ Argumentos del llamador
 $fp + 16   │ nota3 (parámetro 2)       │
            ├───────────────────────────┤
 $fp + 8    │ $ra guardado              │
 $fp + 0    │ $fp del llamador          │ ← $fp
            ├───────────────────────────┤
 $fp - 8    │ t1                        │
 $fp - 16   │ t2                        │ Temporales
 $fp - 24   │ t3                        │ ← $sp
            └───────────────────────────┘
Direcciones bajas
```

Para `n` parámetros, el parámetro `k` (desde cero) está en `$fp + 16 + 8*(n-1-k)`. El local o temporal `i` está en `$fp - 8*(i+1)`. Cada llamada crea su propio marco, permitiendo recursión sin sobrescribir los datos de llamadas anteriores.

### Traducción de operaciones

| Cuádruplo | Instrucciones principales |
|---|---|
| `t = a + b` | `add` |
| `t = a - b` | `sub` |
| `t = a * b` | `mul` |
| `t = a / b` | `beq $t1, $zero, __err_div`; `div`; `mflo` |
| `t = a % b` | `beq $t1, $zero, __err_div`; `div`; `mfhi` |
| Comparaciones | `slt`, `sgt`, `sle`, `sge`, `seq`, `sne` |
| `t = -a` | `neg` o `neg.d` |
| `t = !a` | `seq` para enteros; `c.eq.d` y salto para decimales |
| `if_false a goto L` | `beq` para enteros; comparación con cero y salto para decimales |
| `itof` | `mtc1`, `cvt.d.w` |

Las constantes enteras se cargan con `li`; las variables con `lw` y los resultados se guardan con `sw`. Los decimales usan `l.d`, `s.d` y operaciones de doble precisión. Las cadenas usan las rutinas `__concat` y `__strequal` para concatenación e igualdad. `imprimir` utiliza llamadas al sistema de MARS según el tipo del argumento.

### Errores de ejecución

| Situación | Mensaje |
|---|---|
| División o módulo entre cero | `[ERROR DE EJECUCION] Division entre cero` |
| Más de 1000 llamadas anidadas | `[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas` |
| Función no void que termina sin retorno | `[ERROR DE EJECUCION] La funcion 'nombre' termino sin retornar un valor` |

Estas rutinas imprimen el diagnóstico y finalizan el programa en MARS. Son distintas de los errores de compilación de Python. El código de salida del simulador no necesariamente indica el error del programa fuente.

## Casos de prueba

| Caso | Salida esperada en MARS | Captura de ejecución en MARS |
|---|---|---|
| `tests/caso_valido.txt` | `9` | `tests/capturas/caso_valido.png` |
| `tests/caso_recursion.txt` | `1 1`, `2 2`, `3 6`, `4 24`, `5 120` | `tests/capturas/caso_recursion.png` |
| `tests/caso_error_division.txt` | `[ERROR DE EJECUCION] Division entre cero` | `tests/capturas/caso_error_division.png` |

Los tres resultados fueron verificados en la computadora de desarrollo. Las capturas de la interfaz gráfica están disponibles en tests/capturas/.

### Pruebas adicionales de regresión

| Archivo o entrada | Resultado esperado |
|---|---|
| `caso_operadores.txt` | 14 resultados: 1, 1, 0, 1, 0, 0, 1, 1, 0, -1, 1, 5, 1, -3 |
| `caso_error_modulo.txt` | Error de división entre cero en MARS |
| `caso_error_tipos_operadores.txt` | Tres errores semánticos |
| `caso_error_rango.txt` | Dos errores semánticos por rango |
| `caso_limites_enteros.txt` | 2147483647, -2147483648, 1 |
| Archivo inexistente o directorio | Error de archivo, salida 1 |
| Argumentos inválidos | Mensaje de uso, salida 1 |
| `for_variantes.txt` | Compila sin errores; no ejecutar en MARS porque contiene un ciclo infinito intencional |

### Casos para la presentación (`tests/`)

| Archivo | Qué muestra |
|---|---|
| `caso_presentacion.txt` | Funciones, if, while, for y recursión; salida 33 |
| `caso_error_lexico.txt` | Carácter inválido, un error léxico |
| `caso_error_sintactico.txt` | Cinco errores en una ejecución mediante modo pánico |
| `caso_error_semantico.txt` | Seis errores: redeclaración, variable no declarada, asignación, operador, argumentos y retorno |
| `caso_error_division.txt` | División entre cero en MARS |
| `caso_error_recursion.txt` | Exceso de llamadas anidadas en MARS |
| `caso_error_return.txt` | Función `calcular` termina sin retornar un valor |


> Nota: se utiliza `sintactico.py` en lugar de `parser.py` para evitar confusiones con el módulo estándar `parser` de versiones antiguas de Python. Los casos de defensa se encuentran actualmente en `tests/`, no en una subcarpeta `presentacion/`.


## Evidencias de ejecución

- [Promedio de tres notas](tests/capturas/caso_valido.png)
- [Factorial recursivo](tests/capturas/caso_recursion.png)
- [Error de división entre cero](tests/capturas/caso_error_division.png)
- [Salida del compilador y cuádruplos](tests/caso_valido_salida.txt)
- [Gramática del lenguaje](GRAMATICA.md)


## Optimizaciones del compilador

### Plegado de constantes (Constant Folding)

El compilador incorpora una optimización durante la generación
de código intermedio, implementada en el método
`plegar_constante()` de la clase `GeneradorIntermedio`.

Esta optimización permite evaluar expresiones constantes
enteras durante la compilación, reduciendo la cantidad de
variables temporales y cuádruplos generados.

Características:

- Evaluación recursiva de expresiones constantes.
- Respeto de la precedencia de operadores.
- Plegado completo y parcial de expresiones.
- Soporte de operaciones aritméticas, comparaciones
  y negaciones enteras.
- Respeto del rango de enteros de MIPS32.
- Conservación del AST sintáctico y del AST decorado.
- Conservación de las verificaciones de división y módulo
  entre cero durante la ejecución.

Ejemplo:

    int resultado = 2 + 3 * 4;

Código intermedio sin optimización:

    t1 = 3 * 4
    t2 = 2 + t1
    resultado = t2
    halt

Código intermedio optimizado:

    resultado = 14
    halt

Resultados de las pruebas:

| Caso | Antes | Después | Reducción |
|---|---:|---:|---:|
| Precedencia | 4 | 2 | 50 % |
| Operadores | 51 | 41 | 19.61 % |
| Presentación | 45 | 45 | 0 % |

### Prueba del plegado de constantes

    python main.py tests/caso_plegado_constantes.txt --ast --cuadruplos

    java -jar Mars4_5.jar nc tests/caso_plegado_constantes.asm

Resultado esperado:

    14
    17
    -3
    1
    1
    4
    1

Las operaciones con flotantes, cadenas, división, módulo
y resultados fuera del rango permitido no se pliegan
mediante esta optimización.


### Optimización mirilla (Peephole Optimization)

El compilador incorpora una optimización sobre el código
ensamblador MIPS mediante el método `optimizar_mirilla()`
de la clase `GeneradorMips`, ubicada en `mips.py`.

Esta técnica examina instrucciones consecutivas para
eliminar recargas redundantes de valores que ya se
encuentran disponibles en los registros del procesador.

Características:

- Eliminación de recargas redundantes de enteros (sw/lw).
- Eliminación de recargas redundantes de flotantes (s.d/l.d).
- Verificación del registro y dirección de memoria.
- Conservación de etiquetas, saltos y comentarios.
- Conservación de las verificaciones de errores de ejecución.
- No modifica los AST ni los cuádruplos generados.

Ejemplo sin optimización:

    sw $t0, -8($fp)
    lw $t0, -8($fp)

Ejemplo optimizado:

    sw $t0, -8($fp)

Resultados:

| Caso de prueba | Instrucciones eliminadas |
|---|---:|
| Presentación | 7 |
| Mirilla | 5 |
| Recursividad | 3 |
| División entre cero | 1 |
| Total | 16 |

### Prueba de optimización mirilla

    python main.py tests/caso_mirilla.txt --cuadruplos --asm

    java -jar Mars4_5.jar nc tests/caso_mirilla.asm

Resultado esperado:

    7
    2.5

## Verificaciones semánticas adicionales

El analizador semántico incorpora verificaciones
complementarias para detectar errores antes de generar
código intermedio y ensamblador MIPS.

Entre las verificaciones implementadas se encuentran:

- Validación del rango de enteros de MIPS32.
- Reconocimiento del entero mínimo de 32 bits.
- Restricción del operador módulo a operandos enteros.
- Validación de operadores unarios según el tipo.
- Restricción de funciones void dentro de expresiones.
- Validación de tipos de argumentos de funciones.
- Validación de condiciones numéricas en if, while y for.
- Prevención de errores semánticos en cascada.
- Identificación de expresiones erróneas en el AST decorado.

### Casos de prueba

| Archivo | Errores semánticos esperados |
|---|---:|
| caso_error_rango.txt | 2 |
| caso_error_tipos_operadores.txt | 3 |
| caso_semantico_adicional.txt | 6 |

Comandos de ejecución:

    python main.py tests/caso_error_rango.txt --ast

    python main.py tests/caso_error_tipos_operadores.txt --ast

    python main.py tests/caso_semantico_adicional.txt --ast

Cuando se detectan errores semánticos, el compilador
presenta los mensajes correspondientes con su línea
y columna, muestra la tabla de símbolos y el AST
decorado si se solicita, y finaliza con código de
salida 1 sin generar nuevo código intermedio ni MIPS.


## Validación integral automatizada

El proyecto incluye el archivo validar_compilador.py,
que permite ejecutar una batería de pruebas de regresión
sobre las cuatro fases del compilador y sus optimizaciones.

### Ejecución

Desde la raíz del proyecto:

    python validar_compilador.py

El script utiliza únicamente bibliotecas estándar de Python
y el simulador MARS 4.5 incluido en el repositorio.

Las pruebas se ejecutan utilizando archivos temporales
para evitar sobrescribir los ensambladores existentes.

### Resultados de validación

| Categoría | Pruebas superadas |
|---|---:|
| Programas válidos y optimizaciones | 14/14 |
| Errores durante la ejecución | 5/5 |
| Variantes del ciclo for | 1/1 |
| Errores léxicos | 2/2 |
| Errores sintácticos | 3/3 |
| Errores semánticos | 4/4 |
| Pruebas complementarias | 4/4 |
| Total | 33/33 |

Resultado obtenido:

    Total: 33 | Correctos: 33 | Fallos: 0

Código de salida: 0.

Fecha de validación: 3 de diciembre de 2026.

El caso for_variantes se verifica únicamente mediante
compilación debido a que contiene un ciclo infinito
intencional.