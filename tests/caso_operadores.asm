.data
.align 2
__depth: .word 0
__err_div_msg: .asciiz "[ERROR DE EJECUCION] Division entre cero"
__err_stack_msg: .asciiz "[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas"
.align 3
dbl1: .double 0.0
.align 3
dbl2: .double 2.5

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
    # func main():
f_main:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    addi $sp, $sp, -152
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # t1 = 5 % 2
    li $t0, 5
    li $t1, 2
    beq $t1, $zero, __err_div
    div $t0, $t1
    mfhi $t0
    sw $t0, -8($fp)
    # param t1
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
    # t2 = 10 % 3
    li $t0, 10
    li $t1, 3
    beq $t1, $zero, __err_div
    div $t0, $t1
    mfhi $t0
    sw $t0, -16($fp)
    # param t2
    addi $sp, $sp, -8
    lw $t0, -16($fp)
    sw $t0, 0($sp)
    # call imprimir, 1
    lw $a0, 0($sp)
    li $v0, 1                  # print_int
    syscall
    li $a0, 10
    li $v0, 11                 # salto de linea
    syscall
    addi $sp, $sp, 8           # saca los argumentos
    # t3 = 8 % 4
    li $t0, 8
    li $t1, 4
    beq $t1, $zero, __err_div
    div $t0, $t1
    mfhi $t0
    sw $t0, -24($fp)
    # param t3
    addi $sp, $sp, -8
    lw $t0, -24($fp)
    sw $t0, 0($sp)
    # call imprimir, 1
    lw $a0, 0($sp)
    li $v0, 1                  # print_int
    syscall
    li $a0, 10
    li $v0, 11                 # salto de linea
    syscall
    addi $sp, $sp, 8           # saca los argumentos
    # t4 = !0
    li $t0, 0
    seq $t0, $t0, $zero
    sw $t0, -32($fp)
    # param t4
    addi $sp, $sp, -8
    lw $t0, -32($fp)
    sw $t0, 0($sp)
    # call imprimir, 1
    lw $a0, 0($sp)
    li $v0, 1                  # print_int
    syscall
    li $a0, 10
    li $v0, 11                 # salto de linea
    syscall
    addi $sp, $sp, 8           # saca los argumentos
    # t5 = !1
    li $t0, 1
    seq $t0, $t0, $zero
    sw $t0, -40($fp)
    # param t5
    addi $sp, $sp, -8
    lw $t0, -40($fp)
    sw $t0, 0($sp)
    # call imprimir, 1
    lw $a0, 0($sp)
    li $v0, 1                  # print_int
    syscall
    li $a0, 10
    li $v0, 11                 # salto de linea
    syscall
    addi $sp, $sp, 8           # saca los argumentos
    # t6 = !5
    li $t0, 5
    seq $t0, $t0, $zero
    sw $t0, -48($fp)
    # param t6
    addi $sp, $sp, -8
    lw $t0, -48($fp)
    sw $t0, 0($sp)
    # call imprimir, 1
    lw $a0, 0($sp)
    li $v0, 1                  # print_int
    syscall
    li $a0, 10
    li $v0, 11                 # salto de linea
    syscall
    addi $sp, $sp, 8           # saca los argumentos
    # t7 = !5
    li $t0, 5
    seq $t0, $t0, $zero
    sw $t0, -56($fp)
    # t8 = !t7
    lw $t0, -56($fp)
    seq $t0, $t0, $zero
    sw $t0, -64($fp)
    # param t8
    addi $sp, $sp, -8
    lw $t0, -64($fp)
    sw $t0, 0($sp)
    # call imprimir, 1
    lw $a0, 0($sp)
    li $v0, 1                  # print_int
    syscall
    li $a0, 10
    li $v0, 11                 # salto de linea
    syscall
    addi $sp, $sp, 8           # saca los argumentos
    # t9 = !0.0
    la $t9, dbl1
    l.d $f0, 0($t9)
    la $t9, dbl1
    l.d $f2, 0($t9)
    c.eq.d $f0, $f2
    li $t0, 0
    bc1f __not_fin1
    li $t0, 1
__not_fin1:
    sw $t0, -72($fp)
    # param t9
    addi $sp, $sp, -8
    lw $t0, -72($fp)
    sw $t0, 0($sp)
    # call imprimir, 1
    lw $a0, 0($sp)
    li $v0, 1                  # print_int
    syscall
    li $a0, 10
    li $v0, 11                 # salto de linea
    syscall
    addi $sp, $sp, 8           # saca los argumentos
    # t10 = !2.5
    la $t9, dbl2
    l.d $f0, 0($t9)
    la $t9, dbl1
    l.d $f2, 0($t9)
    c.eq.d $f0, $f2
    li $t0, 0
    bc1f __not_fin2
    li $t0, 1
__not_fin2:
    sw $t0, -80($fp)
    # param t10
    addi $sp, $sp, -8
    lw $t0, -80($fp)
    sw $t0, 0($sp)
    # call imprimir, 1
    lw $a0, 0($sp)
    li $v0, 1                  # print_int
    syscall
    li $a0, 10
    li $v0, 11                 # salto de linea
    syscall
    addi $sp, $sp, 8           # saca los argumentos
    # t11 = -5
    li $t0, 5
    neg $t0, $t0
    sw $t0, -88($fp)
    # t12 = t11 % 2
    lw $t0, -88($fp)
    li $t1, 2
    beq $t1, $zero, __err_div
    div $t0, $t1
    mfhi $t0
    sw $t0, -96($fp)
    # param t12
    addi $sp, $sp, -8
    lw $t0, -96($fp)
    sw $t0, 0($sp)
    # call imprimir, 1
    lw $a0, 0($sp)
    li $v0, 1                  # print_int
    syscall
    li $a0, 10
    li $v0, 11                 # salto de linea
    syscall
    addi $sp, $sp, 8           # saca los argumentos
    # t13 = -2
    li $t0, 2
    neg $t0, $t0
    sw $t0, -104($fp)
    # t14 = 5 % t13
    li $t0, 5
    lw $t1, -104($fp)
    beq $t1, $zero, __err_div
    div $t0, $t1
    mfhi $t0
    sw $t0, -112($fp)
    # param t14
    addi $sp, $sp, -8
    lw $t0, -112($fp)
    sw $t0, 0($sp)
    # call imprimir, 1
    lw $a0, 0($sp)
    li $v0, 1                  # print_int
    syscall
    li $a0, 10
    li $v0, 11                 # salto de linea
    syscall
    addi $sp, $sp, 8           # saca los argumentos
    # t15 = 7 % 4
    li $t0, 7
    li $t1, 4
    beq $t1, $zero, __err_div
    div $t0, $t1
    mfhi $t0
    sw $t0, -120($fp)
    # t16 = 2 + t15
    li $t0, 2
    lw $t1, -120($fp)
    add $t0, $t0, $t1
    sw $t0, -128($fp)
    # param t16
    addi $sp, $sp, -8
    lw $t0, -128($fp)
    sw $t0, 0($sp)
    # call imprimir, 1
    lw $a0, 0($sp)
    li $v0, 1                  # print_int
    syscall
    li $a0, 10
    li $v0, 11                 # salto de linea
    syscall
    addi $sp, $sp, 8           # saca los argumentos
    # t17 = 3 != 3
    li $t0, 3
    li $t1, 3
    sne $t0, $t0, $t1
    sw $t0, -136($fp)
    # t18 = !t17
    lw $t0, -136($fp)
    seq $t0, $t0, $zero
    sw $t0, -144($fp)
    # param t18
    addi $sp, $sp, -8
    lw $t0, -144($fp)
    sw $t0, 0($sp)
    # call imprimir, 1
    lw $a0, 0($sp)
    li $v0, 1                  # print_int
    syscall
    li $a0, 10
    li $v0, 11                 # salto de linea
    syscall
    addi $sp, $sp, 8           # saca los argumentos
    # t19 = -3
    li $t0, 3
    neg $t0, $t0
    sw $t0, -152($fp)
    # param t19
    addi $sp, $sp, -8
    lw $t0, -152($fp)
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
