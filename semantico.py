class Simbolo:
    def __init__(self, nombre, categoria, tipo, ambito, linea, parametros=(), variadico=False):
        self.nombre = nombre
        self.categoria = categoria
        self.tipo = tipo
        self.ambito = ambito
        self.linea = linea
        self.parametros = parametros
        self.variadico = variadico

    def etiqueta_tipo(self):
        if self.categoria == 'funcion':
            return f"{self.tipo}({', '.join(self.parametros)})"
        return self.tipo


class ErrorSemantico:
    def __init__(self, mensaje, linea, columna):
        self.mensaje = mensaje
        self.linea = linea
        self.columna = columna


class TablaSimbolos:
    def __init__(self):
        self.ambitos = [('global', {})]
        self.todos_simbolos = []

    @property
    def ambito_actual(self):
        return self.ambitos[-1][0]

    def abrir_ambito(self, nombre):
        self.ambitos.append((nombre, {}))

    def cerrar_ambito(self):
        self.ambitos.pop()

    def declarar(self, simbolo):
        nombre, actual = self.ambitos[-1]
        if simbolo.nombre in actual:
            return actual[simbolo.nombre]
        actual[simbolo.nombre] = simbolo
        if simbolo.ambito != '-':
            self.todos_simbolos.append(simbolo)
        return None

    def buscar(self, nombre):
        for nombre_ambito, ambito in reversed(self.ambitos):
            if nombre in ambito:
                return ambito[nombre]
        return None


ERROR = 'error'
NUMERICOS = ('int', 'float')


def compatible_asignacion(destino, valor):
    if destino == valor and destino != 'void':
        return True
    return destino == 'float' and valor == 'int'


def tipo_resultado_binario(operador, izquierdo, derecho):
    if izquierdo == ERROR or derecho == ERROR:
        return ERROR
    if operador == '%':
        return 'int' if izquierdo == derecho == 'int' else ERROR
    if izquierdo in NUMERICOS and derecho in NUMERICOS:
        if operador in ('<', '>', '<=', '>=', '==', '!='):
            return 'int'
        if operador in ('+', '-', '*', '/'):
            if izquierdo == 'float' or derecho == 'float':
                return 'float'
            return 'int'
    if izquierdo == 'string' and derecho == 'string':
        if operador == '+':
            return 'string'
        if operador in ('==', '!='):
            return 'int'
    return ERROR


class AnalizadorSemantico:
    def __init__(self):
        self.tabla = TablaSimbolos()
        self.errores = []
        self.funcion_actual = None
        self.tabla.declarar(Simbolo('imprimir', 'funcion', 'void', '-', 0, variadico=True))

    def error(self, mensaje, nodo):
        self.errores.append(ErrorSemantico(mensaje, nodo.linea, nodo.columna))

    def analizar(self, ast):
        self.visitar(ast)
        return self.tabla, self.errores

    def visitar(self, nodo):
        metodos = {
            'children': self.visitar_hijos,
            'Programa': self.visitar_Programa,
            'Entero': self.visitar_Entero,
            'Flotante': self.visitar_Flotante,
            'Cadena': self.visitar_Cadena,
            'Declaracion': self.visitar_Declaracion,
            'Funcion': self.visitar_Funcion,
            'Bloque': self.visitar_Bloque,
            'If': self.visitar_If,
            'While': self.visitar_While,
            'For': self.visitar_For,
            'Return': self.visitar_Return,
            'SentenciaVacia': self.visitar_SentenciaVacia,
            'SentenciaExpresion': self.visitar_SentenciaExpresion,
            'Identificador': self.visitar_Identificador,
            'Asignacion': self.visitar_Asignacion,
            'OpBinaria': self.visitar_OpBinaria,
            'OpUnaria': self.visitar_OpUnaria,
            'Llamada': self.visitar_Llamada,
        }
        metodo = metodos[nodo.clase_nodo]
        resultado = metodo(nodo)
        if resultado is not None:
            nodo.tipo = resultado
        return resultado

    def visitar_hijos(self, nodo):
        for hijo in nodo.hijos:
            self.visitar(hijo)

    def visitar_Programa(self, nodo):
        self.visitar_hijos(nodo)

    def visitar_Entero(self, nodo):
        # Comparar magnitudes sin convertir literales arbitrariamente largos.
        magnitud = nodo.valor.lstrip('0') or '0'
        if len(magnitud) > 10 or (len(magnitud) == 10 and magnitud > '2147483647'):
            self.error(f'Entero fuera del rango de MIPS32: {nodo.valor}', nodo)
            return ERROR
        return 'int'

    def visitar_Flotante(self, nodo):
        return 'float'

    def visitar_Cadena(self, nodo):
        return 'string'

    def declarar_simbolo(self, simbolo, nodo):
        anterior = self.tabla.declarar(simbolo)
        if anterior is not None:
            self.error(f"{simbolo.categoria.capitalize()} '{simbolo.nombre}' ya declarada en este ambito (Linea {anterior.linea})", nodo)

    def visitar_Declaracion(self, nodo):
        for variable in nodo.hijos:
            simbolo = Simbolo(variable.valor, 'variable', nodo.valor,
                            self.tabla.ambito_actual, variable.linea)
            self.declarar_simbolo(simbolo, variable)
            if len(variable.hijos) > 0:
                tipo = self.visitar(variable.hijos[0])
                self.verificar_asignacion(simbolo, tipo, variable)

    def verificar_asignacion(self, simbolo, tipo, nodo):
        if tipo == ERROR:
            return False
        if not compatible_asignacion(simbolo.tipo, tipo):
            self.error(f"Tipos incompatibles: no se puede asignar '{tipo}' a '{simbolo.nombre}' de tipo '{simbolo.tipo}'", nodo)
            return False
        return True

    def visitar_Funcion(self, nodo):
        tipo, nombre = nodo.valor.split()
        parametros = nodo.hijos[0].hijos
        tipos = []
        for parametro in parametros:
            tipo_param, nombre_param = parametro.valor.split()
            tipos.append(tipo_param)
        funcion = Simbolo(nombre, 'funcion', tipo, self.tabla.ambito_actual,
                         nodo.linea, tipos)
        self.declarar_simbolo(funcion, nodo)
        anterior = self.funcion_actual
        self.funcion_actual = funcion
        self.tabla.abrir_ambito(nombre)
        for parametro in parametros:
            tipo_param, nombre_param = parametro.valor.split()
            simbolo = Simbolo(nombre_param, 'parametro', tipo_param,
                            self.tabla.ambito_actual, parametro.linea)
            self.declarar_simbolo(simbolo, parametro)
        self.visitar_hijos(nodo.hijos[1])
        self.tabla.cerrar_ambito()
        self.funcion_actual = anterior

    def visitar_Bloque(self, nodo):
        nombre = self.tabla.ambito_actual + ' > bloque L' + str(nodo.linea)
        self.tabla.abrir_ambito(nombre)
        self.visitar_hijos(nodo)
        self.tabla.cerrar_ambito()

    def verificar_condicion(self, condicion, palabra_reservada):
        expresion = condicion.hijos[0]
        tipo_condicion = self.visitar(expresion)
        if tipo_condicion not in NUMERICOS and tipo_condicion != ERROR:
            self.error(f"La condicion del '{palabra_reservada}' debe ser numerica, se encontro '{tipo_condicion}'", expresion)

    def visitar_If(self, nodo):
        self.verificar_condicion(nodo.hijos[0], 'if')
        for rama in nodo.hijos[1:]:
            self.visitar(rama.hijos[0])

    def visitar_While(self, nodo):
        self.verificar_condicion(nodo.hijos[0], 'while')
        self.visitar(nodo.hijos[1])

    def visitar_For(self, nodo):
        nombre = self.tabla.ambito_actual + ' > for L' + str(nodo.linea)
        self.tabla.abrir_ambito(nombre)
        # El ultimo hijo siempre es el cuerpo del for.
        for hijo in nodo.hijos[:-1]:
            if hijo.clase_nodo == 'Condicion':
                self.verificar_condicion(hijo, 'for')
            else:
                self.visitar_hijos(hijo)
        self.visitar(nodo.hijos[-1])
        self.tabla.cerrar_ambito()

    def visitar_Return(self, nodo):
        tipo = None
        if len(nodo.hijos) > 0:
            tipo = self.visitar(nodo.hijos[0])
        funcion = self.funcion_actual
        if funcion is None:
            self.error("'return' fuera de una funcion", nodo)
        elif funcion.tipo == 'void' and tipo is not None:
            self.error(f"La funcion '{funcion.nombre}' es de tipo 'void' y no puede retornar un valor", nodo)
        elif funcion.tipo != 'void' and tipo is None:
            self.error(f"La funcion '{funcion.nombre}' debe retornar un valor de tipo '{funcion.tipo}'", nodo)
        elif tipo is not None and tipo != ERROR and not compatible_asignacion(funcion.tipo, tipo):
            self.error(f"La funcion '{funcion.nombre}' no puede retornar '{tipo}', se esperaba '{funcion.tipo}'", nodo)

    def visitar_SentenciaVacia(self, nodo):
        pass

    def visitar_SentenciaExpresion(self, nodo):
        expresion = nodo.hijos[0]
        if expresion.clase_nodo == 'Llamada':
            expresion.tipo = self.verificar_llamada(expresion, True)
        else:
            self.visitar(expresion)

    def buscar_variable(self, nodo):
        simbolo = self.tabla.buscar(nodo.valor)
        if simbolo is None:
            self.error(f"Variable '{nodo.valor}' no declarada", nodo)
            return None
        if simbolo.categoria == 'funcion':
            self.error(f"'{nodo.valor}' es una funcion, no una variable", nodo)
            return None
        return simbolo

    def visitar_Identificador(self, nodo):
        simbolo = self.buscar_variable(nodo)
        if simbolo is None:
            return ERROR
        return simbolo.tipo

    def visitar_Asignacion(self, nodo):
        simbolo = self.buscar_variable(nodo)
        tipo = self.visitar(nodo.hijos[0])
        if simbolo is None:
            return ERROR
        if not self.verificar_asignacion(simbolo, tipo, nodo):
            return ERROR
        return simbolo.tipo

    def visitar_OpBinaria(self, nodo):
        izquierda = self.visitar(nodo.hijos[0])
        derecha = self.visitar(nodo.hijos[1])
        if izquierda == ERROR or derecha == ERROR:
            return ERROR
        tipo = tipo_resultado_binario(nodo.valor, izquierda, derecha)
        if tipo == ERROR:
            self.error(f"Operador '{nodo.valor}' no aplicable entre '{izquierda}' y '{derecha}'", nodo)
        return tipo

    def visitar_OpUnaria(self, nodo):
        hijo = nodo.hijos[0]
        # El signo menos es un nodo separado; INT_MIN es un caso valido.
        if nodo.valor == '-' and hijo.clase_nodo == 'Entero':
            magnitud = hijo.valor.lstrip('0') or '0'
            if magnitud == '2147483648':
                hijo.tipo = 'int'
                return 'int'
            if len(magnitud) > 10 or (len(magnitud) == 10 and magnitud > '2147483648'):
                self.error(f'Entero fuera del rango de MIPS32: -{hijo.valor}', nodo)
                hijo.tipo = ERROR
                return ERROR
        tipo = self.visitar(nodo.hijos[0])
        if tipo == ERROR:
            return ERROR
        if tipo not in NUMERICOS:
            self.error(f"Operador '{nodo.valor}' no aplicable a '{tipo}'", nodo)
            return ERROR
        return 'int' if nodo.valor == '!' else tipo

    def visitar_Llamada(self, nodo):
        return self.verificar_llamada(nodo, False)

    def verificar_llamada(self, nodo, permitir_void):
        simbolo = self.tabla.buscar(nodo.valor)
        tipos = []
        for argumento in nodo.hijos:
            tipos.append(self.visitar(argumento))
        if simbolo is None:
            self.error(f"Funcion '{nodo.valor}' no declarada", nodo)
            return ERROR
        if simbolo.categoria != 'funcion':
            self.error(f"'{nodo.valor}' es una variable, no una funcion", nodo)
            return ERROR
        valido = ERROR not in tipos
        if not simbolo.variadico:
            if len(tipos) != len(simbolo.parametros):
                self.error(f"La funcion '{nodo.valor}' espera {len(simbolo.parametros)} argumento(s) pero recibio {len(tipos)}", nodo)
                valido = False
            else:
                for i in range(len(tipos)):
                    if tipos[i] != ERROR and not compatible_asignacion(simbolo.parametros[i], tipos[i]):
                        self.error(f"Argumento {i + 1} de '{nodo.valor}': se esperaba '{simbolo.parametros[i]}' y se recibio '{tipos[i]}'", nodo.hijos[i])
                        valido = False
        if simbolo.tipo == 'void' and not permitir_void:
            self.error(f"La funcion '{nodo.valor}' es de tipo 'void' y no puede usarse en una expresion", nodo)
            valido = False
        if not valido:
            return ERROR
        return simbolo.tipo


def formatear_tabla(tabla):
    filas = [['Nombre', 'Categoria', 'Tipo', 'Ambito', 'Linea']]
    for simbolo in tabla.todos_simbolos:
        filas.append([simbolo.nombre, simbolo.categoria, simbolo.etiqueta_tipo(),
                      simbolo.ambito, str(simbolo.linea)])
    anchos = [6, 9, 6, 6, 5]
    for fila in filas:
        for i in range(len(fila)):
            anchos[i] = max(anchos[i], len(fila[i]))
    lineas = []
    for fila in filas:
        celdas = []
        for i in range(len(fila)):
            celdas.append(fila[i].ljust(anchos[i]))
        lineas.append(' | '.join(celdas).rstrip())
    return '\n'.join(lineas)
