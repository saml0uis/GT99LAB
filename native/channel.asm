
.code
channel PROC
 sub rsp,128h
 mov [rsp+30h],rcx
 mov [rsp+38h],rdx
 mov [rsp+40h],r8
 mov [rsp+48h],r9
 mov [rsp+50h],r10
 mov [rsp+58h],r11
 movdqu [rsp+96],xmm0
 movdqu [rsp+112],xmm1
 movdqu [rsp+128],xmm2
 movdqu [rsp+144],xmm3
 movdqu [rsp+160],xmm4
 movdqu [rsp+176],xmm5

 mov rax,06f69344152545341h
 mov [rsp+0c0h],rax
 mov rax,[rsp+130h]
 mov [rsp+0c8h],rax
 mov qword ptr [rsp+0d0h],-1
 mov qword ptr [rsp+0d8h],-1
 cmp eax,6
 jne printtag
 mov rax,[rsi+1340h]
 mov [rsp+0d0h],rax
 mov rax,[rsi+1358h]
 mov [rsp+0d8h],rax
printtag:
 mov byte ptr [rsp+0e0h],0
 mov ecx,-11
 db 0ffh,015h,161,161,161,161
 mov rcx,rax
 lea rdx,[rsp+0c0h]
 mov r8d,32
 lea r9,[rsp+0e8h]
 mov qword ptr [rsp+20h],0
 db 0ffh,015h,162,162,162,162
 test eax,eax
 jz finish
 cmp dword ptr [rsp+0e8h],32
 jne finish
 mov ecx,-10
 db 0ffh,015h,161,161,161,161
 mov rcx,rax
 lea rdx,[rsp+0e0h]
 mov r8d,1
 lea r9,[rsp+0e8h]
 mov qword ptr [rsp+20h],0
 db 0ffh,015h,165,165,165,165
finish:
 movzx eax,byte ptr [rsp+0e0h]
 mov rcx,[rsp+30h]
 mov rdx,[rsp+38h]
 mov r8,[rsp+40h]
 mov r9,[rsp+48h]
 mov r10,[rsp+50h]
 mov r11,[rsp+58h]
 movdqu xmm0,[rsp+96]
 movdqu xmm1,[rsp+112]
 movdqu xmm2,[rsp+128]
 movdqu xmm3,[rsp+144]
 movdqu xmm4,[rsp+160]
 movdqu xmm5,[rsp+176]
 add rsp,128h
 ret
channel ENDP
END
