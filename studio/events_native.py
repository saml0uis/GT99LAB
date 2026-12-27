import hashlib,struct
ORIGINAL = "21b71d34a7c3946bec9318a795dd2dc41867dbc88dd95f6ed786e3b9b989a599"
def build(data):
    if hashlib.sha256(data).hexdigest() != ORIGINAL:
        raise ValueError("Unsupported stock game.exe. Only the verified 0.9.3 Windows build is supported.")
    # Keep the original prologue, stack frame, unwind data and return sequence.
    # Change only the body of the game's default league initializer. RVAs below
    # are specific to this exact build. All other code, including replay, stays put.
    at = 0x1112F4A
    base = 0x1113B4A
    path = b'league-events.tsv'
    if len(path) >= 100 or data[0x2D0FEE0:0x2D0FEE2]!=b"# ":
        raise ValueError("Unexpected path or table")
    data = data[:0x2D0FEE2] + path + data[0x2D0FEE2 + len(path):]
    code = bytearray()

    def op(h):
        code.extend(bytes.fromhex(h))

    def relative(h, target):
        op(h)
        code.extend(struct.pack("<i", target - (base + len(code) + 4)))

    # Same UTF-8 file reader as the replay league-events path.
    # Rust String at rsp+60, parser result at rsp+38.
    op("48 8D 4C 24 60")                # input result
    relative("48 8D 15", 0x2D118E2)     # path in original table comment
    op("41 B8")
    code.extend(struct.pack("<I", len(path)))
    relative("E8", 0x2ABB110)
    op("48 BF 00 00 00 00 00 00 00 80") # Err for read, Ok for parse
    op("48 39 7C 24 60 75 0B")          # read succeeded?
    op("B9 42 00 00 00")                # unreadable file, code 66
    relative("FF 15", 0x3647AE0)        # ExitProcess
    op("48 8D 4C 24 38 48 8B 54 24 68 4C 8B 44 24 70")
    relative("E8", 0x110E0F0)           # game league parser, copies its input
    op("48 39 7C 24 38 74 1A")          # parser success skips error path
    op("48 8B 4C 24 40 48 8B 54 24 48")
    relative("E8", 0x1918C20)           # report parser diagnostic
    op("B9 41 00 00 00")                # invalid events, code 65
    relative("FF 15", 0x3647AE0)
    op("48 8B 54 24 60 48 85 D2 74 10") # capacity zero needs no free
    op("48 8B 4C 24 68 41 B8 01 00 00 00")
    relative("E8", 0x107B00)            # same release as replay after parse
    op("48 8B 44 24 40")                # return game-owned league data
    relative("E9", 0x1113CEF)
    return data[:at] + code + data[at + len(code):]


def patch(data,at,target,original):
 i=at-0xc00
 assert data[i:i+5]==b'\xe8'+struct.pack('<i',original-at-5)
 struct.pack_into('<i',data,i+1,target-at-5)
def event_image(raw,modules,worker=False,paints=(),*,installed=False):
 # Build the Player definition without a game input. The installer verifies
 # the full local 0.9.3 digest and each replaced instruction before writing.
 writes=[]
 if installed:
  assert raw is None and not worker and not paints
  bank=0x3683000
  data=None
 else:data=bytearray(build(raw))
 base=0x3673000
 pe=128
 blob=bytearray()
 def code(src,targets):
  buf=bytearray.fromhex(modules[src])
  if installed and src=='compact':
   # No stock event uses a cars allowlist. Keep large typed lists legible.
   assert buf[:11]==bytes.fromhex('48837818080f86c8000000') and buf[84:88]==bytes.fromhex('488b6818')
   buf[11:13]=bytes.fromhex('eb47')
  if installed and src in ('multi','tyrerouter'):
   # Same wide-key interface, direct function call into the local route bank.
   key=bytes.fromhex('ff15a8a8a8a8')
   assert buf.count(key)==1
   buf[buf.index(key):buf.index(key)+2]=bytes.fromhex('90e8')
   targets[0xa8]=base+10
  for tag,addr in targets.items():
   token=bytes([tag])*4
   while token in buf:
    i=buf.index(token)
    struct.pack_into('<i',buf,i,addr-base-len(blob)-i-4)
  return buf
 def call(at,target,old):
  if installed:
   writes.append((at-3072,b'\xe8'+struct.pack('<i',old-at-5),b'\xe8'+struct.pack('<i',target-at-5)))
  else:patch(data,at,target,old)
 if installed:
  blob+=code('installed',{0xa1:bank+0x36000,0xa2:0x2d118e0,0xa3:0x1113b5c,
     0xa4:bank+0x34000,0xa5:0x107af0,0xa6:0x107b00,0xa7:0x21db481,
     0xa8:bank+0x30000,0xa9:bank+0x136000,0xaa:bank+0x140000,
     0xac:0x36483c0,0xad:0x3648428,0xae:0x3648ae8,0xaf:0x3647818,
     0xb0:0x36486d0,0xb1:0x36486e8,0xb2:0x36485d8,0xb3:0x3648788,
     0xb4:0x3648888,0xb5:0x3647ac0,0xb6:0x3647e58,0xb7:0x36483e0,
     0xb8:0x36487a8,0xb9:0x3647e30,0xba:0x3648608,0xbf:0x3648b38})
  assert all(blob[i]==233 for i in (0,5,10))
  for at,old,target in [(0x1113b4a,'488d158fddbf01',base),(0x21db47c,'488d4c2478',base+5)]:
   writes.append((at-3072,bytes.fromhex(old),b'\xe9'+struct.pack('<i',target-at-5)+b'\x90'*(len(old)//2-5)))
  # The stock Open league has only five pages when no pack set is active.
  start=base+len(blob)
  blob+=bytes.fromhex('48837a4005 0f84')+struct.pack('<i',0x192b280-start-11)
 else:start=base
 blob+=code('multi',{0xa8:0x36486c0,0xa1:0x3648b80,0xa2:0x3648c18,0xa3:0x192b280,0xa4:0x1854830,0xa5:0x3647ae0})
 call(0x1339fdf,start,0x192b280)
 pos=base+len(blob)
 helper=code('router' if worker else 'tyrerouter',{0xa8:0x36486c0,0xa3:0x11df840,0xa4:0x107af0,0xa5:0x3647ae0})
 call(0x11e1447,pos,0x11df840)
 i=helper.index(b'\xab'*4)
 struct.pack_into('<i',helper,i,(bank-pos if installed else len(helper))-i-4)
 # Worker job bank is initialized empty. grid_native fills it per request.
 blob+=helper
 if not installed:blob+=struct.pack('<II',880,3524).ljust(130690,b'\0') if worker else b'GT99-FIELD-V1'.ljust(131072,b'\0')
 # Additional names only, preserve stock code paths
 def branch(op,dest):
  blob.extend(bytes.fromhex(op))
  blob.extend(struct.pack('<i',dest-base-len(blob)-4))
 def jump(at,old):
  i=at-0xc00
  change=b'\xe9'+struct.pack('<i',base+len(blob)-at-5)+b'\x90'*(len(old)-5)
  if installed:writes.append((i,old,change))
  else:
   assert data[i:i+len(old)]==old
   data[i:i+len(old)]=change
 original=bytes.fromhex("4d8b4e10498b7618")
 jump(0x110eca6,original)
 blob.extend(original)
 if worker:
  for token,dest in [('requires_win',0x1110709),('requires_place',0x11107db),('cars',0x110fc93),('tires_max',0x1110709),('weight_min_kg',0x11107db),('length_max_mm',0x11107db),('tuning',0x1110709),('rm_converted',0x11107db)]:
   checks=bytearray()
   # Compare only after checking token length. Wrong arity for unrelated rules falls through.
   for j,v in enumerate(token.encode()):
    checks.extend(bytes.fromhex('418079')+bytes([j,v]))
    checks.extend(bytes([0x75,(len(token)-j-1)*7+5+(6 if token!='cars' else 0)]))
   if token!='cars': checks.extend(bytes.fromhex("4883ff02 7505"))
   blob.extend(bytes.fromhex("4883fe")+bytes([len(token),0x75,len(checks)+5])+checks)
   branch('e9',dest)
  branch('e9',0x110ecae)
  # Additional predicate uses the same optional integer reader and fitted mass as weight_max_kg.
  key=base+len(blob)
  blob.extend(b'weight_min_kg')
  def emit(s):blob.extend(bytes.fromhex(s))
  jump(0x157f025,bytes.fromhex("48b96c656e6774685f6d"))
  # Register a valid key in the native unknown-key filter.
  emit('48b9');blob.extend(b'weight_m')
  emit('483308 48ba');blob.extend(b't_min_kg')
  emit('48335005 4809ca')
  branch('0f84',0x157f129)
  emit("48b96c656e6774685f6d")
  branch('e9',0x157f02f)
  setup="48c74424200d000000"
  jump(0x1580810,bytes.fromhex(setup))
  emit(setup)
  branch('4c8d0d',key)
  emit('488d4c2430 4c89fa 4d89e0')
  branch('e8',0x1580e90)
  emit('488b542430 488b4c2438 488b442440 4883fa13')
  branch('0f85',0x15808c3)
  emit('f6c101')
  # absent or heavy enough -> resume the original upper limit test
  skip=len(blob);emit('0f8400000000 803b00 740a 48394308')
  skip2=len(blob);emit('0f8d00000000')
  emit('48c7450009000000 48c745084d494e31')
  branch('e9',0x1580c39)
  for pos in [skip,skip2]:struct.pack_into('<i',blob,pos+2,len(blob)-pos-6)
  emit(setup)
  branch('e9',0x1580819)
  jump(0x1580859,bytes.fromhex('48c7450009000000'))
  emit("48c7450009000000 48c7450800000000")
  branch('e9',0x1580861)
  # Min-specific refusal. Rust string uses the game's allocator.
  message=b'Below the minimum fitted weight.'
  assert len(message)==32
  msg=base+len(blob);blob.extend(message)
  orig='498b4868498b5070'
  jump(0x1258481,bytes.fromhex(orig))
  emit('48817f084d494e31')
  other=len(blob);emit('0f8500000000')
  branch('e8',0x107b40)
  emit('b920000000 ba01000000')
  branch('e8',0x107af0)
  emit('4885c0')
  branch('0f84',0x12595e1)
  branch('488d15',msg)
  emit('0f1002 0f104a10 0f1100 0f114810 48c70620000000 48894608 48c7461020000000')
  branch('e9',0x125938b)
  struct.pack_into('<i',blob,other+2,len(blob)-other-6)
  emit(orig)
  branch('e9',0x1258489)
  # Format the additional weight row in the career restrictions vector.
  jump(0x124d634,bytes.fromhex('4c8d05adcab001'))
  blob+=code('panel',{0xb1:key,0xb2:0x1581170,0xb3:0x1147080,0xb4:0x107b40,0xb5:0x107af0,0xb6:0x2d5a0e8,0xb7:0x124d63b,0xb8:0x3647ae0})
  # Let the loose event carry a single owned string through league conversion.
  # Register this exact key alongside the known native predicates.
  win=base+len(blob)
  blob.extend(b'requires_win')
  jump(0x157ef35,bytes.fromhex('488d1544f88201'))
  emit('4883f908')
  # Same length as requires_win. No admission semantics, only the custom label.
  emit('751c 48ba');blob.extend(b'rm_conve')
  emit('483910 750d 817808');blob.extend(b'rted')
  branch('0f84',0x157f129)
  emit('4883f908')
  emit('751c 48ba');blob.extend(b'requires')
  emit('483910 750d 817808');blob.extend(b'_win')
  branch('0f84',0x157f129)
  branch('488d15',0x2dae780)
  branch('e9',0x157ef3c)
  # Native loop expects a slice of 24-byte owned strings. A type-3 property
  # owns exactly one such string at +8. Borrow that slice without copying it,
  # keeping the original native place comparator, history callback and refusal.
  jump(0x15800ec,bytes.fromhex('498b7d50498b45584c8b6118'))
  emit('4c8b6118 498b7d50 498b4558 4885c0')
  branch('0f85',0x15800f8)
  emit('49837d1011')
  branch('0f86',0x15800f8)
  emit('498b5508')
  for ix in [0,8]:
   emit('48b9');blob.extend(b'gtl-event-custom'[ix:ix+8])
   emit('48394a'+format(ix,'02x'))
   branch('0f85',0x15800f8)
  emit('807a102d')
  branch('0f85',0x15800f8)
  emit('498b4d68 498b5570')
  branch('4c8d05',win)
  emit('41b90c000000')
  branch('e8',0x1581110)
  emit('4885c0')
  branch('0f84',0x15800f8)
  emit('803803 7519 4084f6 7514 4983ff01 750e 488d7808 b801000000')
  branch('e9',0x15800f8)
  emit('b946000000')
  branch('ff15',0x3647ae0)
  # No part-tier on a custom event explicitly selects credits only.
  # Keep the normal licence fallback for every stock ID. Internal code 5
  # bypasses the part caption and part draw before its native chance table.
  jump(0x1586baa,bytes.fromhex("48ba0000000000000080"))
  emit('4883791011')
  misses=[]
  def miss(op):
   emit(op); misses.append(len(blob));emit('00000000')
  miss('0f86')
  emit('488b4108')
  for offset,prefix in [(0,b'gtl-even'),(8,b't-custom')]:
   emit('48ba');blob.extend(prefix);emit('483950'+format(offset,'02x'))
   miss('0f85')
  emit('8078102d')
  miss('0f85')
  emit('b005')
  branch('e9',0x1586c2b)
  for pos in misses:struct.pack_into('<i',blob,pos,len(blob)-pos-4)
  emit('48ba0000000000000080')
  branch('e9',0x1586bb4)
  jump(0x12558b0,bytes.fromhex('4080fd044c8b742450'))
  emit('4c8b742450 4080fd05')
  branch('0f84',0x1255920)
  emit('4080fd04')
  branch('e9',0x12558b9)
  jump(0x158869f,bytes.fromhex('0fb66b1c83fd04'))
  emit('0fb66b1c 83fd05')
  branch('0f84',0x15886b6)
  emit('83fd04')
  branch('e9',0x15886a6)
  # Only change the native fitted tuning label on marked custom events.
  marker=base+len(blob);blob.extend(b'rm_converted')
  caption=base+len(blob);blob.extend(b'Racing Modification Required')
  orig='e864abebfe'
  assert installed or data[0x124cfd7-0xc00:0x124cfdc-0xc00]==b'\xe8'+struct.pack('<i',0x107b40-0x124cfdc)
  jump(0x124cfd7,bytes.fromhex(orig))
  emit('4889d9 4c89e2')
  branch('4c8d05',marker)
  emit('41b90c000000')
  branch('e8',0x1581170)
  emit('a801')
  custom=len(blob);emit('0f8500000000')
  branch('e8',0x107b40)
  branch('e9',0x124cfdc)
  struct.pack_into('<i',blob,custom+2,len(blob)-custom-6)
  branch('e8',0x107b40)
  emit('41bf1c000000 be01000000 b91c000000 ba01000000')
  branch('e8',0x107af0)
  emit('4885c0')
  branch('0f84',0x124cae6)
  emit('4989c6 4889df')
  branch('488d15',caption)
  emit('0f1002 0f104a0c 0f1100 0f11480c 488b742450 bb1c000000')
  branch('e9',0x124d022)
 
  jump(0x12047b0,bytes.fromhex('498b462048896c2428'))
  targets={0xa1:0,0xa2:0x3647d88,0xa3:0x3648748,0xa4:0x3647d80,0xa5:0x1129310,0xaa:0x1208170,0xa6:0x1208170,0xa7:0x3648458,0xa8:0x12047b9,0xa9:0x3647ae0}
  size=len(code('worker',{}))
  targets[0xa1]=base+len(blob)+size
  back=base+len(blob)+code('worker',{}).index(bytes([0xa6])*4)+4
  blob+=code('worker',targets)
  blob+=b'GT99-WORK-V1'.ljust(65536,b'\0')
  jump(0x12082bc,bytes.fromhex('488b5424684589c1'))
  emit('488b5424684589c1')
  branch('4c8d15',back)
  emit('4c399424d83d0000')
  branch('0f85',0x12082c4)
  emit('4589c2 4183e23f 4183fa18')
  branch('0f85',0x12082c4)
  emit('4183c104')
  branch('e9',0x12082c4)
 else:
  for token,dest in [('requires_win',0x1110709),('requires_place',0x11107db),('cars',0x110fc93),('tires_max',0x1110709),('weight_min_kg',0x11107db),('length_max_mm',0x11107db),('tuning',0x1110709),('rm_converted',0x11107db),('tyres_fitted',0x11107db)]:
   checks=bytearray()
   # Compare only after checking token length. Wrong arity for unrelated rules falls through.
   for j,v in enumerate(token.encode()):
    checks.extend(bytes.fromhex('418079')+bytes([j,v]))
    checks.extend(bytes([0x75,(len(token)-j-1)*7+5+(6 if token!='cars' else 0)]))
   if token!='cars': checks.extend(bytes.fromhex("4883ff02 7505"))
   blob.extend(bytes.fromhex("4883fe")+bytes([len(token),0x75,len(checks)+5])+checks)
   branch('e9',dest)
  branch('e9',0x110ecae)
  # Additional predicate uses the same optional integer reader and fitted mass as weight_max_kg.
  key=base+len(blob)
  blob.extend(b'weight_min_kg')
  def emit(s):blob.extend(bytes.fromhex(s))
  jump(0x157f025,bytes.fromhex("48b96c656e6774685f6d"))
  # Register a valid key in the native unknown-key filter.
  emit('48b9');blob.extend(b'weight_m')
  emit('483308 48ba');blob.extend(b't_min_kg')
  emit('48335005 4809ca')
  branch('0f84',0x157f129)
  emit("48b96c656e6774685f6d")
  branch('e9',0x157f02f)
  setup="48c74424200d000000"
  # The normal and imported setup readers meet here. Keep the native grade
  # before the class cap reduces 2..5 to a single racing class. Require
  # identical axle codes. A mismatch carries zero, never the normal grade.
  exact=base+len(blob);blob.extend(b'tyres_fitted')
  jump(0x125774c,bytes.fromhex('488d8c24b8000000'))
  emit('31c0 0fb78c24fe020000 663b8c2400030000 7504 418d4501 88442449')
  emit('488d8c24b8000000')
  branch('e9',0x1257754)
  # Carry the additional byte alongside (not in place of) the cap byte.
  jump(0x1257ca7,bytes.fromhex('418886a5000000'))
  emit('418886a5000000 8a442449 418886a6000000')
  branch('e9',0x1257cae)
  jump(0x12563c8,bytes.fromhex('440fb6a9a5000000'))
  emit('440fb7a9a5000000')
  branch('e9',0x12563d0)
  jump(0x1256472,bytes.fromhex('4488ac245d010000'))
  emit('664489ac245d010000')
  branch('e9',0x125647a)
  jump(0x1580810,bytes.fromhex(setup))
  emit('48c74424200c000000')
  branch('4c8d0d',exact)
  emit('488d4c2430 4c89fa 4d89e0')
  branch('e8',0x1580e90)
  emit('488b542430 488b4c2438 488b442440 4883fa13')
  branch('0f85',0x15808c3)
  emit('f6c101 7421 0fb68b9e000000 4839c8 7415')
  emit('48c7450009000000 48c7450854595231')
  branch('e9',0x1580c39)
  emit(setup)
  branch('4c8d0d',key)
  emit('488d4c2430 4c89fa 4d89e0')
  branch('e8',0x1580e90)
  emit('488b542430 488b4c2438 488b442440 4883fa13')
  branch('0f85',0x15808c3)
  emit('f6c101')
  # absent or heavy enough -> resume the original upper limit test
  skip=len(blob);emit('0f8400000000 803b00 740a 48394308')
  skip2=len(blob);emit('0f8d00000000')
  emit('48c7450009000000 48c745084d494e31')
  branch('e9',0x1580c39)
  for pos in [skip,skip2]:struct.pack_into('<i',blob,pos+2,len(blob)-pos-6)
  emit(setup)
  branch('e9',0x1580819)
  jump(0x1580859,bytes.fromhex('48c7450009000000'))
  emit("48c7450009000000 48c7450800000000")
  branch('e9',0x1580861)
  # Min-specific refusal. Rust string uses the game's allocator.
  message=b'Below the minimum fitted weight.'
  assert len(message)==32
  msg=base+len(blob);blob.extend(message)
  wrong=base+len(blob);blob.extend(b'Fit matching tyres on both axles')
  orig='498b4868498b5070'
  jump(0x1258481,bytes.fromhex(orig))
  emit('48817f0854595231 7408 48817f084d494e31')
  other=len(blob);emit('0f8500000000')
  branch('e8',0x107b40)
  emit('b920000000 ba01000000')
  branch('e8',0x107af0)
  emit('4885c0')
  branch('0f84',0x12595e1)
  branch('488d15',msg)
  emit('48817f0854595231 7507')
  branch('488d15',wrong)
  emit('0f1002 0f104a10 0f1100 0f114810 48c70620000000 48894608 48c7461020000000')
  branch('e9',0x125938b)
  struct.pack_into('<i',blob,other+2,len(blob)-other-6)
  emit(orig)
  branch('e9',0x1258489)
  # Each row has one length byte and 31 caption bytes.
  from compounds import GRADES
  labels=base+len(blob)
  for caption_name,_ in GRADES.values():
   label=(caption_name+' (both axles)').encode()
   assert len(label)<=31
   blob.extend(bytes([len(label)])+label.ljust(31,b' '))
  # Format the additional weight row in the career restrictions vector.
  jump(0x124d634,bytes.fromhex('4c8d05adcab001'))
  blob+=code('tyrepanel',{0xbc:labels,0xbd:exact,0xb1:key,0xb2:0x1581170,0xb3:0x1147080,0xb4:0x107b40,0xb5:0x107af0,0xb6:0x2d5a0e8,0xb7:0x124d63b,0xb8:0x3647ae0})
  # Let the loose event carry a single owned string through league conversion.
  # Register this exact key alongside the known native predicates.
  win=base+len(blob)
  blob.extend(b'requires_win')
  jump(0x157ef35,bytes.fromhex('488d1544f88201'))
  emit('4883f908')
  emit('751c 48ba');blob.extend(b'tyres_fi')
  emit('483910 750d 817808');blob.extend(b'tted')
  branch('0f84',0x157f129)
  emit('4883f908')
  # Same length as requires_win. No admission semantics, only the custom label.
  emit('751c 48ba');blob.extend(b'rm_conve')
  emit('483910 750d 817808');blob.extend(b'rted')
  branch('0f84',0x157f129)
  emit('4883f908')
  emit('751c 48ba');blob.extend(b'requires')
  emit('483910 750d 817808');blob.extend(b'_win')
  branch('0f84',0x157f129)
  branch('488d15',0x2dae780)
  branch('e9',0x157ef3c)
  # Native loop expects a slice of 24-byte owned strings. A type-3 property
  # owns exactly one such string at +8. Borrow that slice without copying it,
  # keeping the original native place comparator, history callback and refusal.
  jump(0x15800ec,bytes.fromhex('498b7d50498b45584c8b6118'))
  emit('4c8b6118 498b7d50 498b4558 4885c0')
  branch('0f85',0x15800f8)
  emit('49837d1011')
  branch('0f86',0x15800f8)
  emit('498b5508')
  for ix in [0,8]:
   emit('48b9');blob.extend(b'gtl-event-custom'[ix:ix+8])
   emit('48394a'+format(ix,'02x'))
   branch('0f85',0x15800f8)
  emit('807a102d')
  branch('0f85',0x15800f8)
  emit('498b4d68 498b5570')
  branch('4c8d05',win)
  emit('41b90c000000')
  branch('e8',0x1581110)
  emit('4885c0')
  branch('0f84',0x15800f8)
  emit('803803 7519 4084f6 7514 4983ff01 750e 488d7808 b801000000')
  branch('e9',0x15800f8)
  emit('b946000000')
  branch('ff15',0x3647ae0)
  # No part-tier on a custom event explicitly selects credits only.
  # Keep the normal licence fallback for every stock ID. Internal code 5
  # bypasses the part caption and part draw before its native chance table.
  jump(0x1586baa,bytes.fromhex("48ba0000000000000080"))
  emit('4883791011')
  misses=[]
  def miss(op):
   emit(op); misses.append(len(blob));emit('00000000')
  miss('0f86')
  emit('488b4108')
  for offset,prefix in [(0,b'gtl-even'),(8,b't-custom')]:
   emit('48ba');blob.extend(prefix);emit('483950'+format(offset,'02x'))
   miss('0f85')
  emit('8078102d')
  miss('0f85')
  emit('b005')
  branch('e9',0x1586c2b)
  for pos in misses:struct.pack_into('<i',blob,pos,len(blob)-pos-4)
  emit('48ba0000000000000080')
  branch('e9',0x1586bb4)
  jump(0x12558b0,bytes.fromhex('4080fd044c8b742450'))
  emit('4c8b742450 4080fd05')
  branch('0f84',0x1255920)
  emit('4080fd04')
  branch('e9',0x12558b9)
  jump(0x158869f,bytes.fromhex('0fb66b1c83fd04'))
  emit('0fb66b1c 83fd05')
  branch('0f84',0x15886b6)
  emit('83fd04')
  branch('e9',0x15886a6)
  # Only change the native fitted tuning label on marked custom events.
  marker=base+len(blob);blob.extend(b'rm_converted')
  caption=base+len(blob);blob.extend(b'Racing Modification Required')
  orig='e864abebfe'
  assert installed or data[0x124cfd7-0xc00:0x124cfdc-0xc00]==b'\xe8'+struct.pack('<i',0x107b40-0x124cfdc)
  jump(0x124cfd7,bytes.fromhex(orig))
  emit('4889d9 4c89e2')
  branch('4c8d05',marker)
  emit('41b90c000000')
  branch('e8',0x1581170)
  emit('a801')
  custom=len(blob);emit('0f8500000000')
  branch('e8',0x107b40)
  branch('e9',0x124cfdc)
  struct.pack_into('<i',blob,custom+2,len(blob)-custom-6)
  branch('e8',0x107b40)
  emit('41bf1c000000 be01000000 b91c000000 ba01000000')
  branch('e8',0x107af0)
  emit('4885c0')
  branch('0f84',0x124cae6)
  emit('4989c6 4889df')
  branch('488d15',caption)
  emit('0f1002 0f104a0c 0f1100 0f11480c 488b742450 bb1c000000')
  branch('e9',0x124d022)
  add_rm(blob,base,jump,branch,emit,code,paints,bank if installed else None)
  suffix=base+len(blob)
  blob.extend(b' selected models')
  jump(0x124db77,bytes.fromhex('488b6810488b5818'))
  blob+=code('compact',{0xb1:marker,0xb2:0x1581170,0xb3:0x107b40,0xb4:0x107af0,0xb5:0x124dc60,0xb6:0x124dc85,0xb7:0x124db7f,0xb8:0x3647ae0,0xb9:suffix})

 if installed:
  assert len(blob)<65536
  return writes,bytes(blob)
 # read + execute only. Original game and existing sections stay in place.
 raw=(len(blob)+511)&~511
 struct.pack_into('<H',data,pe+6,10)
 struct.pack_into('<I',data,pe+80,base+((raw+4095)&~4095))
 struct.pack_into('<8sIIII12xI',data,392+40*9,b'.rival',len(blob),base,raw,len(data),0x60000020)
 return data+blob.ljust(raw,b'\0')
def add_rm(blob,base,jump,branch,emit,code,paints,bank=None):
    def here():return base+len(blob)
    def fix(i):struct.pack_into('<i',blob,i,here()-base-i-4)
    def later(op):
        emit(op+'00000000')
        return len(blob)-4
    table=bank+0x20000 if bank else here()
    if not bank:blob.extend(b'GT99-SLOT-V1'.ljust(180*192,b'\0'))
    fail=here()
    emit('4883e4f0 4883ec20 b947000000')
    branch('ff15',0x3647ae0)
    def marker(normal):
        # Last serial GTXGRID1 + two A..P nibbles. R10 becomes the validated
        # record address, R11 scratch. Leave the constructor arguments intact.
        emit('4d8b5e28 4983eb02 4983fb0f')
        branch('0f87',normal)
        emit('4d6bdb18 4d035e20 49837b280a')
        branch('0f85',normal)
        emit('4d8b5320 49bb')
        blob.extend(b'GTXGRID1')
        emit('4d391a')
        branch('0f85',normal)
        emit('450fb65a08 41c1e304 450fb65209 4501d3 4181eb51040000 4181fbb4000000')
        branch('0f83',fail)
        emit('4d69dbc0000000')
        branch('4c8d15',table)
        emit('4d01da 450fb65a01 4d395e10')
        branch('0f85',fail)
        emit('4d8b5e08 4d8b1b 4d395a04')
        branch('0f85',fail)
        # Compare the remaining identifier including GT1 numeric suffix.
        emit('4154 4d8b6610 4d8b5e08 4f8b5c23f8 4f395c22fc 415c')
        branch('0f85',fail)
    jump(0x12047b0,bytes.fromhex('498b462048896c2428'))
    emit('498b462048896c2428')
    marker(0x12047b9)
    emit('4d8b5628 49ffca 4c89542428')
    branch('e9',0x12047b9)
    jump(0x11e15a9,bytes.fromhex('486bd2384801ca'))
    blob+=code('road',{0xac:0x11e15b0})
    jump(0x1204ab5,bytes.fromhex('4889f94c89fa'))
    emit('4889f9 4c89fa')
    marker(0x1204abb)
    emit('41803a00')
    branch('0f84',0x1204abb)
    blob+=code('paint',{0xab:bank+0x29000 if bank else base+len(blob)+len(code('paint',{})),0xac:0x1204abb})
    for road,body,choices in paints:
        assert len(road)==len(body) and len(road) in (9,11) and len(choices)==2
        blob.extend(struct.pack('<B11s11s2s',len(road),road.encode(),body.encode(),choices))
    blob.append(0)
    ordinary=here()
    branch('e8',0x1208170)
    branch('e9',0x12048a8)
    jump(0x12048a3,bytes.fromhex('e8c8380000'))
    marker(ordinary)
    emit('41803a00')
    road=later('0f84')
    emit('80bc24c211000001')
    branch('0f85',fail)
    # RM selector + purchased aero only. The resolver owns engine and tyres.
    for i in (28,82):
        emit('66418b42'+format(44+i,'02x')+' 66898424')
        blob.extend(struct.pack('<I',0x11c3+i))
    branch('e8',0x1208170)
    converted=here()
    guard=later('e9')
    fix(road)
    branch('e8',0x1208170)
    fix(guard)
    marker(fail)
    emit('83bc24800c000002')
    branch('0f84',fail)
    emit('4d8b5a1c 4c399c24680d0000')
    branch('0f85',fail)
    branch('e9',0x12048a8)
    jump(0x12082bc,bytes.fromhex('488b5424684589c1'))
    emit('488b5424684589c1')
    branch('4c8d15',converted)
    emit('4c399424d83d0000')
    branch('0f85',0x12082c4)
    emit('4589c2 4183e23f 4183fa18')
    branch('0f85',fail)
    emit('4183c104')
    branch('e9',0x12082c4)
    jump(0x1204c57,bytes.fromhex('488b442448'))
    emit('488b442448')
    marker(0x1204c5c)
    emit('4c699c24a8000000dc020000 4c039c2418010000')
    # Final mass, aero when measured, and physical RM identity.
    emit('418b5220 41399384010000')
    branch('0f85',fail)
    emit('49837a2400')
    skip=later('0f84')
    emit('498b5224 49399364010000')
    branch('0f85',fail)
    fix(skip)
    emit('41803a00')
    branch('0f84',0x1204c5c)
    emit('418b13 41807a010b')
    gt2=later('0f85')
    emit('4139530c')
    branch('0f85',fail)
    emit('4883bc24800500000b')
    branch('0f85',fail)
    emit('4c8b9c2478050000 418b5217 41895307')
    branch('e9',0x1204c5c)
    fix(gt2)
    emit('83c204 4139530c')
    branch('0f85',fail)
    emit('4c8b9c2478050000 41c6430872')
    branch('e9',0x1204c5c)

