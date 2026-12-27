.code
route PROC
 cmp byte ptr [rdx+60h],5
 je isopen
 db 0e9h,0a3h,0a3h,0a3h,0a3h
isopen:
 push rbx
 push rdi
 push rbp
 push r12
 push r13
 sub rsp,340h
 mov rdi,rdx
 mov rbx,[rdi+38h]
 mov rbp,[rdi+40h]
 cmp rbp,6
 jb mismatch
 cmp rbp,11
 ja mismatch
 mov r12,5
validate_page:
 imul rax,r12,96
 mov r10,[rbx+rax+58h]
 test r10,r10
 jz mismatch
 mov r9,[rbx+rax+50h]
validate_event:
 cmp qword ptr [r9+10h],17
 jbe mismatch
 mov r11,[r9+8]
 mov rax,06e6576652d6c7467h
 cmp [r11],rax
 jne mismatch
 mov rax,06d6f747375632d74h
 cmp [r11+8],rax
 jne mismatch
 cmp byte ptr [r11+10h],'-'
 jne mismatch
 add r9,0f8h
 dec r10
 jnz validate_event
 inc r12
 cmp r12,rbp
 jb validate_page
 cmp qword ptr [rsi-548h],12
 je custom
 mov r12,5
stock:
 imul rcx,r12,96
 add rcx,rbx
 call dispose
 inc r12
 cmp r12,rbp
 jb stock
 mov qword ptr [rdi+40h],5
 jmp finish
custom:
 cmp qword ptr [rsi-598h],13
 jne mismatch
 mov rax,[rsi-5a0h]
 mov r12,[rax+60h]
 cmp r12,6
 jae mismatch
 add r12,5
 cmp r12,rbp
 jae mismatch
 call gotname
 dw 71,84,57,57,95,80,65,71,69,83,0
gotname:
 pop rcx
 lea rdx,[rsp+20h]
 mov r8d,385
 db 0ffh,015h,0a8h,0a8h,0a8h,0a8h
 lea r9,[rbp-5]
 shl r9d,6
 cmp eax,r9d
 jne mismatch
 imul rax,r12,96
 mov rax,[rbx+rax+50h]
 mov r9,[rax+10h]
 cmp r9,64
 ja mismatch
 mov r10,[rax+8]
 lea rax,[r12-5]
 shl rax,7
 lea r11,[rsp+20h+rax]
 xor ecx,ecx
compare_id:
 movzx edx,byte ptr [r10+rcx]
 cmp dx,[r11+rcx*2]
 jne mismatch
 inc ecx
 cmp ecx,r9d
 jb compare_id
 cmp ecx,64
 je verified
 cmp word ptr [r11+rcx*2],32
 jne mismatch
verified:
 xor r13d,r13d
discard:
 cmp r13,r12
 je skip
 imul rcx,r13,96
 add rcx,rbx
 call dispose
skip:
 inc r13
 cmp r13,rbp
 jb discard
 mov r13,rsi
 imul rsi,r12,96
 add rsi,rbx
 mov rdx,rdi
 mov rdi,rbx
 mov ecx,12
 rep movsq
 mov rsi,r13
 mov rdi,rdx
 mov qword ptr [rdi+40h],1
finish:
 mov rcx,rsi
 mov rdx,rdi
 movaps xmm2,xmm6
 add rsp,340h
 pop r13
 pop r12
 pop rbp
 pop rdi
 pop rbx
 db 0e9h,0a3h,0a3h,0a3h,0a3h
dispose:
 db 0e9h,0a4h,0a4h,0a4h,0a4h
mismatch:
 mov ecx,67
 db 0ffh,015h,0a5h,0a5h,0a5h,0a5h

route ENDP
END
