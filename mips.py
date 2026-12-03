"""
MÓDULO: mips.py
PROYECTO FINAL: COMPILADORES - FASE 4 (PARTE B)
(Plantilla)

Generador de Código Objeto: traduce los cuádruplos de la Fase 4 a ensamblador
MIPS32 que se ejecuta en el simulador MARS.

Decisiones de diseño (ver el enunciado):
  - Todas las variables y temporales viven en memoria; cada cuádruplo carga sus
    operandos en registros, opera y guarda el resultado (sin asignación de registros).
  - Cada valor ocupa 8 bytes: los int y las direcciones de string usan la
    primera palabra; los float se manejan como double (registros $f).
  - Globales en .data con etiqueta g_<nombre>. Locales, parámetros y
    temporales en el registro de activación, direccionados desde $fp.
"""



ERRORES_EJECUCION = {
    '__err_div': "[ERROR DE EJECUCION] Division entre cero",
    '__err_stack': "[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas",
}
PROFUNDIDAD_MAXIMA = 1000


def es_literal(operador):
    return operador[0] == '"' or operador[0].isdigit() or (operador.startswith('-') and operador[1:].isdigit())


def tipo_literal(operador):
    if operador[0] == '"':
        return 'string'
    if '.' in operador:
        return 'float'
    return 'int'


class GeneradorMips:

    def __init__(self, codigo, tipos, tipos_retorno):
        self.codigo = codigo
        self.tipos = tipos
        self.tipos_retorno = tipos_retorno
        self.globales = {}
        for nombre, tipo in tipos[''].items():
            if not self.es_temporal(nombre):
                self.globales[nombre] = tipo
        self.datos = []
        self.texto = []
        self.cadenas = {}      
        self.decimales = {}     
        self.funcion_actual = ''                          
        self.ubicaciones = {}         
        self.pendientes = []           
        self.contador = 0

    @staticmethod
    def es_temporal(nombre):
        return nombre[0] == 't' and nombre[1:].isdigit()

    def emitir(self, linea):
        self.texto.append("    " + linea)

    def etiqueta(self, nombre):
        self.texto.append(f"{nombre}:")

    def etiqueta_unica(self, prefijo):
        self.contador += 1
        return f"{prefijo}{self.contador}"


    def tipo_de(self, operador):
        if es_literal(operador):
            return tipo_literal(operador)
        if operador in self.tipos[self.funcion_actual]:
            return self.tipos[self.funcion_actual][operador]
        return self.tipos[''][operador]


    def direccion(self, nombre):
        """Direccion de memoria de una variable o temporal."""
        if nombre in self.ubicaciones:
            return f"{self.ubicaciones[nombre]}($fp)"
        self.emitir(f"la $t9, g_{nombre}")
        return "0($t9)"


    def etiqueta_cadena(self, literal):
        if literal not in self.cadenas:
            self.cadenas[literal] = f"str{len(self.cadenas) + 1}"
            self.datos.append(f"{self.cadenas[literal]}: .asciiz {literal}")
        return self.cadenas[literal]

    def etiqueta_decimal(self, literal):
        if literal not in self.decimales:
            self.decimales[literal] = f"dbl{len(self.decimales) + 1}"
            self.datos += [".align 3", f"{self.decimales[literal]}: .double {literal}"]
        return self.decimales[literal]

    def cargar_entero(self, operador, registro):
        if operador[0] == '"':
            self.emitir(f"la {registro}, {self.etiqueta_cadena(operador)}")
        elif es_literal(operador):
            valor = int(operador)
            if not -2147483648 <= valor <= 2147483647:
                raise ValueError('Entero fuera del rango de MIPS32: ' + operador)
            self.emitir(f"li {registro}, {valor}")
        else:
            self.emitir(f"lw {registro}, {self.direccion(operador)}")

    def cargar_decimal(self, operador, registro_decimal):
        if es_literal(operador):
            self.emitir(f"la $t9, {self.etiqueta_decimal(operador)}")
            self.emitir(f"l.d {registro_decimal}, 0($t9)")
        else:
            self.emitir(f"l.d {registro_decimal}, {self.direccion(operador)}")


    def guardar_entero(self, registro, nombre):
        self.emitir(f"sw {registro}, {self.direccion(nombre)}")


    def guardar_decimal(self, registro_decimal, nombre):
        self.emitir(f"s.d {registro_decimal}, {self.direccion(nombre)}")

    # ---------- estructura del programa ----------
    def generar(self):
        for nombre in self.globales:
            self.datos += [".align 3", f"g_{nombre}: .space 8"]
        self.datos += [".align 2", "__depth: .word 0"]
        for etiqueta_error, mensaje in ERRORES_EJECUCION.items():
            self.datos.append(f"{etiqueta_error}_msg: .asciiz \"{mensaje}\"")

        self.texto += [".text", ".globl main", "main:"]
        self.emitir("li $t0, -8")
        self.emitir("and $sp, $sp, $t0          # alinea la pila a 8 bytes (para los double)")
        self.emitir("move $fp, $sp")
        segmentos = self.separar_segmentos()
        for nombre, cuadruplos in segmentos:
            self.traducir_segmento(nombre, cuadruplos)
        self.rutinas_ejecucion()
        self.texto = self.optimizar_mirilla(self.texto)
        return "\n".join([".data"] + self.datos + [""] + self.texto) + "\n"


    @staticmethod
    def optimizar_mirilla(lineas):
        """Elimina recargas locales redundantes sin cruzar etiquetas ni saltos."""
        resultado = []
        anterior = None
        for linea in lineas:
            instruccion = linea.split('#', 1)[0].strip()
            if not instruccion:
                resultado.append(linea)
                continue
            partes = instruccion.replace(',', ' ').split()
            if len(partes) == 3 and partes[0] in ('lw', 'l.d'):
                almacen = 'sw' if partes[0] == 'lw' else 's.d'
                direccion = partes[2]
                # Solo posiciones locales del marco, nunca memoria global o MMIO.
                if (direccion.endswith('($fp)') and
                        direccion[:-5].lstrip('-').isdigit() and
                        anterior == [almacen, partes[1], direccion]):
                    continue
            resultado.append(linea)
            anterior = partes
        return resultado

    def separar_segmentos(self):
        """Separa el codigo global de cada funcion."""
        segmentos = []
        actual = []
        nombre = ''
        for cuadruplo in self.codigo:
            if cuadruplo.operador == 'func':
                if actual:
                    segmentos.append((nombre, actual))
                actual = []
                nombre = cuadruplo.argumento1
            actual.append(cuadruplo)
        if actual:
            segmentos.append((nombre, actual))
        return segmentos

    def traducir_segmento(self, nombre, cuadruplos):
        self.funcion_actual = nombre
        self.ubicaciones = {}
        # Los globales van en .data; solo sus temporales van en la pila.
        nombres_locales = []
        for variable in self.tipos[nombre]:
            if nombre or self.es_temporal(variable):
                nombres_locales.append(variable)
        parametros = []
        if nombre and cuadruplos[0].argumento2:
            parametros = cuadruplos[0].argumento2.split(", ")
        cantidad = len(parametros)
        for indice, parametro in enumerate(parametros):
            self.ubicaciones[parametro] = 16 + 8 * (cantidad - 1 - indice)        # los pushea el llamador
        locales = []
        for variable in nombres_locales:
            if variable not in self.ubicaciones:
                locales.append(variable)
        for i, variable_local in enumerate(locales):
            self.ubicaciones[variable_local] = -8 * (i + 1)
        tamano_marco = 8 * len(locales)

        if not nombre and tamano_marco:
            self.emitir(f"addi $sp, $sp, -{tamano_marco}   # temporales del codigo global")
        for cuadruplo in cuadruplos:
            self.texto.append(f"    # {cuadruplo}")
            if cuadruplo.operador == 'func':
                self.prologo(cuadruplo.argumento1, tamano_marco)
            elif cuadruplo.operador == 'end_func':
                self.epilogo(nombre)
            else:
                self.traducir(cuadruplo)

    def prologo(self, nombre, tamano_marco):
        self.etiqueta(f"f_{nombre}")
        self.emitir("addi $sp, $sp, -16")
        self.emitir("sw $ra, 8($sp)")
        self.emitir("sw $fp, 0($sp)")
        self.emitir("move $fp, $sp")
        if tamano_marco:
            self.emitir(f"addi $sp, $sp, -{tamano_marco}")
        self.emitir("lw $t0, __depth")
        self.emitir("addi $t0, $t0, 1")
        self.emitir("sw $t0, __depth")
        self.emitir(f"li $t1, {PROFUNDIDAD_MAXIMA}")
        self.emitir("bgt $t0, $t1, __err_stack")


    def etiqueta_retorno(self, nombre):
        # Evitar una colision si otra funcion se llama nombre_ret.
        if nombre + '_ret' in self.tipos_retorno:
            return f"f_{nombre}.ret"
        return f"f_{nombre}_ret"


    def epilogo(self, nombre):
        if self.tipos_retorno[nombre] != 'void':
            # Llegar aqui significa que no se ejecuto ningun 'return' con valor.
            mensaje = f"[ERROR DE EJECUCION] La funcion '{nombre}' termino sin retornar un valor"
            self.datos.append(f"__noret_{nombre}: .asciiz \"{mensaje}\"")
            self.emitir(f"la $a0, __noret_{nombre}")
            self.emitir("j __error")
        self.etiqueta(self.etiqueta_retorno(nombre))
        self.emitir("lw $t0, __depth")
        self.emitir("addi $t0, $t0, -1")
        self.emitir("sw $t0, __depth")
        self.emitir("move $sp, $fp")
        self.emitir("lw $fp, 0($sp)")
        self.emitir("lw $ra, 8($sp)")
        self.emitir("addi $sp, $sp, 16")
        self.emitir("jr $ra")

    # ---------- traduccion de cada cuadruplo ----------
    # Ya resuelto: copia (=), itof, label, goto, param, call, return y halt.
    def traducir(self, cuadruplo):
        operador = cuadruplo.operador
        if operador == '=':
            if self.tipo_de(cuadruplo.resultado) == 'float':
                self.cargar_decimal(cuadruplo.argumento1, "$f0")
                self.guardar_decimal("$f0", cuadruplo.resultado)
            else:
                self.cargar_entero(cuadruplo.argumento1, "$t0")
                self.guardar_entero("$t0", cuadruplo.resultado)
        elif operador in ('+', '-', '*', '/', '%', '<', '>', '<=', '>=', '==', '!='):
            self.operacion_binaria(cuadruplo)
        elif operador == 'itof':
            self.cargar_entero(cuadruplo.argumento1, "$t0")
            self.emitir("mtc1 $t0, $f0")
            self.emitir("cvt.d.w $f0, $f0")
            self.guardar_decimal("$f0", cuadruplo.resultado)
        elif operador == 'label':
            self.etiqueta(cuadruplo.resultado)
        elif operador == 'goto':
            self.emitir(f"j {cuadruplo.resultado}")
        elif operador == 'param':
            tipo_argumento = self.tipo_de(cuadruplo.argumento1)
            self.emitir("addi $sp, $sp, -8")
            if tipo_argumento == 'float':
                self.cargar_decimal(cuadruplo.argumento1, "$f0")
                self.emitir("s.d $f0, 0($sp)")
            else:
                self.cargar_entero(cuadruplo.argumento1, "$t0")
                self.emitir("sw $t0, 0($sp)")
            self.pendientes.append(tipo_argumento)
        elif operador == 'call':
            self.traducir_llamada(cuadruplo)
        elif operador == 'return':
            if cuadruplo.argumento1 is not None:
                if self.tipo_de(cuadruplo.argumento1) == 'float':
                    self.cargar_decimal(cuadruplo.argumento1, "$f0")
                else:
                    self.cargar_entero(cuadruplo.argumento1, "$v0")
            self.emitir(f"j {self.etiqueta_retorno(self.funcion_actual)}")
        elif operador == 'halt':
            self.emitir("li $v0, 10")
            self.emitir("syscall")
        elif operador == 'neg':
            if self.tipo_de(cuadruplo.argumento1) == 'float':
                self.cargar_decimal(cuadruplo.argumento1, "$f0")
                self.emitir("neg.d $f0, $f0")
                self.guardar_decimal("$f0", cuadruplo.resultado)
            else:
                self.cargar_entero(cuadruplo.argumento1, "$t0")
                self.emitir("neg $t0, $t0")
                self.guardar_entero("$t0", cuadruplo.resultado)
        elif operador == 'not':
            if self.tipo_de(cuadruplo.argumento1) == 'float':
                self.cargar_decimal(cuadruplo.argumento1, "$f0")
                self.cargar_decimal('0.0', "$f2")
                self.emitir("c.eq.d $f0, $f2")
                fin = self.etiqueta_unica('__not_fin')
                self.emitir("li $t0, 0")
                self.emitir(f"bc1f {fin}")
                self.emitir("li $t0, 1")
                self.etiqueta(fin)
            else:
                self.cargar_entero(cuadruplo.argumento1, "$t0")
                self.emitir("seq $t0, $t0, $zero")
            self.guardar_entero("$t0", cuadruplo.resultado)
        elif operador == 'if_false':
            if self.tipo_de(cuadruplo.argumento1) == 'float':
                self.cargar_decimal(cuadruplo.argumento1, "$f0")
                self.cargar_decimal('0.0', "$f2")
                self.emitir("c.eq.d $f0, $f2")
                self.emitir(f"bc1t {cuadruplo.resultado}")
            else:
                self.cargar_entero(cuadruplo.argumento1, "$t0")
                self.emitir(f"beq $t0, $zero, {cuadruplo.resultado}")
        else:
            raise ValueError(f"Operacion no soportada: {operador}")

    def operacion_binaria(self, cuadruplo):
        # Las operaciones con int son las obligatorias del profesor.
        tipo = self.tipo_de(cuadruplo.argumento1)
        if tipo == 'float':
            self.operacion_decimal(cuadruplo)
            return
        if tipo == 'string':
            self.operacion_cadena(cuadruplo)
            return
        instrucciones = {
            '+': 'add', '-': 'sub', '*': 'mul',
            '<': 'slt', '>': 'sgt', '<=': 'sle', '>=': 'sge',
            '==': 'seq', '!=': 'sne'
        }
        self.cargar_entero(cuadruplo.argumento1, "$t0")
        self.cargar_entero(cuadruplo.argumento2, "$t1")
        if cuadruplo.operador in ('/', '%'):
            self.emitir("beq $t1, $zero, __err_div")
            self.emitir("div $t0, $t1")
            self.emitir("mfhi $t0" if cuadruplo.operador == '%' else "mflo $t0")
        else:
            instruccion = instrucciones[cuadruplo.operador]
            self.emitir(f"{instruccion} $t0, $t0, $t1")
        self.guardar_entero("$t0", cuadruplo.resultado)

    def operacion_decimal(self, cuadruplo):
        # Extra: la plantilla ya permite almacenar valores double.
        self.cargar_decimal(cuadruplo.argumento1, "$f0")
        self.cargar_decimal(cuadruplo.argumento2, "$f2")
        instrucciones = {'+': 'add.d', '-': 'sub.d', '*': 'mul.d', '/': 'div.d'}
        if cuadruplo.operador in instrucciones:
            if cuadruplo.operador == '/':
                self.cargar_decimal('0.0', "$f4")
                self.emitir("c.eq.d $f2, $f4")
                self.emitir("bc1t __err_div")
            self.emitir(f"{instrucciones[cuadruplo.operador]} $f0, $f0, $f2")
            self.guardar_decimal("$f0", cuadruplo.resultado)
            return
        if cuadruplo.operador in ('==', '!='):
            self.emitir("c.eq.d $f0, $f2")
        elif cuadruplo.operador == '<':
            self.emitir("c.lt.d $f0, $f2")
        elif cuadruplo.operador == '<=':
            self.emitir("c.le.d $f0, $f2")
        elif cuadruplo.operador == '>':
            self.emitir("c.lt.d $f2, $f0")
        elif cuadruplo.operador == '>=':
            self.emitir("c.le.d $f2, $f0")
        fin = self.etiqueta_unica('__cmp_fin')
        self.emitir("li $t0, 0")
        if cuadruplo.operador == '!=':
            self.emitir(f"bc1t {fin}")
        else:
            self.emitir(f"bc1f {fin}")
        self.emitir("li $t0, 1")
        self.etiqueta(fin)
        self.guardar_entero("$t0", cuadruplo.resultado)

    def operacion_cadena(self, cuadruplo):
        # Extra: reutilizar las dos rutinas que dejo el profesor.
        self.cargar_entero(cuadruplo.argumento1, "$a0")
        self.cargar_entero(cuadruplo.argumento2, "$a1")
        if cuadruplo.operador == '+':
            self.emitir("jal __concat")
        else:
            self.emitir("jal __strequal")
            if cuadruplo.operador == '!=':
                self.emitir("xori $v0, $v0, 1")
        self.guardar_entero("$v0", cuadruplo.resultado)

    def traducir_llamada(self, cuadruplo):
        cantidad = int(cuadruplo.argumento2)
        # Extraer los tipos de los n argumentos sin perder su orden.
        tipos_argumentos = []
        for i in range(cantidad):
            tipos_argumentos.insert(0, self.pendientes.pop())
        if cuadruplo.argumento1 == 'imprimir':
            # Los argumentos ya estan en la pila: el primero en la direccion mas alta.
            for i, tipo_argumento in enumerate(tipos_argumentos):
                desplazamiento = 8 * (cantidad - 1 - i)
                if i:
                    self.emitir("li $a0, 32")
                    self.emitir("li $v0, 11                 # espacio")
                    self.emitir("syscall")
                if tipo_argumento == 'float':
                    self.emitir(f"l.d $f12, {desplazamiento}($sp)")
                    self.emitir("li $v0, 3                  # print_double")
                elif tipo_argumento == 'string':
                    self.emitir(f"lw $a0, {desplazamiento}($sp)")
                    self.emitir("li $v0, 4                  # print_string")
                else:
                    self.emitir(f"lw $a0, {desplazamiento}($sp)")
                    self.emitir("li $v0, 1                  # print_int")
                self.emitir("syscall")
            self.emitir("li $a0, 10")
            self.emitir("li $v0, 11                 # salto de linea")
            self.emitir("syscall")
        else:
            self.emitir(f"jal f_{cuadruplo.argumento1}")
        if cantidad:
            self.emitir(f"addi $sp, $sp, {8 * cantidad}           # saca los argumentos")
        if cuadruplo.resultado:
            if self.tipo_de(cuadruplo.resultado) == 'float':
                self.guardar_decimal("$f0", cuadruplo.resultado)
            else:
                self.guardar_entero("$v0", cuadruplo.resultado)


    def rutinas_ejecucion(self):
        self.texto.append("""
# ======================= RUNTIME =======================
# __concat: $a0 = s1, $a1 = s2  ->  $v0 = nueva cadena s1 + s2 (memoria con sbrk)
__concat:
    move $t4, $a0
    move $t5, $a1
    li $t6, 0
    move $t0, $t4
__cc_len1:
    lb $t1, 0($t0)
    beqz $t1, __cc_len2s
    addi $t6, $t6, 1
    addi $t0, $t0, 1
    j __cc_len1
__cc_len2s:
    move $t0, $t5
__cc_len2:
    lb $t1, 0($t0)
    beqz $t1, __cc_alloc
    addi $t6, $t6, 1
    addi $t0, $t0, 1
    j __cc_len2
__cc_alloc:
    addi $a0, $t6, 1
    li $v0, 9
    syscall
    move $t7, $v0
    move $t0, $v0
__cc_cp1:
    lb $t1, 0($t4)
    beqz $t1, __cc_cp2
    sb $t1, 0($t0)
    addi $t0, $t0, 1
    addi $t4, $t4, 1
    j __cc_cp1
__cc_cp2:
    lb $t1, 0($t5)
    sb $t1, 0($t0)
    beqz $t1, __cc_done
    addi $t0, $t0, 1
    addi $t5, $t5, 1
    j __cc_cp2
__cc_done:
    move $v0, $t7
    jr $ra

# __strequal: $a0, $a1  ->  $v0 = 1 si son iguales, 0 si no
__strequal:
    lb $t0, 0($a0)
    lb $t1, 0($a1)
    bne $t0, $t1, __se_no
    beqz $t0, __se_yes
    addi $a0, $a0, 1
    addi $a1, $a1, 1
    j __strequal
__se_yes:
    li $v0, 1
    jr $ra
__se_no:
    li $v0, 0
    jr $ra

# Errores de ejecucion: imprimen el mensaje y terminan el programa.
__err_div:
    la $a0, __err_div_msg
    j __error
__err_stack:
    la $a0, __err_stack_msg
    j __error
__error:
    li $v0, 4
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    li $v0, 10
    syscall""")
