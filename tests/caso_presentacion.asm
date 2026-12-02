.data
.align 2
__depth: .word 0
__err_div_msg: .asciiz "[ERROR DE EJECUCION] Division entre cero"
__err_stack_msg: .asciiz "[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas"
__noret_factorial: .asciiz "[ERROR DE EJECUCION] La funcion 'factorial' termino sin retornar un valor"

.text
.globl main
main:
    li $t0, -8
    and $sp, $sp, $t0          # alinea la pila a 8 bytes (para los double)
    move $fp, $sp
    # call main, 0
    jal f_main
    # halt
    li $v0, 10
    syscall
    # func factorial(numero):
f_factorial:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    addi $sp, $sp, -40
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # t1 = numero <= 1
    lw $t0, 16($fp)
    li $t1, 1
    sle $t0, $t0, $t1
    sw $t0, -8($fp)
    # if_false t1 goto L1
    lw $t0, -8($fp)
    beq $t0, $zero, L1
    # return 1
    li $v0, 1
    j f_factorial_ret
    # L1:
L1:
    # t2 = numero
    lw $t0, 16($fp)
    sw $t0, -16($fp)
    # t3 = numero - 1
    lw $t0, 16($fp)
    li $t1, 1
    sub $t0, $t0, $t1
    sw $t0, -24($fp)
    # param t3
    addi $sp, $sp, -8
    lw $t0, -24($fp)
    sw $t0, 0($sp)
    # t4 = call factorial, 1
    jal f_factorial
    addi $sp, $sp, 8           # saca los argumentos
    sw $v0, -32($fp)
    # t5 = t2 * t4
    lw $t0, -16($fp)
    lw $t1, -32($fp)
    mul $t0, $t0, $t1
    sw $t0, -40($fp)
    # return t5
    lw $v0, -40($fp)
    j f_factorial_ret
    # end_func
    la $a0, __noret_factorial
    j __error
f_factorial_ret:
    lw $t0, __depth
    addi $t0, $t0, -1
    sw $t0, __depth
    move $sp, $fp
    lw $fp, 0($sp)
    lw $ra, 8($sp)
    addi $sp, $sp, 16
    jr $ra
    # func main():
f_main:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    addi $sp, $sp, -96
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # resultado = 0
    li $t0, 0
    sw $t0, -8($fp)
    # i = 0
    li $t0, 0
    sw $t0, -16($fp)
    # i = 1
    li $t0, 1
    sw $t0, -16($fp)
    # L2:
L2:
    # t6 = i <= 3
    lw $t0, -16($fp)
    li $t1, 3
    sle $t0, $t0, $t1
    sw $t0, -24($fp)
    # if_false t6 goto L3
    lw $t0, -24($fp)
    beq $t0, $zero, L3
    # t7 = resultado
    lw $t0, -8($fp)
    sw $t0, -32($fp)
    # param i
    addi $sp, $sp, -8
    lw $t0, -16($fp)
    sw $t0, 0($sp)
    # t8 = call factorial, 1
    jal f_factorial
    addi $sp, $sp, 8           # saca los argumentos
    sw $v0, -40($fp)
    # t9 = t7 + t8
    lw $t0, -32($fp)
    lw $t1, -40($fp)
    add $t0, $t0, $t1
    sw $t0, -48($fp)
    # resultado = t9
    lw $t0, -48($fp)
    sw $t0, -8($fp)
    # t10 = i + 1
    lw $t0, -16($fp)
    li $t1, 1
    add $t0, $t0, $t1
    sw $t0, -56($fp)
    # i = t10
    lw $t0, -56($fp)
    sw $t0, -16($fp)
    # goto L2
    j L2
    # L3:
L3:
    # L4:
L4:
    # t11 = i <= 4
    lw $t0, -16($fp)
    li $t1, 4
    sle $t0, $t0, $t1
    sw $t0, -64($fp)
    # if_false t11 goto L5
    lw $t0, -64($fp)
    beq $t0, $zero, L5
    # t12 = resultado
    lw $t0, -8($fp)
    sw $t0, -72($fp)
    # param i
    addi $sp, $sp, -8
    lw $t0, -16($fp)
    sw $t0, 0($sp)
    # t13 = call factorial, 1
    jal f_factorial
    addi $sp, $sp, 8           # saca los argumentos
    sw $v0, -80($fp)
    # t14 = t12 + t13
    lw $t0, -72($fp)
    lw $t1, -80($fp)
    add $t0, $t0, $t1
    sw $t0, -88($fp)
    # resultado = t14
    lw $t0, -88($fp)
    sw $t0, -8($fp)
    # t15 = i + 1
    lw $t0, -16($fp)
    li $t1, 1
    add $t0, $t0, $t1
    sw $t0, -96($fp)
    # i = t15
    lw $t0, -96($fp)
    sw $t0, -16($fp)
    # goto L4
    j L4
    # L5:
L5:
    # param resultado
    addi $sp, $sp, -8
    lw $t0, -8($fp)
    sw $t0, 0($sp)
    # call imprimir, 1
    lw $a0, 0($sp)
    li $v0, 1                  # print_int
    syscall
    li $a0, 10
    li $v0, 11                 # salto de linea
    syscall
    addi $sp, $sp, 8           # saca los argumentos
    # end_func
f_main_ret:
    lw $t0, __depth
    addi $t0, $t0, -1
    sw $t0, __depth
    move $sp, $fp
    lw $fp, 0($sp)
    lw $ra, 8($sp)
    addi $sp, $sp, 16
    jr $ra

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
