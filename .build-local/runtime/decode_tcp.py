import sys, socket
def dec(ip):
    if len(ip)==8:           # /proc/net/tcp IPv4: 32-bit LE
        return socket.inet_ntop(socket.AF_INET, int(ip,16).to_bytes(4,'little'))
    if len(ip)==32:         # /proc/net/tcp6
        words=[ip[i:i+8] for i in range(0,32,8)]
        b=b''.join(int(w,16).to_bytes(4,'little') for w in words)
        if b[:12]==b'\x00'*10+b'\xff\xff':
            return socket.inet_ntop(socket.AF_INET,b[12:16])
        return socket.inet_ntop(socket.AF_INET6,b)
    return ip
def main():
    data=sys.stdin.read().splitlines()
    ext=[]
    for ln in data:
        f=ln.split()
        # header line: st local_address rem_address ...
        if len(f)<4 or f[0]=='sl': continue
        try:
            local=f[1]; peer=f[2]; st=f[3]
            lip,lport=local.split(':'); pip,pport=peer.split(':')
            paddr=dec(pip); pport_i=int(pport,16)
        except Exception:
            continue
        if paddr.startswith('172.22.222') or paddr in ('127.0.0.1','::1') or paddr.startswith('::ffff:127'):
            continue
        if paddr in ('::','0.0.0.0','127.0.0.1') or paddr.startswith('::ffff:0'):
            continue
        if paddr=='' or paddr.startswith('::'):
            continue
        ext.append(f"{paddr}:{pport_i} state={st}")
    if not ext:
        print("NO EXTERNAL PEERS (100% local)")
    else:
        for e in sorted(set(ext)): print("EXTERNAL:", e)
main()
