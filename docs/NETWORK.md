# Network

## Local ring (default)

Ten nodes, ports 9101-9110, bound to `127.0.0.1`. Each node holds `coins[k::10]`,
a shard of one hundred chains, so no chain is recomputed by two nodes. Nodes are
arranged in a ring: `NODE-01` peers with `NODE-10` and `NODE-02`, and so on.

Every three seconds each node sends its chain head and height to its neighbours:

```
GET /api/gossip?from=NODE-01&head=<block hash>
```

Endpoints:

| Path | Purpose |
|---|---|
| `/api/status` | node id, peers, chain count, height, head, uptime |
| `/api/peers` | current peer list |
| `/api/connect?port=9102` | add a local peer |
| `/api/gossip?from=&head=` | receive a chain head |
| `/api/log` | last 60 gossip events |

Start:

```
python code/node_ring.py --index data/index.json --count 10 --base-port 9101
```

## Two machines, one ring

Bind to all interfaces and list the remote peer explicitly:

```
# machine A (192.168.1.10)
python code/node_ring.py --host 0.0.0.0 --count 1 --base-port 9101 --peers 192.168.1.11:9101

# machine B (192.168.1.11)
python code/node_ring.py --host 0.0.0.0 --count 1 --base-port 9101 --peers 192.168.1.10:9101
```

The protocol keeps one code path for local and remote peers; only the bind
address and peer list change. Public exposure is intentionally left to the
operator: the default stays on loopback, and only chain heads should cross a
public link, never fragment contents.

## Status

The first-day ring was started and verified: ten nodes `LIVE`, each holding
100 chains, gossip advancing height within fourteen seconds of launch.
