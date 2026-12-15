import heapq
import math

def dijkstra(G, source, target, record_steps=False):
    dist = {source: 0.0}
    prev = {}
    done = set()
    heap = [(0.0, source)]
    steps = []

    def log(type, **data):
        if record_steps:
            steps.append({"type": type, **data})

    log("init", node=source)
    log("enqueue", node=source)
    found = False
    while heap:
        log("while", size=len(heap))
        d, u = heapq.heappop(heap)
        log("pop", node=u, d=d)

        if u in done or d > dist.get(u, math.inf):
            log("stale", node=u, skip=True)
            continue
        log("stale", node=u, skip=False)

        done.add(u)
        log("done", node=u, d=d)

        if u == target:
            log("target", hit=True)
            found = True
            break
        log("target", hit=False)

        for _, v, key, data in G.out_edges(u, keys=True, data=True):
            if v == u or v in done:
                continue
            w = data["length"]
            new_d = d + w
            old_d = dist.get(v, math.inf)
            updated = new_d < old_d
            log("edge", **{"from": u, "to": v, "key": key, "weight": w})
            log("cmp", **{"from": u, "to": v, "key": key, "weight": w,
                          "new_dist": new_d,
                          "old_dist": None if old_d == math.inf else old_d,
                          "updated": updated})
            if updated:
                dist[v] = new_d
                prev[v] = (u, key)
                heapq.heappush(heap, (new_d, v))
                log("update", **{"from": u, "to": v, "key": key,
                                 "new_dist": new_d})

    log("finish", found=found)

    if not found:
        return {"found": False, "path_nodes": [], "path_edges": [],
                "length": math.inf, "steps": steps}

    nodes, edges = [target], []
    cur = target
    while cur != source:
        p, key = prev[cur]
        edges.append((p, cur, key))
        nodes.append(p)
        cur = p
    nodes.reverse()
    edges.reverse()
    return {"found": True, "path_nodes": nodes, "path_edges": edges,
            "length": dist[target], "steps": steps}