import sys, socket
def dec(ip):
    words = [ip[i:i+8] for i in range(0,32,8)]
    bytes_ = b''
    for w in words:
        bytes_ += int(w,16).to_bytes(4,'little')
    if bytes_[:12] == b'\x00'*10 + b'\xff\xff':
        return socket.inet_ntop(socket.AF_INET, bytes_[12:16])
    return socket.inet_ntop(socket.AF_INET6, bytes_)
data=sys.stdin.read().splitlines()
ext=[]
for ln in data[1:]:
    f=ln.split()
    if len(f)<4: continue
    local=f[1]; peer=f[2]; st=f[3]
    try:
        lip,lport=local.split(':'); pip,pport=peer.split(':')
        paddr=dec(pip); pport_i=int(pport,16)
    except Exception:
        continue
    if paddr.startswith('172.22.222') or paddr in ('127.0.0.1','::1') or paddr.startswith('::ffff:127'):
        continue
    if paddr in ('::','0.0.0.0') or paddr.startswith('::ffff:0'):
        continue
    ext.append(f"{paddr}:{pport_i} state={st}")
if not ext:
    print("NO EXTERNAL PEERS (100% local)")
else:
    for e in ext: print("EXTERNAL:", e)
