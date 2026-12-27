.code
; Inline at the start of weight_max_kg formatting. The native string vector
; is [entry rsp+40h]. Only volatile registers and our own local frame used.
minimum PROC
 sub rsp,60h
 mov rcx,rbx
 mov rdx,r12
 db 04ch,08dh,005h,0b1h,0b1h,0b1h,0b1h
 mov r9d,13
 db 0e8h,0b2h,0b2h,0b2h,0b2h
 test al,1
 jz resume
 test rdx,rdx
 jle resume
 mov [rsp+38h],rdx
 mov rdx,[rsp+0b0h]
 cmp rdx,[rsp+0a0h]
 jb room
 mov qword ptr [rsp+20h],18h
 lea rcx,[rsp+0a0h]
 mov r8d,1
 mov r9d,8
 db 0e8h,0b3h,0b3h,0b3h,0b3h
room:
 db 0e8h,0b4h,0b4h,0b4h,0b4h
 mov ecx,32
 mov edx,1
 db 0e8h,0b5h,0b5h,0b5h,0b5h
 test rax,rax
 jz failed
 mov r10,rax
 mov rcx,0747361656c207461h ; at least
 mov [r10],rcx
 mov byte ptr [r10+8],32
 mov rax,[rsp+38h]
 mov ecx,10
 lea r8,[rsp+60h]
digits:
 xor edx,edx
 div rcx
 add dl,48
 dec r8
 mov [r8],dl
 test rax,rax
 jnz digits
 mov ecx,9
 lea r9,[rsp+60h]
outputdigit:
 mov dl,[r8]
 mov [r10+rcx],dl
 inc rcx
 inc r8
 cmp r8,r9
 jb outputdigit
 mov dword ptr [r10+rcx],00676b20h
 add rcx,3
 mov rdx,[rsp+0b0h]
 lea rax,[rdx+rdx*2]
 mov r8,[rsp+0a8h]
 mov qword ptr [r8+rax*8],32
 mov [r8+rax*8+8],r10
 mov [r8+rax*8+16],rcx
 inc rdx
 mov [rsp+0b0h],rdx
resume:
 add rsp,60h
 db 04ch,08dh,005h,0b6h,0b6h,0b6h,0b6h
 db 0e9h,0b7h,0b7h,0b7h,0b7h
failed:
 mov ecx,69
 db 0ffh,015h,0b8h,0b8h,0b8h,0b8h
minimum ENDP
END
