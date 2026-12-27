.code
; GTL 0.9.3 local mixed field selection. The event is supplied by the normal
; career call chain. All other callers go to the unchanged selector.
choose PROC
 mov r10,[rsp]
 sub r10,11e144ch
 mov rax,[rsp+140h]
 sub rax,r10
 cmp eax,11a332ah
 je career
 cmp eax,11a2e97h
 jne native
career:
 mov rax,[rsp+3e0h]
 sub rax,r10
 cmp eax,11a0e31h
 je parent
 cmp eax,11a0f69h
 jne native
parent:
 mov rax,[rsp+6e0h]
 sub rax,r10
 cmp eax,11e3c2eh
 jne native
 mov rax,[rsp+0d00h]
 sub rax,r10
 cmp eax,11df603h
 jne native
 mov r11,[rsp+0d38h]
 test r11,r11
 jz native
 mov rax,[r11+10h]
 cmp rax,17
 jbe native
 mov r10,[r11+8]
 mov rax,06e6576652d6c7467h
 cmp [r10],rax
 jne native
 mov rax,06d6f747375632d74h
 cmp [r10+8],rax
 jne native
 cmp byte ptr [r10+10h],'-'
 jne native
 ; The launcher sets a private environment value for each full custom ID.
 ; V explicitly requests the untouched selector. Missing values fail closed.
 sub rsp,148h
 mov [rsp+20h],rcx
 mov [rsp+28h],rdx
 mov [rsp+30h],r8
 mov [rsp+38h],r9
 mov r11,[r11+10h]
 cmp r11,64
 ja invalid
 xor ecx,ecx
widen:
 movzx eax,byte ptr [r10+rcx]
 mov [rsp+0a0h+rcx*2],ax
 inc rcx
 cmp rcx,r11
 jb widen
 mov word ptr [rsp+0a0h+rcx*2],0
 lea rcx,[rsp+0a0h]
 lea rdx,[rsp+40h]
 ; Optional compound bank, 45 UTF-16 digits plus a terminator. Name is in separate [A0h,122h).
 mov r8d,47
 db 0ffh,015h,0a8h,0a8h,0a8h,0a8h
 mov rcx,[rsp+20h]
 mov rdx,[rsp+28h]
 mov r8,[rsp+30h]
 mov r9,[rsp+38h]
 ; Standard career supplies five rivals even with grid 16 in the TSV.
 ; Reject incompatible debug settings. Only this call's custom selection
 ; request is adjusted. The underlying event, global settings and stock stay intact.
 cmp qword ptr [r9+10h],5
 jne invalid
 cmp qword ptr [r9+18h],5
 jne invalid
 cmp eax,46
 ja invalid
 cmp eax,1
 je vanilla6
 cmp eax,3
 je vanillasized
 cmp word ptr [rsp+40h],'V'
 je invalid
 ; Optional A..F selects a complete tyre bank, base indices remain three digits.
 movzx r10d,word ptr [rsp+40h]
 sub r10d,'A'
 cmp r10d,5
 ja originalLength
 dec eax
originalLength:
 test eax,eax
 jz invalid
 ; Measured route: verify the exact UTF16 length as 3 * rival count.
 xor r10d,r10d
lengthloop:
 inc r10d
 sub eax,3
 ja lengthloop
 jb invalid
 jmp validatecount
vanilla6:
 cmp word ptr [rsp+40h],'V'
 jne invalid
 jmp usevanilla
vanillasized:
 cmp word ptr [rsp+40h],'V'
 jne invalid
 movzx r10d,word ptr [rsp+42h]
 sub r10d,48
 cmp r10d,1
 ja invalid
 movzx r11d,word ptr [rsp+44h]
 sub r11d,48
 cmp r11d,9
 ja invalid
 imul r10d,r10d,10
 add r10d,r11d
validatecount:
 cmp r10d,5
 je sized
 cmp r10d,7
 je sized
 cmp r10d,9
 je sized
 cmp r10d,11
 je sized
 cmp r10d,15
 jne invalid
sized:
 mov [r9+10h],r10
 mov [r9+18h],r10
 cmp word ptr [rsp+40h],'V'
 jne overridefield
usevanilla:
 add rsp,148h
native:
 db 0e9h,0a3h,0a3h,0a3h,0a3h
overridefield:
 push rbx
 push rbp
 push rdi
 push rsi
 push r12
 push r13
 push r14
 push r15
 sub rsp,40h
 mov r12,rcx
 mov r13,r8
 mov r14,r10
 ; Reuse the now dead name area for up to 15 pointers after the 80h stack shift.
 db 048h,08dh,035h,0abh,0abh,0abh,0abh
 lea rdi,[rsp+0c0h]
 xor ebx,ebx
 xor r15d,r15d
 movzx eax,word ptr [rdi]
 sub eax,'A'
 cmp eax,5
 ja readindex
 inc eax
 imul eax,dword ptr [rsi]
 mov r15d,eax
 add rdi,2
readindex:
 xor eax,eax
 mov ecx,3
digit:
 movzx edx,word ptr [rdi]
 add rdi,2
 sub edx,48
 cmp edx,9
 ja invalid
 imul eax,eax,10
 add eax,edx
 dec ecx
 jnz digit
 cmp eax,dword ptr [rsi]
 jae invalid
 add eax,r15d
 mov edx,[rsi+rax*4+4]
 add rdx,rsi
 mov [rsp+120h+rbx*8],rdx
 inc ebx
 cmp ebx,r14d
 jb readindex
 lea rdi,[rsp+120h]
 mov [rsp+30h],rdi
 imul rcx,r14,40
 mov edx,8
 call alloc
 test rax,rax
 jz invalid
 mov [r12+8],rax
 mov [r12],r14
 mov [r12+10h],r14
 mov rbx,rax
slot:
 mov rax,[rsp+30h]
 mov rsi,[rax]
 add qword ptr [rsp+30h],8
 movzx ebp,byte ptr [rsi]
 inc rsi
 mov r10,[r13+120h]
 xor r11d,r11d
searchid:
 cmp r11,[r13+128h]
 jae invalid
 cmp rbp,[r10+40h]
 jne advance
 mov rdi,[r10+38h]
 mov rcx,rbp
 mov rax,rsi
 repe cmpsb
 mov rsi,rax
 je found
advance:
 inc r11
 add r10,0e8h
 jmp searchid
found:
 add rsi,rbp
 mov qword ptr [rbx],0
 mov [rbx+8],r11
 ; Count exact car IDs, including differently tuned versions. The saved list
 ; at rsp+120h contains only this event's validated custom kit pointers.
 movzx r8d,byte ptr [rsi]
 inc rsi
 cmp r8d,2
 jb noColour
 lea r10,[rsp+120h]
 mov r11,[rsp+30h]
 sub r11,8
 xor eax,eax
 xor edx,edx
paintCheck:
 mov rdi,[r10]
 cmp byte ptr [rdi],bpl
 jne paintNext
 inc rdi
 mov rcx,rbp
 mov r9,rsi
 mov rsi,[r11]
 inc rsi
 repe cmpsb
 mov rsi,r9
 jne paintNext
 inc edx
 ; The game reverses the chosen field. Count later matches for grid order.
 cmp r11,r10
 adc eax,0
paintNext:
 add r10,8
 lea rcx,[rsp+120h]
 mov r9,[r12]
 lea rcx,[rcx+r9*8]
 cmp r10,rcx
 jb paintCheck
 cmp edx,2
 jb noColour
 xor edx,edx
 div r8d
 movzx eax,byte ptr [rsi+rdx]
 mov r9,04754434c52303100h
 or rax,r9
 mov [rbx],rax
noColour:
 add rsi,r8
 movzx r15d,byte ptr [rsi]
 inc rsi
 mov [rbx+10h],r15
 mov [rbx+20h],r15
 mov qword ptr [rbx+18h],8
 test r15,r15
 jz nextslot
 imul rcx,r15,24
 mov edx,8
 call alloc
 test rax,rax
 jz invalid
 mov [rbx+18h],rax
 mov rbp,rax
part:
 movzx edi,byte ptr [rsi]
 inc rsi
 mov rcx,rdi
 mov edx,1
 call alloc
 test rax,rax
 jz invalid
 mov [rbp],rdi
 mov [rbp+8],rax
 mov [rbp+10h],rdi
 mov rcx,rdi
 mov rdi,rax
 rep movsb
 add rbp,18h
 dec r15
 jne part
nextslot:
 add rbx,28h
 dec r14
 jne slot
 mov rax,r12
 add rsp,40h
 pop r15
 pop r14
 pop r13
 pop r12
 pop rsi
 pop rdi
 pop rbp
 pop rbx
 add rsp,148h
 ret
alloc:
 db 0e9h,0a4h,0a4h,0a4h,0a4h
invalid:
 and rsp,-16
 sub rsp,20h
 mov ecx,68
 db 0ffh,015h,0a5h,0a5h,0a5h,0a5h
choose ENDP
END
