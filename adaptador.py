"""Puente: AST de sintactico.py (ASTNode) -> NodoAST que esperan semantico/intermedio/mips."""
class NodoAST:
    def __init__(self, clase_nodo, valor=None, hijos=None, linea=0, columna=0):
        self.tipo=None; self.clase_nodo=clase_nodo; self.valor=valor
        self.hijos=hijos or []; self.linea=linea; self.columna=columna
    def mostrar_arbol(self, prefijo="", es_ultimo=True, es_raiz=True):
        et=self.clase_nodo+(f": {self.valor}" if self.valor is not None else "")+(f" [{self.tipo}]" if self.tipo else "")
        if es_raiz: l=[et]; p=""
        else: l=[prefijo+("└── " if es_ultimo else "├── ")+et]; p=prefijo+("    " if es_ultimo else "│   ")
        for i,h in enumerate(self.hijos): l.append(h.mostrar_arbol(p,i==len(self.hijos)-1,False))
        return "\n".join(l)

def convertir(n):
    if n.kind=='Parametro':   # A: value=tipo, hijo Identificador  ->  B: value="tipo nombre"
        return NodoAST('Parametro', f"{n.value} {n.children[0].value}", [], n.line, n.column)
    h=[convertir(c) for c in n.children]
    if n.kind=='Asignacion':  # A la emite como sentencia; B espera SentenciaExpresion(Asignacion)
        pass
    return NodoAST(n.kind, n.value, h, n.line, n.column)

def envolver_asignaciones(n, es_sentencia_ctx=True):
    # Asignacion directa bajo Programa/Bloque/Entonces/SiNo/While/For-cuerpo -> SentenciaExpresion
    cuerpo_ctx={'Programa','Bloque','Entonces','SiNo'}
    nuevos=[]
    for i,c in enumerate(n.hijos):
        envolver_asignaciones(c)
        es_cuerpo = (n.clase_nodo in cuerpo_ctx) or (n.clase_nodo in ('While','For') and i==len(n.hijos)-1)
        if c.clase_nodo=='Asignacion' and es_cuerpo:
            c=NodoAST('SentenciaExpresion',None,[c],c.linea,c.columna)
        nuevos.append(c)
    n.hijos=nuevos
    return n

def adaptar_ast(ast): return envolver_asignaciones(convertir(ast))
