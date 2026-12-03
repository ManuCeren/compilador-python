class Cuadruplo:

    def __init__(self, operador, argumento1=None, argumento2=None, resultado=None):
        self.operador = operador
        self.argumento1 = argumento1
        self.argumento2 = argumento2
        self.resultado = resultado

    def __str__(self):
        operador = self.operador
        argumento1 = self.argumento1
        argumento2 = self.argumento2
        resultado = self.resultado
        if operador == '=':
            return f"{resultado} = {argumento1}"
        if operador in OPERADORES_BINARIOS:
            return f"{resultado} = {argumento1} {operador} {argumento2}"
        if operador == 'neg':
            return f"{resultado} = -{argumento1}"
        if operador == 'not':
            return f"{resultado} = !{argumento1}"
        if operador == 'itof':
            return f"{resultado} = (float) {argumento1}"
        if operador == 'label':
            return f"{resultado}:"
        if operador == 'goto':
            return f"goto {resultado}"
        if operador == 'if_false':
            return f"if_false {argumento1} goto {resultado}"
        if operador == 'param':
            return f"param {argumento1}"
        if operador == 'call':
            if resultado:
                return f"{resultado} = call {argumento1}, {argumento2}"
            return f"call {argumento1}, {argumento2}"
        if operador == 'return':
            if argumento1 is not None:
                return f"return {argumento1}"
            return "return"
        if operador == 'func':
            return f"func {argumento1}({argumento2 or ''}):"
        return operador


OPERADORES_BINARIOS = {'+', '-', '*', '/', '%', '<', '>', '<=', '>=', '==', '!='}
VALORES_INICIALES = {'int': '0', 'float': '0.0', 'string': '""'}

class GeneradorIntermedio:

    def __init__(self):
        self.codigo = []
        self.contador_temporales = 0
        self.contador_etiquetas = 0
        self.ambitos = [{}]
        self.contador_renombres = {}
        self.nombres_globales = set()
        self.funciones = {}
        self.tipo_retorno_actual = None
        self.funcion_actual = ''
        self.tipos = {'': {}}
        self.tipos_retorno = {}

    def emitir(self, operador, argumento1=None, argumento2=None, resultado=None):
        self.codigo.append(Cuadruplo(operador, argumento1, argumento2, resultado))

    def nuevo_temporal(self, tipo):
        self.contador_temporales += 1
        nombre = f"t{self.contador_temporales}"
        self.tipos[self.funcion_actual][nombre] = tipo
        return nombre

    def nueva_etiqueta(self):
        self.contador_etiquetas += 1
        return f"L{self.contador_etiquetas}"

    def declarar(self, nombre, tipo):
        visible = nombre in self.tipos[self.funcion_actual]
        if self.funcion_actual != '' and nombre in self.nombres_globales:
            visible = True
        if nombre.startswith('t') and nombre[1:].isdigit():
            visible = True
        nombre_intermedio = nombre
        if visible:
            if nombre not in self.contador_renombres:
                self.contador_renombres[nombre] = 0
            self.contador_renombres[nombre] += 1
            nombre_intermedio = f"{nombre}.{self.contador_renombres[nombre]}"
        self.ambitos[-1][nombre] = nombre_intermedio
        self.tipos[self.funcion_actual][nombre_intermedio] = tipo
        return nombre_intermedio

    def resolver(self, nombre):
        for ambito in reversed(self.ambitos):
            if nombre in ambito:
                return ambito[nombre]
        return nombre

    def convertir(self, operando, tipo_origen, tipo_destino):
        """Inserta la conversion implicita int -> float que valido la Fase 3."""
        if tipo_origen == 'int' and tipo_destino == 'float':
            temporal = self.nuevo_temporal('float')
            self.emitir('itof', operando, None, temporal)
            return temporal
        return operando

    def generar(self, ast):
        funciones = []
        for nodo in ast.hijos:
            if nodo.clase_nodo == 'Funcion':
                funciones.append(nodo)
                tipo, nombre = nodo.valor.split()
                self.funciones[nombre] = nodo
                self.tipos_retorno[nombre] = tipo
            elif nodo.clase_nodo == 'Declaracion':
                for variable in nodo.hijos:
                    self.nombres_globales.add(variable.valor)
        for nodo in ast.hijos:
            if nodo.clase_nodo != 'Funcion':
                self.traducir_sentencia(nodo)
        if 'main' in self.funciones:
            if self.funciones['main'].hijos[0].hijos:
                raise ValueError('La funcion main no debe recibir parametros')
            self.emitir('call', 'main', '0')
        self.emitir('halt')
        for nodo in funciones:
            self.traducir_funcion(nodo)
        return self.codigo

    def traducir_funcion(self, nodo):
        tipo, nombre = nodo.valor.split()
        self.funcion_actual = nombre
        self.tipo_retorno_actual = tipo
        self.tipos[nombre] = {}
        self.ambitos.append({})
        parametros = []
        for parametro in nodo.hijos[0].hijos:
            tipo_param, nombre_param = parametro.valor.split()
            parametros.append(self.declarar(nombre_param, tipo_param))
        self.emitir('func', nombre, ', '.join(parametros))
        for sentencia in nodo.hijos[1].hijos:
            self.traducir_sentencia(sentencia)
        self.emitir('end_func')
        self.ambitos.pop()
        self.funcion_actual = ''
        self.tipo_retorno_actual = None

    def traducir_sentencia(self, nodo):
        metodos = {
            'Declaracion': self.traducir_Declaracion,
            'SentenciaExpresion': self.traducir_SentenciaExpresion,
            'SentenciaVacia': self.traducir_SentenciaVacia,
            'Bloque': self.traducir_Bloque,
            'If': self.traducir_If,
            'While': self.traducir_While,
            'For': self.traducir_For,
            'Return': self.traducir_Return
        }
        if nodo.clase_nodo not in metodos:
            raise ValueError(f"Sentencia no soportada: {nodo.clase_nodo}")
        metodo = metodos[nodo.clase_nodo]
        metodo(nodo)

    def traducir_Declaracion(self, nodo):
        for variable in nodo.hijos:
            nombre = self.declarar(variable.valor, nodo.valor)
            valor = VALORES_INICIALES[nodo.valor]
            if variable.hijos:
                expresion = variable.hijos[0]
                valor = self.expresion(expresion)
                valor = self.convertir(valor, expresion.tipo, nodo.valor)
            self.emitir('=', valor, None, nombre)

    def traducir_SentenciaExpresion(self, nodo):
        expresion = nodo.hijos[0]
        if expresion.clase_nodo == 'Llamada':
            self.traducir_llamada(expresion, False)
        else:
            self.expresion(expresion)

    def traducir_SentenciaVacia(self, nodo):
        pass

    def traducir_Bloque(self, nodo):
        self.ambitos.append({})
        for hijo in nodo.hijos:
            self.traducir_sentencia(hijo)
        self.ambitos.pop()

    def traducir_If(self, nodo):
        condicion = self.expresion(nodo.hijos[0].hijos[0])
        falso = self.nueva_etiqueta()
        self.emitir('if_false', condicion, None, falso)
        self.traducir_sentencia(nodo.hijos[1].hijos[0])
        if len(nodo.hijos) == 3:
            fin = self.nueva_etiqueta()
            self.emitir('goto', None, None, fin)
            self.emitir('label', None, None, falso)
            self.traducir_sentencia(nodo.hijos[2].hijos[0])
            self.emitir('label', None, None, fin)
        else:
            self.emitir('label', None, None, falso)

    def traducir_While(self, nodo):
        inicio_ciclo = self.nueva_etiqueta()
        fin_ciclo = self.nueva_etiqueta()
        self.emitir('label', None, None, inicio_ciclo)
        condicion = self.expresion(nodo.hijos[0].hijos[0])
        self.emitir('if_false', condicion, None, fin_ciclo)
        self.traducir_sentencia(nodo.hijos[1])
        self.emitir('goto', None, None, inicio_ciclo)
        self.emitir('label', None, None, fin_ciclo)

    def traducir_For(self, nodo):
        self.ambitos.append({})
        condicion = None
        paso = None
        for hijo in nodo.hijos[:-1]:
            if hijo.clase_nodo == 'Inicio':
                inicio = hijo.hijos[0]
                if inicio.clase_nodo == 'Declaracion':
                    self.traducir_sentencia(inicio)
                else:
                    self.expresion(inicio)
            elif hijo.clase_nodo == 'Condicion':
                condicion = hijo.hijos[0]
            elif hijo.clase_nodo == 'Paso':
                paso = hijo.hijos[0]
        inicio = self.nueva_etiqueta()
        fin = self.nueva_etiqueta()
        self.emitir('label', None, None, inicio)
        if condicion is not None:
            valor = self.expresion(condicion)
            self.emitir('if_false', valor, None, fin)
        self.traducir_sentencia(nodo.hijos[-1])
        if paso is not None:
            self.expresion(paso)
        self.emitir('goto', None, None, inicio)
        self.emitir('label', None, None, fin)
        self.ambitos.pop()

    def traducir_Return(self, nodo):
        valor = None
        if nodo.hijos:
            expresion = nodo.hijos[0]
            valor = self.expresion(expresion)
            valor = self.convertir(valor, expresion.tipo, self.tipo_retorno_actual)
        self.emitir('return', valor)

    def plegar_constante(self, nodo):
        """Evalua expresiones enteras puras; None indica que no se optimizan."""
        if nodo.tipo != 'int':
            return None
        clase = nodo.clase_nodo
        if clase == 'Entero':
            valor = int(nodo.valor.lstrip('0') or '0')
            return valor if valor <= 2147483647 else None
        if clase == 'OpUnaria':
            hijo = nodo.hijos[0]
            if nodo.valor == '-' and hijo.clase_nodo == 'Entero' and hijo.valor.lstrip('0') == '2147483648':
                return -2147483648
            valor = self.plegar_constante(hijo)
            if valor is None:
                return None
            if nodo.valor == '-':
                resultado = -valor
            elif nodo.valor == '!':
                resultado = int(valor == 0)
            else:
                return None
        elif clase == 'OpBinaria':
            # Division y modulo conservan su evaluacion en MIPS.
            if nodo.valor not in ('+', '-', '*', '<', '>', '<=', '>=', '==', '!='):
                return None
            a = self.plegar_constante(nodo.hijos[0])
            b = self.plegar_constante(nodo.hijos[1])
            if a is None or b is None:
                return None
            operaciones = {
                '+': lambda: a + b, '-': lambda: a - b,
                '*': lambda: a * b, '<': lambda: int(a < b),
                '>': lambda: int(a > b), '<=': lambda: int(a <= b),
                '>=': lambda: int(a >= b), '==': lambda: int(a == b),
                '!=': lambda: int(a != b)
            }
            resultado = operaciones[nodo.valor]()
        else:
            return None
        return resultado if -2147483648 <= resultado <= 2147483647 else None

    def expresion(self, nodo):
        constante = self.plegar_constante(nodo)
        if constante is not None:
            return str(constante)
        if nodo.clase_nodo == 'Entero':
            return nodo.valor.lstrip('0') or '0'
        if nodo.clase_nodo in ('Flotante', 'Cadena'):
            return nodo.valor
        if nodo.clase_nodo == 'Identificador':
            return self.resolver(nodo.valor)
        if nodo.clase_nodo == 'Asignacion':
            valor = self.expresion(nodo.hijos[0])
            valor = self.convertir(valor, nodo.hijos[0].tipo, nodo.tipo)
            nombre = self.resolver(nodo.valor)
            self.emitir('=', valor, None, nombre)
            return nombre
        if nodo.clase_nodo == 'OpUnaria':
            hijo = nodo.hijos[0]
            if nodo.valor == '-' and hijo.clase_nodo == 'Entero' and hijo.valor.lstrip('0') == '2147483648':
                return '-2147483648'
            valor = self.expresion(nodo.hijos[0])
            temporal = self.nuevo_temporal(nodo.tipo)
            self.emitir('not' if nodo.valor == '!' else 'neg', valor, None, temporal)
            return temporal
        if nodo.clase_nodo == 'OpBinaria':
            return self.operacion_binaria(nodo)
        if nodo.clase_nodo == 'Llamada':
            return self.traducir_llamada(nodo, True)
        raise ValueError('Expresion no soportada: ' + nodo.clase_nodo)

    def traducir_llamada(self, nodo, guardar_resultado):
        argumentos = []
        parametros = []
        if nodo.valor != 'imprimir':
            parametros = self.funciones[nodo.valor].hijos[0].hijos
        for i, hijo in enumerate(nodo.hijos):
            valor = self.expresion(hijo)
            tipo = hijo.tipo
            if parametros:
                tipo, nombre = parametros[i].valor.split()
                valor = self.convertir(valor, hijo.tipo, tipo)
            for siguiente in nodo.hijos[i + 1:]:
                if self.tiene_efecto(siguiente):
                    valor = self.conservar_valor(valor, tipo)
                    break
            argumentos.append(valor)
        for valor in argumentos:
            self.emitir('param', valor)
        resultado = None
        if guardar_resultado and nodo.tipo != 'void':
            resultado = self.nuevo_temporal(nodo.tipo)
        self.emitir('call', nodo.valor, str(len(argumentos)), resultado)
        return resultado

    def tiene_efecto(self, nodo):
        if nodo.clase_nodo in ('Asignacion', 'Llamada'):
            return True
        for hijo in nodo.hijos:
            if self.tiene_efecto(hijo):
                return True
        return False

    def conservar_valor(self, valor, tipo):
        # Los literales y temporales ya conservan su valor.
        if valor[0].isdigit() or valor[0] == '"' or (valor.startswith('-') and valor[1:].isdigit()):
            return valor
        if valor.startswith('t') and valor[1:].isdigit():
            return valor
        temporal = self.nuevo_temporal(tipo)
        self.emitir('=', valor, None, temporal)
        return temporal

    def operacion_binaria(self, nodo):
        izquierdo = nodo.hijos[0]
        derecho = nodo.hijos[1]
        operando_izquierdo = self.expresion(izquierdo)
        if self.tiene_efecto(derecho):
            operando_izquierdo = self.conservar_valor(operando_izquierdo, izquierdo.tipo)
        operando_derecho = self.expresion(derecho)
        if izquierdo.tipo == 'float' or derecho.tipo == 'float':
            operando_izquierdo = self.convertir(operando_izquierdo, izquierdo.tipo, 'float')
            operando_derecho = self.convertir(operando_derecho, derecho.tipo, 'float')
        temporal = self.nuevo_temporal(nodo.tipo)
        self.emitir(nodo.valor, operando_izquierdo, operando_derecho, temporal)
        return temporal


def formatear_codigo(codigo):
    lineas = []
    dentro_funcion = False
    for i, cuadruplo in enumerate(codigo):
        if cuadruplo.operador == 'func':
            dentro_funcion = True
        sangria = ""
        if dentro_funcion and cuadruplo.operador not in ('func', 'end_func', 'label'):
            sangria = "    "
        lineas.append(f"{i:>4}: {sangria}{cuadruplo}")
        if cuadruplo.operador == 'end_func':
            dentro_funcion = False
    return "\n".join(lineas)


def formatear_cuadruplos(codigo):
    filas = [['#', 'op', 'arg1', 'arg2', 'resultado']]
    for i, cuadruplo in enumerate(codigo):
        filas.append([str(i), cuadruplo.operador, cuadruplo.argumento1 or '', cuadruplo.argumento2 or '', cuadruplo.resultado or ''])
    anchos = [0, 0, 0, 0, 0]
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
