.code
player PROC
 sub rsp,128h
 mov [rsp+80h],rcx
 mov [rsp+88h],rdx
 mov [rsp+90h],r8
 mov [rsp+98h],r9

 mov rax,[rsp+128h]
 sub rax,16826b3h
 add rax,11dd869h
 cmp [rsp+0e98h],rax
 jne keep
 db 0e8h,164,164,164,164
 test eax,eax
 jz keep
 mov [rsp+110h],eax
 db 04ch,08dh,015h,166,166,166,166
 xor eax,eax
verify_setup:
 mov r11d,[r8+rax]
 cmp r11d,[r10+rax]
 jne keep
 add eax,4
 cmp eax,132
 jne verify_setup
 mov rax,[rdx+20h]
 cmp dword ptr [rax],120cd61ch
 jne keep
 mov rax,[rdx+58h]
 cmp byte ptr [rax],16
 jne keep
 cmp byte ptr [rax+1],21
 jne keep
 cmp byte ptr [rax+2],9
 jne keep
 mov eax,[rax]
 mov [rsp+100h],eax
 mov rax,[rdx+60h]
 cmp byte ptr [rax],17
 jne keep
 cmp byte ptr [rax+1],24
 jne keep
 cmp byte ptr [rax+2],8
 jne keep
 mov eax,[rax]
 mov [rsp+104h],eax
 test byte ptr [rsp+110h],2
 jz curvecheck
 mov byte ptr [rsp+101h],23
 mov byte ptr [rsp+105h],26
 lea rax,[rsp+100h]
 mov [rdx+58h],rax
 add rax,4
 mov [rdx+60h],rax
curvecheck:
 test byte ptr [rsp+110h],1
 jz keep
 db 048h,08dh,005h,167,167,167,167
 mov [rdx+20h],rax
keep:

 mov rax,[rsp+336]
 mov [rsp+32],rax
 mov rax,[rsp+344]
 mov [rsp+40],rax
 mov rax,[rsp+352]
 mov [rsp+48],rax
 mov rax,[rsp+360]
 mov [rsp+56],rax
 mov rax,[rsp+368]
 mov [rsp+64],rax
 mov rax,[rsp+376]
 mov [rsp+72],rax
 mov rax,[rsp+384]
 mov [rsp+80],rax
 mov rax,[rsp+392]
 mov [rsp+88],rax
 mov rax,[rsp+400]
 mov [rsp+96],rax
 mov rax,[rsp+408]
 mov [rsp+104],rax

 mov rcx,[rsp+80h]
 mov rdx,[rsp+88h]
 mov r8,[rsp+90h]
 mov r9,[rsp+98h]
 db 0e8h,163,163,163,163
 add rsp,128h
 ret
player ENDP
END
