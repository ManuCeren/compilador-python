.data
.align 3
g_i: .space 8
.align 3
g_j: .space 8
.align 3
g_resto: .space 8
.align 3
g_negacion: .space 8
.align 2
__depth: .word 0
__err_div_msg: .asciiz "[ERROR DE EJECUCION] Division entre cero"
__err_stack_msg: .asciiz "[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas"

.text
.globl main
main:
    li $t0, -8
    and $sp, $sp, $t0          # alinea la pila a 8 bytes (para los double)
    move $fp, $sp
    addi $sp, $sp, -64   # temporales del codigo global
    # i = 0
    li $t0, 0
    la $t9, g_i
    sw $t0, 0($t9)
    # i = 0
    li $t0, 0
    la $t9, g_i
    sw $t0, 0($t9)
    # L1:
L1:
    # t1 = i < 3
    la $t9, g_i
    lw $t0, 0($t9)
    li $t1, 3
    slt $t0, $t0, $t1
    sw $t0, -8($fp)
    # if_false t1 goto L2
    lw $t0, -8($fp)
    beq $t0, $zero, L2
    # param i
    addi $sp, $sp, -8
    la $t9, g_i
    lw $t0, 0($t9)
    sw $t0, 0($sp)
    # call imprimir, 1
    lw $a0, 0($sp)
    li $v0, 1                  # print_int
    syscall
    li $a0, 10
    li $v0, 11                 # salto de linea
    syscall
    addi $sp, $sp, 8           # saca los argumentos
    # t2 = i + 1
    la $t9, g_i
    lw $t0, 0($t9)
    li $t1, 1
    add $t0, $t0, $t1
    sw $t0, -16($fp)
    # i = t2
    lw $t0, -16($fp)
    la $t9, g_i
    sw $t0, 0($t9)
    # goto L1
    j L1
    # L2:
L2:
    # j = 0
    li $t0, 0
    la $t9, g_j
    sw $t0, 0($t9)
    # L3:
L3:
    # t3 = j < 2
    la $t9, g_j
    lw $t0, 0($t9)
    li $t1, 2
    slt $t0, $t0, $t1
    sw $t0, -24($fp)
    # if_false t3 goto L4
    lw $t0, -24($fp)
    beq $t0, $zero, L4
    # param j
    addi $sp, $sp, -8
    la $t9, g_j
    lw $t0, 0($t9)
    sw $t0, 0($sp)
    # call imprimir, 1
    lw $a0, 0($sp)
    li $v0, 1                  # print_int
    syscall
    li $a0, 10
    li $v0, 11                 # salto de linea
    syscall
    addi $sp, $sp, 8           # saca los argumentos
    # t4 = j + 1
    la $t9, g_j
    lw $t0, 0($t9)
    li $t1, 1
    add $t0, $t0, $t1
    sw $t0, -32($fp)
    # j = t4
    lw $t0, -32($fp)
    la $t9, g_j
    sw $t0, 0($t9)
    # goto L3
    j L3
    # L4:
L4:
    # L5:
L5:
    # t5 = i < 5
    la $t9, g_i
    lw $t0, 0($t9)
    li $t1, 5
    slt $t0, $t0, $t1
    sw $t0, -40($fp)
    # if_false t5 goto L6
    lw $t0, -40($fp)
    beq $t0, $zero, L6
    # t6 = i + 1
    la $t9, g_i
    lw $t0, 0($t9)
    li $t1, 1
    add $t0, $t0, $t1
    sw $t0, -48($fp)
    # i = t6
    lw $t0, -48($fp)
    la $t9, g_i
    sw $t0, 0($t9)
    # goto L5
    j L5
    # L6:
L6:
    # L7:
L7:
    # goto L7
    j L7
    # L8:
L8:
    # t7 = 5 % 2
    li $t0, 5
    li $t1, 2
    beq $t1, $zero, __err_div
    div $t0, $t1
    mfhi $t0
    sw $t0, -56($fp)
    # resto = t7
    lw $t0, -56($fp)
    la $t9, g_resto
    sw $t0, 0($t9)
    # t8 = !0
    li $t0, 0
    seq $t0, $t0, $zero
    sw $t0, -64($fp)
    # negacion = t8
    lw $t0, -64($fp)
    la $t9, g_negacion
    sw $t0, 0($t9)
    # halt
    li $v0, 10
    syscall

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
    syscall
