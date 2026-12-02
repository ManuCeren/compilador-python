# Gramática del lenguaje del compilador

## 1. Introducción

El compilador implementa un lenguaje educativo de sintaxis similar a C mediante Python. El análisis sintáctico utiliza descenso recursivo y construye un árbol de sintaxis abstracta (AST). El adaptador convierte este árbol al formato utilizado por el análisis semántico y la generación de código intermedio.

La gramática es una propuesta del equipo basada en la implementación actual; no constituye una especificación oficial proporcionada por el catedrático.

## 2. Notación y reglas de producción

Se utiliza una notación EBNF simplificada: `*` indica cero o más repeticiones, `?` indica una parte opcional, `|` indica alternativas y las comillas delimitan terminales. `ID`, `INT_LITERAL`, `FLOAT_LITERAL` y `STRING_LITERAL` representan categorías de tokens.

```ebnf
programa     = sentencia* ;
sentencia    = declaracion | funcion | asignacion ";" | llamada ";"
             | bloque | condicional | ciclo_while | ciclo_for | retorno | ";" ;
declaracion  = tipo variable ("," variable)* ";" ;
variable     = ID ("=" expresion)? ;
tipo         = "int" | "float" | "string" ;
funcion      = (tipo | "void") ID "(" parametros? ")" bloque ;
parametros   = parametro ("," parametro)* ;
parametro    = tipo ID ;
asignacion   = ID "=" expresion ;
bloque       = "{" sentencia* "}" ;
condicional  = "if" "(" expresion ")" sentencia ("else" sentencia)? ;
ciclo_while  = "while" "(" expresion ")" sentencia ;
ciclo_for    = "for" "(" inicio_for expresion? ";" paso_for? ")" sentencia ;
inicio_for   = declaracion | asignacion ";" | expresion? ";" ;
paso_for     = asignacion | expresion ;
retorno      = "return" expresion? ";" ;
expresion    = igualdad ;
igualdad     = comparacion (("==" | "!=") comparacion)* ;
comparacion  = termino ((">" | ">=" | "<" | "<=") termino)* ;
termino      = factor (("+" | "-") factor)* ;
factor       = unario (("*" | "/" | "%") unario)* ;
unario       = ("-" | "!") unario | primario ;
primario     = INT_LITERAL | FLOAT_LITERAL | STRING_LITERAL
             | ID | llamada | "(" expresion ")" ;
llamada      = ID "(" argumentos? ")" ;
argumentos   = expresion ("," expresion)* ;
```

Las alternativas que comparten prefijos se resuelven mediante inspección de tokens en el parser. El `else` se asocia al `if` pendiente más cercano. La gramática describe las construcciones sintácticas previstas, no garantiza que toda combinación sea semánticamente válida o ejecutable en MIPS.

## 3. Precedencia y asociatividad

De mayor a menor precedencia:

| Nivel | Operadores | Asociatividad |
|---|---|---|
| 1 | Literales, identificadores, llamadas y paréntesis | — |
| 2 | `-` unario, `!` | Derecha |
| 3 | `*`, `/`, `%` | Izquierda |
| 4 | `+`, `-` binario | Izquierda |
| 5 | `<`, `<=`, `>`, `>=` | Izquierda |
| 6 | `==`, `!=` | Izquierda |

Por ejemplo, `2 + 3 * 4` se interpreta como `2 + (3 * 4)`. La asignación no es un operador general de expresión; se reconoce como sentencia o en las posiciones correspondientes del `for`.

## 4. Análisis sintáctico y recuperación de errores

`Parser.parse()` devuelve el AST y una lista de errores. El parser incorpora un token EOF y utiliza `expect()` y `expect_id()` para comprobar los elementos esperados. Los errores incluyen línea y columna.

El método `synchronize()` aplica recuperación en modo pánico: avanza hasta un punto y coma, una llave de cierre o un nuevo inicio reconocible de sentencia. El parser y el analizador de bloques incluyen controles de avance para evitar quedarse en la misma posición. Así se pueden reportar varios errores en una ejecución.

## 5. Contrato del AST sintáctico

La clase `ASTNode` de `sintactico.py` contiene `kind`, `value`, `children`, `line` y `column`. El método `pretty()` representa el árbol.

| Nodo (`kind`) | Valor (`value`) | Hijos (`children`) |
|---|---|---|
| Programa | — | Sentencias |
| Bloque | — | Sentencias |
| Declaracion | Tipo | Uno o más nodos Variable |
| Variable | Nombre | Inicializador opcional |
| Asignacion | Nombre | Expresión asignada |
| Identificador | Nombre | Ninguno |
| Entero, Flotante, Cadena | Lexema | Ninguno |
| OpBinaria | Operador | Operandos izquierdo y derecho |
| OpUnaria | Operador | Operando |
| If | — | Condicion, Entonces y SiNo opcional |
| While | — | Condicion y cuerpo |
| For | — | Inicio, Condicion y Paso opcionales; cuerpo obligatorio al final |
| Inicio, Condicion, Paso | — | Nodo correspondiente |
| Entonces, SiNo | — | Sentencia de la rama |
| Funcion | `tipo nombre` | Parametros y Bloque |
| Parametros | — | Nodos Parametro |
| Parametro | Tipo | Identificador |
| Return | — | Expresión opcional |
| Llamada | Nombre | Argumentos |
| SentenciaExpresion | — | Llamada |
| SentenciaVacia | — | Ninguno |

## 6. Adaptación y AST decorado

`adaptador.py` implementa `adaptar_ast()`, que convierte recursivamente `ASTNode` a `NodoAST`.

| ASTNode | NodoAST |
|---|---|
| kind | clase_nodo |
| value | valor |
| children | hijos |
| line | linea |
| column | columna |
| — | tipo (inicialmente None) |

Los parámetros pasan de un valor de tipo con un hijo Identificador a un valor `tipo nombre` sin hijos. Las asignaciones directas bajo Programa, Bloque, Entonces, SiNo o como cuerpo de While y For se envuelven en SentenciaExpresion. Las asignaciones de Inicio y Paso del For mantienen su estructura directa.

El analizador semántico anota el atributo `tipo` de las expresiones visitadas; `mostrar_arbol()` presenta las anotaciones. No todos los nodos estructurales requieren un tipo.

## 7. Reglas semánticas

### 7.1 Tipos y operadores

Los tipos de datos son `int`, `float` y `string`. `void` se utiliza como retorno de funciones. Se admite asignación entre tipos iguales distintos de void y conversión implícita de int a float, pero no de float a int.

| Operación | Operandos | Resultado |
|---|---|---|
| `+`, `-`, `*`, `/` | Numéricos | float si alguno es float; int en otro caso |
| `%` | int, int | int |
| `<`, `<=`, `>`, `>=`, `==`, `!=` | Numéricos | int |
| `+` | string, string | string |
| `==`, `!=` | string, string | int |
| `-` unario | int o float | Tipo del operando |
| `!` | int o float | int |

El módulo representa el residuo de una división truncada hacia cero. La negación lógica devuelve 1 si el operando es cero y 0 en otro caso. Las condiciones de if, while y for deben ser numéricas cuando están presentes. Las operaciones incompatibles generan errores semánticos.

### 7.2 Rango de enteros MIPS32

Los literales enteros con signo deben estar comprendidos entre -2147483648 y 2147483647. El analizador comprueba la magnitud sin convertir literales arbitrariamente largos y admite el caso especial del mínimo entero mediante el nodo de menos unario. Los ceros iniciales no alteran la magnitud. Esta comprobación de literales no equivale a detectar todo posible desbordamiento aritmético durante la ejecución.

### 7.3 Tabla de símbolos y ámbitos

La tabla de símbolos registra nombre, categoría, tipo, ámbito y línea. La búsqueda comienza en el ámbito más interno y continúa hacia los exteriores. Se rechazan redeclaraciones dentro del mismo ámbito. Se crean ámbitos para funciones, bloques visitados y ciclos for; el cuerpo inmediato de una función comparte ámbito con sus parámetros.

Las declaraciones se procesan en orden. La función se registra antes de analizar su cuerpo, lo que permite la recursión directa. No se presupone una pasada previa para registrar funciones declaradas posteriormente.

### 7.4 Funciones y retornos

Se verifica la existencia de variables y funciones, su categoría, la cantidad y compatibilidad de argumentos y el uso de return dentro de una función. Un return con valor en una función void, un return sin valor en una función no void y un retorno de tipo incompatible generan errores. Las llamadas void no pueden utilizarse como expresiones con valor. `imprimir` es una función incorporada variádica de retorno void.

La comprobación de los return presentes no implica un análisis estático exhaustivo de todos los caminos de retorno.

## 8. Integración con generación de código

Flujo: código fuente → lexer.py → sintactico.py → adaptador.py → semantico.py → intermedio.py → mips.py → archivo .asm → MARS 4.5.

El código intermedio representa el módulo mediante `%`, la negación lógica mediante `not` y el menos unario mediante `neg`. La división o módulo entre cero se controla durante la ejecución del ensamblador generado. Para instrucciones de compilación y ejecución, consultar README.md.

## 9. Ejemplo

```c
int factorial(int n) {
    if (n <= 1) {
        return 1;
    }
    return n * factorial(n - 1);
}

void main() {
    for (int i = 1; i <= 5; i = i + 1) {
        imprimir(i, factorial(i));
    }
}
```

Este ejemplo combina funciones, parámetros, condiciones, recursión, retorno, declaración local, ciclo for y llamadas. Corresponde a `tests/caso_recursion.txt`.
