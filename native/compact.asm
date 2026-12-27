.code
; Only the Cars display vector for an event is in scope here. It is still
; empty. RAX points at the untouched native allowlist and RBX/R12 at rules.
compact PROC
 cmp qword ptr [rax+18h],8
 jbe unchanged
 sub rsp,30h
 mov [rsp+20h],rax
 mov rcx,rbx
 mov rdx,r12
 db 04ch,08dh,005h,0b1h,0b1h,0b1h,0b1h
 mov r9d,12
 db 0e8h,0b2h,0b2h,0b2h,0b2h
 test al,1
 mov rax,[rsp+20h]
 lea rsp,[rsp+30h]
 jz unchanged
 cmp rdx,1
 jne unchanged
 ; The compiler verifies unique eligible bases. The complete map adds
 ; nothing to the existing Racing Modification Required restriction.
 cmp qword ptr [rax+18h],518
 je omit
 ja unchanged
 ; Curated subset. Produce one owned String and append via the native
 ; formatter, then immediately terminate the model iterator.
 mov rbp,[rax+18h]
 db 0e8h,0b3h,0b3h,0b3h,0b3h
 mov ecx,24
 mov edx,1
 db 0e8h,0b4h,0b4h,0b4h,0b4h
 test rax,rax
 jz failed
 mov r14,rax
 mov qword ptr [rsp+60h],24
 mov eax,ebp
 mov ecx,10
 xor r15d,r15d
digits:
 xor edx,edx
 div ecx
 add dl,48
 mov [rsp+r15+68h],dl
 inc r15d
 test eax,eax
 jnz digits
 xor r8d,r8d
reverse:
 dec r15d
 mov dl,[rsp+r15+68h]
 mov [r14+r8],dl
 inc r8d
 test r15d,r15d
 jnz reverse
 db 048h,08dh,005h,0b9h,0b9h,0b9h,0b9h
 movups xmm0,[rax]
 movups [r14+r8],xmm0
 lea r15,[r8+16]
 xor edi,edi
 mov rbx,rbp
 db 0e9h,0b5h,0b5h,0b5h,0b5h
omit:
 db 0e9h,0b6h,0b6h,0b6h,0b6h
unchanged:
 mov rbp,[rax+10h]
 mov rbx,[rax+18h]
 db 0e9h,0b7h,0b7h,0b7h,0b7h
failed:
 mov ecx,69
 db 0ffh,015h,0b8h,0b8h,0b8h,0b8h

compact ENDP
END

