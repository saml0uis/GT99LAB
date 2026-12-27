; RDI/R13 selected records, RCX/RDX native mixed records. Neither array
; can be walked unless they have the same length and the loop is bounded.
.code
colors PROC
 test rdx,rdx
 jz pass
 cmp rdx,r13
 jne pass
 cmp rdx,15
 ja pass
 push rax
 mov r8,rdi
 mov r9,rcx
 mov r10,rdx
nextCar:
 mov r11,[r8]
 shr r11,8
 mov rax,04754434c523031h
 cmp r11,rax
 jne advance
 movzx r11d,byte ptr [r8]
 mov qword ptr [r8],0
 mov dword ptr [r9+30h],1
 mov [r9+34h],r11d
advance:
 add r8,40
 add r9,56
 dec r10
 jnz nextCar
 pop rax
pass:
 imul rdx,rdx,38h
 add rdx,rcx
 db 0e9h,0ach,0ach,0ach,0ach
colors ENDP
END
