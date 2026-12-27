.code
; One disposable study process. Borrow the loaded car and content context
; directly from the native mixed-entrant constructor. No driving in this build.
worker PROC
 sub rsp,800h
 mov [rsp+38h],rbx
 mov [rsp+40h],rdi
 mov [rsp+48h],rsi
 mov [rsp+50h],r14
 mov [rsp+58h],rbp
 lea rdi,[rsp+800h]
 db 04ch,08dh,035h,0a1h,0a1h,0a1h,0a1h
seek:
 mov eax,[r14]
 test eax,eax
 jz failure
 cmp r12b,[r14+4]
 jne advance
 mov r10,[r15]
 cmp r10,[r14+8]
 jne advance
 mov r10d,[r15+r12-4]
 cmp r10d,[r14+r12+4]
 je found
advance:
 add r14,rax
 jmp seek
found:
 lea rsi,[r14+152]
 xor ebp,ebp
 lea rcx,[rsp+250h]
 db 0ffh,015h,0a2h,0a2h,0a2h,0a2h
 mov ecx,-12
 db 0ffh,015h,0a3h,0a3h,0a3h,0a3h
 mov [rsp+60h],rax
again:
 mov rax,03154474152543939h
 mov [rsp+240h],rax
 mov [rsp+248h],ebp
 mov eax,[r14+4]
 mov [rsp+24ch],eax
 lea rcx,[rsp+258h]
 db 0ffh,015h,0a4h,0a4h,0a4h,0a4h
 movzx eax,byte ptr [rsi]
 mov [rsp+68h],eax
 inc rsi
 movzx ebx,byte ptr [rsi]
 inc rsi
 lea rdx,[rsp+80h]
 mov ecx,ebx
 test ecx,ecx
 jz decoded
parts:
 movzx eax,byte ptr [rsi]
 inc rsi
 mov [rdx],rax
 mov [rdx+8],rsi
 mov [rdx+16],rax
 add rsi,rax
 add rdx,24
 dec ecx
 jnz parts
decoded:
 lea rax,[rsp+80h]
 mov [rsp+20h],rax
 mov [rsp+28h],rbx
 lea rcx,[rdi+13d8h]
 mov rdx,[rsp+38h]
 mov r8,r15
 mov r9,r12
 db 0e8h,0a5h,0a5h,0a5h,0a5h
 cmp qword ptr [rdi+13d8h],2
 je failure
 cmp dword ptr [rsp+68h],0
 je keepRoad
 cmp byte ptr [rdi+1482h],1
 jne failure
 ; Apply only the RM selector and its measured aero defaults from the
 ; purchased setup. Keep actual car-dependent upgrade and tyre slots.
 mov ax,word ptr [r14+48]
 mov [rdi+149fh],ax
 mov ax,word ptr [r14+102]
 mov [rdi+14d5h],ax
keepRoad:
 xor ecx,ecx
saveSetup:
 mov eax,[rdi+rcx+1483h]
 mov [rsp+rcx+270h],eax
 add ecx,4
 cmp ecx,132
 jb saveSetup
 mov rcx,[rdi+1a18h]
 mov eax,[rcx+7]
 mov [rdi+147h],eax
 mov rax,[rcx]
 mov [rdi+140h],rax
 lea rax,[rdi+140h]
 mov [rsp+30h],rax
 mov eax,[rdi+78h]
 mov byte ptr [rsp+28h],al
 lea rax,[rdi+13d8h]
 mov [rsp+20h],rax
 lea rcx,[rsp+300h]
 mov rdx,[rdi+0a0h]
 mov r8,[rdi+40h]
 mov r9,[rdi+70h]
 cmp dword ptr [rsp+68h],0
 je roadcall
 db 0e8h,0a6h,0a6h,0a6h,0a6h
 jmp rated
roadcall:
 db 0e8h,0aah,0aah,0aah,0aah
rated:
 lea rcx,[rsp+260h]
 db 0ffh,015h,0a4h,0a4h,0a4h,0a4h
 mov rcx,[rsp+60h]
 lea rdx,[rsp+240h]
 mov r8d,500h
 lea r9,[rsp+70h]
 mov qword ptr [rsp+20h],0
 db 0ffh,015h,0a7h,0a7h,0a7h,0a7h
 inc ebp
 movzx eax,word ptr [r14+6]
 cmp ebp,eax
 jb again
 cmp byte ptr [r14+5],1
 je complete
 mov rdi,[rsp+40h]
 mov rsi,[rsp+48h]
 mov r14,[rsp+50h]
 mov rbp,[rsp+58h]
 mov rbx,[rsp+38h]
 add rsp,800h
 mov rax,[r14+20h]
 mov [rsp+28h],rbp
 db 0e9h,0a8h,0a8h,0a8h,0a8h
failure:
 mov ecx,77
 db 0ffh,015h,0a9h,0a9h,0a9h,0a9h
complete:
 xor ecx,ecx
 db 0ffh,015h,0a9h,0a9h,0a9h,0a9h
worker ENDP
END

