# -*- coding: utf-8 -*-
"""
ARCHIVE CHAIN - ten-node ring.

Default: ten nodes on 127.0.0.1, ports 9101-9110, ring topology, gossip every 3 s.
Remote: --host 0.0.0.0 --peers 10.0.0.2:9101,10.0.0.3:9102   (two machines, one ring)

Each node holds a sharded view of the index (coins[k::N]) so the same data is never
computed twice.
"""
import os
import json
import time
import argparse
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

STATE = {'started': time.time(), 'nodes': {}, 'log': []}
CFG = {'host': '127.0.0.1', 'base_port': 9101, 'count': 10, 'peers': []}


def build_nodes(index_path, count):
    coins = json.load(open(index_path, encoding='utf-8'))['coins']
    for k in range(count):
        port = CFG['base_port'] + k
        view = coins[k::count]
        head = max(view, key=lambda c: c['created']) if view else None
        STATE['nodes'][port] = {'node_id': 'NODE-%02d' % (k + 1), 'port': port, 'peers': [],
                                'coins': len(view), 'height': 0,
                                'head': head['genesis_hash'] if head else '0' * 64, 'seen': {}}


def make_handler(port):
    class H(BaseHTTPRequestHandler):
        def _send(self, obj, code=200):
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

        def do_GET(self):
            u = urlparse(self.path)
            q = parse_qs(u.query)
            node = STATE['nodes'][port]
            if u.path == '/api/status':
                self._send({'node_id': node['node_id'], 'port': port, 'peers': node['peers'],
                            'coins': node['coins'], 'height': node['height'], 'head': node['head'],
                            'uptime_sec': int(time.time() - STATE['started'])})
            elif u.path == '/api/peers':
                self._send({'node_id': node['node_id'], 'peers': node['peers']})
            elif u.path == '/api/connect':
                target = int(q.get('port', ['0'])[0])
                if target in STATE['nodes'] and target != port and target not in node['peers']:
                    node['peers'].append(target)
                    STATE['log'].append('%s -> %d' % (node['node_id'], target))
                self._send({'ok': True, 'peers': node['peers']})
            elif u.path == '/api/gossip':
                head, src = q.get('head', [''])[0], q.get('from', [''])[0]
                if head:
                    node['seen'][src] = head
                    node['height'] = max(node['height'], len(node['seen']))
                self._send({'ok': True, 'known_heads': len(node['seen'])})
            elif u.path == '/api/log':
                self._send({'log': STATE['log'][-60:]})
            else:
                self._send({'error': 'not found'}, 404)
    return H


def serve(port):
    ThreadingHTTPServer((CFG['host'], port), make_handler(port)).serve_forever()


def gossip_loop():
    import urllib.request
    while True:
        time.sleep(3)
        for port, node in list(STATE['nodes'].items()):
            for peer in node['peers']:
                try:
                    urllib.request.urlopen('http://127.0.0.1:%d/api/gossip?from=%s&head=%s' %
                                           (peer, node['node_id'], node['head']), timeout=1).read()
                except Exception:
                    pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--index', default='./chains/index.json')
    ap.add_argument('--host', default='127.0.0.1')
    ap.add_argument('--base-port', type=int, default=9101)
    ap.add_argument('--count', type=int, default=10)
    ap.add_argument('--peers', default='')
    a = ap.parse_args()
    CFG.update(host=a.host, base_port=a.base_port, count=a.count)
    if a.peers:
        CFG['peers'] = [p.strip() for p in a.peers.split(',') if p.strip()]

    build_nodes(a.index, CFG['count'])
    for k in range(CFG['count']):
        threading.Thread(target=serve, args=(CFG['base_port'] + k,), daemon=True).start()

    ports = sorted(STATE['nodes'])
    if CFG['peers']:
        for p in ports:
            STATE['nodes'][p]['peers'] = list(CFG['peers'])
    else:
        for i, p in enumerate(ports):
            STATE['nodes'][p]['peers'] = [ports[(i - 1) % len(ports)], ports[(i + 1) % len(ports)]]
    threading.Thread(target=gossip_loop, daemon=True).start()
    print('ring up: %s:%d-%d, %d nodes' % (CFG['host'], CFG['base_port'],
                                          CFG['base_port'] + CFG['count'] - 1, CFG['count']), flush=True)
    while True:
        time.sleep(1)


if __name__ == '__main__':
    main()
