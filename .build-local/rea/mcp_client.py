#!/usr/bin/env python3
"""Minimal MCP stdio client for REA.

Usage:
  mcp_client.py call <tool> '<json-args>'            # fresh server, one call (stateless tools)
  mcp_client.py session '<json-array-of-calls>'       # persistent connection, sequential calls
  mcp_client.py probe <tool>                          # print input schema

Each call object: {"name": "...", "arguments": {...}, "timeout": seconds}
"""
import json, os, subprocess, sys, threading, time, queue

REPO = os.path.expanduser("~/rea")
ENTRY = ["/opt/homebrew/bin/node", os.path.join(REPO, "scripts/rea.mjs"), "mcp"]
ENV = dict(os.environ)
ENV.setdefault("GHIDRA_INSTALL_DIR", "/opt/homebrew/opt/ghidra/libexec")
ENV["JAVA_HOME"] = "/opt/homebrew/opt/openjdk@25/libexec/openjdk.jdk/Contents/Home"
ENV["PATH"] = ENV["JAVA_HOME"] + "/bin:" + ENV.get("PATH","")

def read_thread(proc, outq):
    for line in proc.stdout:
        line = line.strip()
        if not line:
            continue
        try:
            outq.put(json.loads(line))
        except Exception:
            outq.put({"_raw": line})
    proc.stdout.close()

def start():
    proc = subprocess.Popen(ENTRY, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, env=ENV, text=True, bufsize=1)
    q = queue.Queue()
    threading.Thread(target=read_thread, args=(proc, q), daemon=True).start()
    return proc, q

def send(proc, obj):
    proc.stdin.write(json.dumps(obj) + "\n")
    proc.stdin.flush()

def recv(q, timeout=60.0, want_id=None):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            msg = q.get(timeout=max(0.1, deadline - time.time()))
        except queue.Empty:
            continue
        if want_id is not None and msg.get("id") != want_id:
            continue
        return msg
    raise TimeoutError("no response for id=%s within %.0fs" % (want_id, timeout))

def handshake(proc, q):
    send(proc, {"jsonrpc":"2.0","method":"initialize",
        "params":{"protocolVersion":"2024-11-05","capabilities":{},
                 "clientInfo":{"name":"rea-client","version":"1.0"}},"id":1})
    r = recv(q, 90.0, want_id=1)
    send(proc, {"jsonrpc":"2.0","method":"notifications/initialized","params":{}})
    return r

def call(proc, q, name, args=None, timeout=300.0, cid=2):
    args = args or {}
    send(proc, {"jsonrpc":"2.0","method":"tools/call",
        "params":{"name":name,"arguments":args},"id":cid})
    return recv(q, timeout, want_id=cid)

def main():
    mode = sys.argv[1]
    if mode == "probe":
        proc, q = start()
        try:
            handshake(proc, q)
            send(proc, {"jsonrpc":"2.0","method":"tools/list","id":5})
            r = recv(q, 60, 5)
            tools = r.get("result",{}).get("tools",[])
            for t in tools:
                if t["name"] == sys.argv[2]:
                    print(json.dumps(t, indent=2))
                    return
            print("tool not found:", sys.argv[2])
        finally:
            proc.terminate()
        return
    if mode == "call":
        name = sys.argv[2]
        args = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
        proc, q = start()
        try:
            handshake(proc, q)
            r = call(proc, q, name, args, timeout=float(os.environ.get("TOOL_TIMEOUT","300")))
            print(json.dumps(r, indent=2, ensure_ascii=False))
        finally:
            proc.terminate()
        return
    if mode == "session":
        calls = json.loads(sys.argv[2])
        proc, q = start()
        try:
            handshake(proc, q)
            out = []
            cid = 10
            for c in calls:
                name = c["name"]
                args = c.get("arguments", {})
                to = float(c.get("timeout", os.environ.get("TOOL_TIMEOUT","300")))
                sys.stderr.write("[call %d] %s %s\n" % (cid, name, json.dumps(args)[:120]))
                sys.stderr.flush()
                t0 = time.time()
                try:
                    r = call(proc, q, name, args, timeout=to, cid=cid)
                    out.append({"id":cid,"ok":True,"secs":round(time.time()-t0,1),"result":r})
                except Exception as e:
                    out.append({"id":cid,"ok":False,"error":str(e),"secs":round(time.time()-t0,1)})
                cid += 1
            sys.stderr.write("[done] %d calls\n" % len(calls))
            print(json.dumps(out, indent=2, ensure_ascii=False))
        finally:
            proc.terminate()
        return
    print(__doc__)

if __name__ == "__main__":
    main()
