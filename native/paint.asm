; The only callers reaching this table have the editor's fitted RM marker.
; R14 is the 56-byte entrant, R15 its name pointer, R12 the byte length.
; Keep RCX and RDX intact on fallback. All other scratch registers volatile.
.code
paint PROC
 cmp r12,9
 je countStart
 cmp r12,11
 jne original
countStart:
 mov r8,[rsp+0a8h]
 dec r8
 cmp r8,14
 ja original
 imul r8,r8,56
 neg r8
 add r8,r14
 xor r9d,r9d
 xor r10d,r10d
countNext:
 cmp r8,[rsp+110h]
 jae counted
 cmp [r8+10h],r12
 jne advance
 mov r11,[r8+8]
 mov rax,[r15]
 cmp [r11],rax
 jne advance
 mov eax,[r15+r12-4]
 cmp [r11+r12-4],eax
 jne advance
 inc r9d
 cmp r8,r14
 adc r10d,0
advance:
 add r8,56
 jmp countNext
counted:
 cmp r9d,2
 jb original
 db 04ch,08dh,005h,0abh,0abh,0abh,0abh
lookup:
 movzx eax,byte ptr [r8]
 test eax,eax
 je original
 cmp eax,r12d
 jne nextKey
 mov r11,[r15]
 cmp [r8+1],r11
 jne nextKey
 mov r11d,[r15+r12-4]
 cmp [r8+r12-3],r11d
 jne nextKey
 ; Two verified native paints. First visible rival uses the first paint.
 and r10d,1
 movzx eax,byte ptr [r8+r10+23]
 mov [rsp+20h],eax
 mov r9d,1
 lea rdx,[r8+12]
original:
 db 0e9h,0ach,0ach,0ach,0ach
nextKey:
 add r8,25
 jmp lookup
paint ENDP
END
