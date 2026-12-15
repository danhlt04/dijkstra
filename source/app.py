import json
from pathlib import Path

import numpy as np
import folium
import osmnx as ox
import requests
import streamlit as st
from streamlit_folium import st_folium
from streamlit_searchbox import st_searchbox

from src.dijkstra import dijkstra

BASE = Path(__file__).parent
GRAPH_FILE = str(BASE / "data" / "nhatrang_final.graphml")
VIEW = (BASE / "src" / "sim_view.html").read_text(encoding="utf-8")
PHOTON_URL = "https://photon.komoot.io/api/"
MAX_SEARCH_SNAP_M = 1000   # bỏ gợi ý cách nút gần nhất quá xa (đảo, ngoài biển)
# thứ tự khớp với số loại sự kiện trong sim_view.html
FIELDS = {"init": ("node",), "while": ("size",), "pop": ("node", "d"),
          "stale": ("node", "skip"), "done": ("node", "d"), "target": ("hit",),
          "edge": ("from", "to", "weight"),
          "cmp": ("from", "to", "weight", "new_dist", "old_dist", "updated"),
          "update": ("from", "to", "new_dist"), "finish": ("found",),
          "enqueue": ("node",)}
TYPES = list(FIELDS)

st.set_page_config(page_title="Dijkstra – Nha Trang", layout="wide")
st.title("Mô phỏng thuật toán Dijkstra – Khu vực Nha Trang")


@st.cache_resource
def load_graph():
    G = ox.load_graphml(GRAPH_FILE)
    ids = np.array(list(G.nodes))
    lat = np.array([G.nodes[n]["y"] for n in ids])
    lon = np.array([G.nodes[n]["x"] for n in ids])
    lengths = [d["length"] for _, _, d in G.edges(data=True)]
    max_snap = float(np.percentile(lengths, 90)) / 2
    return G, ids, lat, lon, max_snap


G, NODE_IDS, NODE_LAT, NODE_LON, MAX_SNAP_M = load_graph()
BBOX = f"{NODE_LON.min()},{NODE_LAT.min()},{NODE_LON.max()},{NODE_LAT.max()}"
CENTER = (float(NODE_LAT.mean()), float(NODE_LON.mean()))


def make_point(lat, lon, label):
    d = ox.distance.great_circle(lat, lon, NODE_LAT, NODE_LON)
    i = int(np.argmin(d))
    return {"lat": lat, "lon": lon, "label": label,
            "node": int(NODE_IDS[i]), "snap_m": float(d[i])}


@st.cache_data(ttl=3600, show_spinner=False)
def photon_query(q):
    r = requests.get(
        PHOTON_URL,
        params={"q": q, "limit": 10, "lat": CENTER[0], "lon": CENTER[1],
                "bbox": BBOX},
        headers={"User-Agent": "dijkstra-nhatrang-demo"}, timeout=8)
    r.raise_for_status()
    return r.json().get("features", [])


def search_photon(q):
    """Hàm gợi ý cho ô tìm kiếm: trả về [(nhãn, (vĩ độ, kinh độ, tên))]."""
    if not q or len(q.strip()) < 2:
        return []
    try:
        feats = photon_query(q.strip())
    except Exception:
        return []
    out, seen = [], set()
    for f in feats:
        p = f["properties"]
        name = p.get("name")
        if not name:
            continue
        x, y = f["geometry"]["coordinates"]
        if ox.distance.great_circle(y, x, NODE_LAT, NODE_LON).min() > MAX_SEARCH_SNAP_M:
            continue
        where = ", ".join(v for v in (p.get("street"), p.get("district")) if v)
        label = f"{name} – {where}" if where else name
        if label in seen:
            continue
        seen.add(label)
        out.append((label, (y, x, name)))
        if len(out) == 5:
            break
    return out


def path_latlons(edges):
    pts = []
    for u, v, k in edges:
        geom = G[u][v][k].get("geometry")
        if geom is not None:
            pts.extend([y, x] for x, y in geom.coords)
        else:
            pts += [[G.nodes[u]["y"], G.nodes[u]["x"]],
                    [G.nodes[v]["y"], G.nodes[v]["x"]]]
    return pts


def build_view(res, p1, p2):
    """Mã hóa các bước thành mảng số để gửi sang trình duyệt."""
    idx, nodes, ev = {}, [], []

    def ix(n):
        if n not in idx:
            idx[n] = len(nodes)
            nodes.append([G.nodes[n]["y"], G.nodes[n]["x"]])
        return idx[n]

    for e in res["steps"]:
        row = [TYPES.index(e["type"])]
        for k in FIELDS[e["type"]]:
            v = e[k]
            if k in ("node", "from", "to"):
                v = ix(v)
            elif isinstance(v, bool):
                v = int(v)
            elif v is None:
                v = -1
            elif isinstance(v, float):
                v = round(v, 1)
            row.append(v)
        ev.append(row)
    data = {"ev": ev, "nodes": nodes, "path": path_latlons(res["path_edges"]),
            "start": [p1["lat"], p1["lon"]], "end": [p2["lat"], p2["lon"]],
            "sn": [G.nodes[p1["node"]]["y"], G.nodes[p1["node"]]["x"]],
            "en": [G.nodes[p2["node"]]["y"], G.nodes[p2["node"]]["x"]],
            "ss": round(p1["snap_m"]), "es": round(p2["snap_m"]),
            "found": res["found"], "nPath": len(res["path_nodes"]),
            "length": round(res["length"], 1) if res["found"] else 0}
    return VIEW.replace("__DATA__", json.dumps(data, separators=(",", ":")))


for key in ("start", "end", "view", "last_click", "map_view"):
    st.session_state.setdefault(key, None)
for key in ("ver_start", "ver_end"):      # đổi số này để xóa chữ trong ô tìm kiếm
    st.session_state.setdefault(key, 0)


def clear_all():
    st.session_state.start = st.session_state.end = st.session_state.view = None
    st.session_state.ver_start += 1
    st.session_state.ver_end += 1


left, main = st.columns([1.3, 5])

with left:
    st.subheader("Chọn điểm")
    for which, title in (("start", "Điểm xuất phát"), ("end", "Điểm đích")):
        st.markdown(f"**{title}**")
        box_key = f"{which}_box_{st.session_state[f'ver_{which}']}"
        sel = st_searchbox(search_photon, placeholder="Gõ tên địa điểm...",
                           key=box_key)
        if sel and sel != st.session_state.get(f"last_{box_key}"):
            st.session_state[f"last_{box_key}"] = sel
            lat, lon, name = sel
            st.session_state[which] = make_point(lat, lon, name)
            st.session_state.view = None
    st.radio("Khi nhấp bản đồ, đặt cho:",
             ["Điểm xuất phát", "Điểm đích"], key="click_target")
    ready = st.session_state.start and st.session_state.end
    if st.button("Tìm đường", type="primary", disabled=not ready):
        s, e = st.session_state.start, st.session_state.end
        res = dijkstra(G, s["node"], e["node"], record_steps=True)
        st.session_state.view = build_view(res, s, e)
        st.rerun()
    st.button("Xóa lựa chọn", on_click=clear_all)
    for which, title in (("start", "Điểm xuất phát"), ("end", "Điểm đích")):
        p = st.session_state[which]
        if p:
            st.markdown(f"**{title}:** {p['label']}  \n"
                        f"Nút gần nhất: `{p['node']}` (cách {p['snap_m']:.0f} m)")
            if p["snap_m"] > MAX_SNAP_M:
                st.warning(f"{title} cách nút gần nhất hơn {MAX_SNAP_M:.0f} m.")
        else:
            st.markdown(f"**{title}:** chưa chọn")

with main:
    if st.session_state.view:
        st.iframe(st.session_state.view, height=700)
    else:
        view = st.session_state.map_view or {
            "center": [NODE_LAT.mean(), NODE_LON.mean()], "zoom": 12}
        m = folium.Map(location=view["center"], zoom_start=view["zoom"])
        for which, color in (("start", "green"), ("end", "red")):
            p = st.session_state[which]
            if p:
                folium.Marker([p["lat"], p["lon"]], tooltip=p["label"],
                              icon=folium.Icon(color=color)).add_to(m)
        out = st_folium(m, height=620, use_container_width=True,
                        returned_objects=["last_clicked"], key="map")
        click = out.get("last_clicked") if out else None
        if click and click != st.session_state.last_click:
            st.session_state.last_click = click
            which = "start" if st.session_state.click_target == "Điểm xuất phát" else "end"
            st.session_state[which] = make_point(
                click["lat"], click["lng"], "Vị trí chọn trên bản đồ")
            st.session_state[f"ver_{which}"] += 1   # xóa chữ cũ trong ô tìm kiếm
            st.rerun()