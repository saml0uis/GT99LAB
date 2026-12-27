; GT99 0.9.3. One verified reader per launch, process-local data only.
.code
installed PROC
 ; Three entry points from the same assembler unit.
 jmp near ptr league
 jmp near ptr layout
 jmp near ptr lookup

league:
 call active
 test eax,eax
 jz defaultTable
 db 48h,8dh,15h,0a1h,0a1h,0a1h,0a1h
 mov r8d,[rdx]
 add rdx,4
 jmp parse
defaultTable:
 db 48h,8dh,15h,0a2h,0a2h,0a2h,0a2h
 mov r8d,48474
parse:
 lea rcx,[rsp+38h]
 db 0e9h,0a3h,0a3h,0a3h,0a3h

layout:
 ; R12, RDI, RBX are the decoded buffer, length, capacity.
 cmp rdi,26053
 jne unchanged
 call active
 test eax,eax
 jz unchanged
 push rsi
 push rbp
 sub rsp,30h
 db 48h,8dh,2dh,0a4h,0a4h,0a4h,0a4h
 mov ecx,[rbp]
 mov edx,1
 db 0e8h,0a5h,0a5h,0a5h,0a5h
 test rax,rax
 jz noMemory
 mov [rsp+20h],rax
 mov rdi,rax
 mov rsi,r12
 add rbp,4
splice:
 mov ecx,[rbp]
 rep movsb
 mov eax,[rbp+4]
 add rsi,rax
 mov ecx,[rbp+8]
 add rbp,12
 test ecx,ecx
 jz complete
 xchg rsi,rbp
 rep movsb
 xchg rsi,rbp
 jmp splice
complete:
 mov rcx,r12
 mov rdx,rbx
 mov r8d,1
 db 0e8h,0a6h,0a6h,0a6h,0a6h
 mov r12,[rsp+20h]
 sub rdi,r12
 mov rbx,rdi
noMemory:
 add rsp,30h
 pop rbp
 pop rsi
unchanged:
 lea rcx,[rsp+78h]
 db 0e9h,0a7h,0a7h,0a7h,0a7h

lookup:
 ; RCX wide key, RDX destination, R8 capacity. 13 fixed 1024-byte rows.
 db 4ch,8dh,0dh,0a8h,0a8h,0a8h,0a8h
 mov r10d,13
nextKey:
 xor r11d,r11d
matchKey:
 movzx eax,word ptr [rcx+r11*2]
 cmp ax,[r9+r11*2]
 jne miss
 test ax,ax
 jz matched
 inc r11d
 cmp r11d,65
 jb matchKey
miss:
 add r9,1024
 dec r10d
 jnz nextKey
 xor eax,eax
 ret
matched:
 xor eax,eax
copyValue:
 movzx r10d,word ptr [r9+132+rax*2]
 mov [rdx+rax*2],r10w
 test r10w,r10w
 jz done
 inc eax
 cmp eax,r8d
 jb copyValue
done:
 ret

active:
 ; First caller assembles one read-only session view for both consumers.
 ; 0 idle / -1 reading / 1 stock / 2 custom. No live game image writes to disk.
 push rbx
 push rdi
 push rsi
 push rbp
 push r12
 push r13
 push r14
 push r15
 sub rsp,0b08h
 db 48h,8dh,1dh,0a9h,0a9h,0a9h,0a9h
 xor eax,eax
 mov edx,-1
 lock cmpxchg [rbx],edx
 je beginRead
waitReader:
 cmp eax,-1
 jne ready
 mov ecx,1
 db 0ffh,15h,0bfh,0bfh,0bfh,0bfh
 mov eax,[rbx]
 jmp waitReader
beginRead:
 ; +60 STARTUPINFOEX, +D0 PROCESS_INFORMATION, +F0 security attributes
 ; +110 output handle, +118 size, +120 number read, +130 command line
 ; +180 attribute list (512), +380 absolute name (600), +600 buffer (1024)
 lea rdi,[rsp+60h]
 mov ecx,140h
 rep stosq
 mov ebp,1
 xor r12d,r12d
 xor r13d,r13d
 xor r14d,r14d
 xor r15d,r15d
 xor ecx,ecx
 lea rdx,[rsp+380h]
 mov r8d,240
 db 0ffh,15h,0afh,0afh,0afh,0afh
 cmp eax,240
 jae finishRead
 lea rdi,[rsp+380h+rax*2]
slash:
 test eax,eax
 jz finishRead
 dec eax
 cmp word ptr [rdi-2],92
 je pathFound
 sub rdi,2
 jmp slash
pathFound:
 call folderName
 dw 69,86,69,78,84,83,0
 dw 92,71,84,57,57,76,65,66,0
 dw 92,82,101,97,100,101,114,46,101,120,101,0
 dw 46,99,111,110,102,105,103,0
 dw 82,101,97,100,101,114,46,101,120,101,32,45,45,101,118,101,110,116,115,0
folderName:
 pop rsi
 mov r14d,3
pathPart:
 lodsw
 stosw
 test ax,ax
 jnz pathPart
 sub rdi,2
 lea rcx,[rsp+380h]
 db 0ffh,15h,0b0h,0b0h,0b0h,0b0h
 test eax,400h
 jnz finishRead
 dec r14d
 jnz pathPart
 ; Do not honor an external CLR configuration beside Reader.exe.
 mov ecx,8
 rep movsw
 lea rcx,[rsp+380h]
 db 0ffh,15h,0b0h,0b0h,0b0h,0b0h
 cmp eax,-1
 jne finishRead
 mov word ptr [rdi-16],0
 lea rdi,[rsp+130h]
 mov ecx,20
 rep movsw
 ; Pin the exact reader from installation and hold a deny-write handle.
 lea rcx,[rsp+380h]
 mov edx,80000000h
 mov r8d,1
 xor r9d,r9d
 mov qword ptr [rsp+20h],3
 mov qword ptr [rsp+28h],200080h
 mov qword ptr [rsp+30h],0
 db 0ffh,15h,0ach,0ach,0ach,0ach
 cmp rax,-1
 je finishRead
 mov r12,rax
 mov rcx,rax
 lea rdx,[rsp+118h]
 db 0ffh,15h,0b1h,0b1h,0b1h,0b1h
 test eax,eax
 jz finishRead
 db 48h,8dh,35h,0aah,0aah,0aah,0aah
 lodsd
 cmp rax,[rsp+118h]
 jne finishRead
 mov r15d,eax
compareFile:
 mov rcx,r12
 lea rdx,[rsp+600h]
 mov r8d,1024
 cmp r8d,r15d
 cmova r8d,r15d
 mov [rsp+124h],r8d
 lea r9,[rsp+120h]
 mov qword ptr [rsp+20h],0
 db 0ffh,15h,0adh,0adh,0adh,0adh
 test eax,eax
 jz finishRead
 mov ecx,[rsp+120h]
 cmp ecx,[rsp+124h]
 jne finishRead
 sub r15d,ecx
 lea rdi,[rsp+600h]
 repe cmpsb
 jne finishRead
 test r15d,r15d
 jnz compareFile
 ; Pass only an anonymous data mapping to our fixed reader. No filename IPC.
 mov dword ptr [rsp+0f0h],24
 mov dword ptr [rsp+100h],1
 mov rcx,-1
 lea rdx,[rsp+0f0h]
 mov r8d,4
 xor r9d,r9d
 mov qword ptr [rsp+20h],136000h
 mov qword ptr [rsp+28h],0
 db 0ffh,15h,0b2h,0b2h,0b2h,0b2h
 test rax,rax
 jz finishRead
 mov r13,rax
 mov [rsp+110h],rax
 ; Pass the one inherited section handle as a fixed-width hex number.
 mov word ptr [rsp+156h],32
 lea rdi,[rsp+158h]
 mov ecx,16
 mov rdx,rax
hexDigit:
 rol rdx,4
 mov eax,edx
 and eax,15
 cmp al,9
 jbe decimalDigit
 add al,7
decimalDigit:
 add al,48
 stosw
 loop hexDigit
 mov dword ptr [rsp+60h],112
 mov qword ptr [rsp+118h],200h
 lea rcx,[rsp+180h]
 mov edx,1
 xor r8d,r8d
 lea r9,[rsp+118h]
 db 0ffh,15h,0b3h,0b3h,0b3h,0b3h
 test eax,eax
 jz finishRead
 lea r14,[rsp+180h]
 mov [rsp+0c8h],r14
 mov rcx,r14
 xor edx,edx
 mov r8d,20002h
 lea r9,[rsp+110h]
 mov qword ptr [rsp+20h],8
 mov qword ptr [rsp+28h],0
 mov qword ptr [rsp+30h],0
 db 0ffh,15h,0b4h,0b4h,0b4h,0b4h
 test eax,eax
 jz finishRead
 lea rcx,[rsp+380h]
 lea rdx,[rsp+130h]
 xor r8d,r8d
 xor r9d,r9d
 mov qword ptr [rsp+20h],1
 mov qword ptr [rsp+28h],80000h
 mov qword ptr [rsp+30h],0
 mov qword ptr [rsp+38h],0
 lea rax,[rsp+60h]
 mov [rsp+40h],rax
 lea rax,[rsp+0d0h]
 mov [rsp+48h],rax
 db 0ffh,15h,0b5h,0b5h,0b5h,0b5h
 test eax,eax
 jz finishRead
 mov rcx,[rsp+0d8h]
 call closeHandle
 mov r15,[rsp+0d0h]
 mov rcx,r15
 mov edx,30000
 db 0ffh,15h,0b6h,0b6h,0b6h,0b6h
 test eax,eax
 jnz finishRead
 mov rcx,r15
 lea rdx,[rsp+120h]
 db 0ffh,15h,0b7h,0b7h,0b7h,0b7h
 test eax,eax
 jz finishRead
 cmp dword ptr [rsp+120h],27
 jne finishRead
 mov rcx,r13
 mov edx,4
 xor r8d,r8d
 xor r9d,r9d
 mov qword ptr [rsp+20h],136000h
 db 0ffh,15h,0b8h,0b8h,0b8h,0b8h
 test rax,rax
 jz finishRead
 mov rsi,rax
 lea rdi,[rbx-136000h]
 mov ecx,26c00h
 rep movsq
 mov rcx,rax
 db 0ffh,15h,0b9h,0b9h,0b9h,0b9h
 mov ebp,2
finishRead:
 test r14,r14
 jz handles
 cmp r14,3
 jbe handles
 mov rcx,r14
 db 0ffh,15h,0bah,0bah,0bah,0bah
handles:
 mov rcx,[rsp+0d0h]
 call closeHandle
 mov rcx,r13
 call closeHandle
 mov rcx,r12
 call closeHandle
 mov eax,ebp
 xchg [rbx],eax
 mov eax,ebp
ready:
 dec eax
 add rsp,0b08h
 pop r15
 pop r14
 pop r13
 pop r12
 pop rbp
 pop rsi
 pop rdi
 pop rbx
 ret
closeHandle:
 test rcx,rcx
 jz emptyHandle
 ; Extra stack space keeps nested calls off the saved return address.
 sub rsp,28h
 db 0ffh,15h,0aeh,0aeh,0aeh,0aeh
 add rsp,28h
emptyHandle:
 ret
installed ENDP
END

