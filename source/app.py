import time

import html

import numpy as np
import folium
import osmnx as ox
import streamlit as st
from streamlit_folium import st_folium

from src.dijkstra import dijkstra
from src.simulation import Simulation
from src.places import PLACES

GRAPH_FILE = "data/nhatrang_final.graphml"
MAX_SNAP_M = 200
MAX_DOTS = 1500
TICK = 0.4
SPEEDS = [1, 5, 20, 50, 100, 200]

st.set_page_config(page_title="Dijkstra – Nha Trang", layout="wide")
st.title("Mô phỏng thuật toán Dijkstra – Khu vực Nha Trang")


@st.cache_resource
def load_graph():
    G = ox.load_graphml(GRAPH_FILE)
    ids = np.array(list(G.nodes))
    lat = np.array([G.nodes[n]["y"] for n in ids])
    lon = np.array([G.nodes[n]["x"] for n in ids])
    return G, ids, lat, lon


G, NODE_IDS, NODE_LAT, NODE_LON = load_graph()


def nearest_node(lat, lon):
    d = ox.distance.great_circle(lat, lon, NODE_LAT, NODE_LON)
    i = int(np.argmin(d))
    return int(NODE_IDS[i]), float(d[i])


def make_point(lat, lon, label):
    node, snap = nearest_node(lat, lon)
    return {"lat": lat, "lon": lon, "label": label, "node": node, "snap_m": snap}


def path_latlons(edges):
    pts = []
    for u, v, k in edges:
        geom = G[u][v][k].get("geometry")
        if geom is not None:
            pts.extend((y, x) for x, y in geom.coords)
        else:
            pts.append((G.nodes[u]["y"], G.nodes[u]["x"]))
            pts.append((G.nodes[v]["y"], G.nodes[v]["x"]))
    return pts


def fmt_dist(x):
    if x is None or x == float("inf"):
        return "∞"
    return f"{x:,.1f} m"

PSEUDO = [
    "dist[mọi nút] = ∞; dist[nguồn] = 0",
    "đưa nguồn vào hàng đợi ưu tiên",
    "while hàng đợi không rỗng:",
    "    u = lấy nút có dist nhỏ nhất",
    "    nếu u là đích: dừng",
    "    với mỗi cạnh (u, v, w):",
    "        nếu dist[u] + w < dist[v]:",
    "            dist[v] = dist[u] + w; prev[v] = u",
    "dựng đường đi từ prev",
]


def pseudo_lines(ev):
    t = ev["type"]
    if t == "init":
        return {0, 1}
    if t == "select":
        return {3, 4}
    if t == "check":
        return {5, 6, 7} if ev["updated"] else {5, 6}
    return {8}


def pseudo_html(ev):
    on = pseudo_lines(ev)
    rows = []
    for i, line in enumerate(PSEUDO):
        text = html.escape(line).replace(" ", "&nbsp;")
        style = "background:rgba(255,200,0,0.35);" if i in on else ""
        rows.append(f'<div style="{style}padding:0 4px;border-radius:3px;'
                    f'white-space:nowrap;">{text}</div>')
    return ('<div style="font-family:monospace;font-size:12px;line-height:1.8;'
            'overflow-x:auto;">' + "".join(rows) + "</div>")

def sample(nodes, limit):
    nodes = sorted(nodes)
    if len(nodes) <= limit:
        return nodes, False
    stride = len(nodes) / limit
    return [nodes[int(i * stride)] for i in range(limit)], True


def add_dots(m, nodes, color, radius):
    for n in nodes:
        d = G.nodes[n]
        folium.CircleMarker([d["y"], d["x"]], radius=radius, color=color,
                            weight=0, fill=True, fill_color=color,
                            fill_opacity=0.85).add_to(m)


for key in ("start", "end", "result", "last_click", "sim"):
    st.session_state.setdefault(key, None)
st.session_state.setdefault("playing", False)
st.session_state.setdefault("advance", False)
st.session_state.setdefault("speed", 20)


def reset_result():
    st.session_state.result = None
    st.session_state.sim = None
    st.session_state.playing = False
    st.session_state.advance = False


def pick_place(which):
    name = st.session_state[f"{which}_sel"]
    if name != "—":
        lat, lon = PLACES[name]
        st.session_state[which] = make_point(lat, lon, name)
        reset_result()


def clear_all():
    st.session_state.start = None
    st.session_state.end = None
    reset_result()
    st.session_state.start_sel = "—"
    st.session_state.end_sel = "—"


def sim_next():
    st.session_state.playing = False
    sim = st.session_state.sim
    sim.next()
    st.session_state.step_slider = sim.pos


def sim_prev():
    st.session_state.playing = False
    sim = st.session_state.sim
    sim.previous()
    st.session_state.step_slider = sim.pos


def sim_reset():
    st.session_state.playing = False
    st.session_state.sim.reset()
    st.session_state.step_slider = 0


def sim_goto():
    st.session_state.playing = False
    st.session_state.sim.goto(st.session_state.step_slider)


def sim_play():
    sim = st.session_state.sim
    if sim.at_end():
        sim.reset()
        st.session_state.step_slider = 0
    st.session_state.playing = True


def sim_pause():
    st.session_state.playing = False


sim = st.session_state.sim

if sim and st.session_state.advance:
    st.session_state.advance = False
    sim.goto(sim.pos + st.session_state.speed)
    st.session_state.step_slider = sim.pos
    if sim.at_end():
        st.session_state.playing = False

left, center, right = st.columns([1.1, 3, 1.3])

with left:
    st.subheader("Chọn điểm")
    options = ["—"] + list(PLACES)
    st.selectbox("Điểm xuất phát", options, key="start_sel",
                 on_change=pick_place, args=("start",))
    st.selectbox("Điểm đích", options, key="end_sel",
                 on_change=pick_place, args=("end",))
    st.radio("Hoặc nhấp lên bản đồ để đặt:",
             ["Điểm xuất phát", "Điểm đích"], key="click_target")

    ready = st.session_state.start is not None and st.session_state.end is not None
    if st.button("Tìm đường", type="primary", disabled=not ready):
        s = st.session_state.start["node"]
        t = st.session_state.end["node"]
        res = dijkstra(G, s, t, record_steps=True)
        st.session_state.result = res
        st.session_state.sim = Simulation(res["steps"], res)
        st.session_state.step_slider = 0
        st.session_state.playing = False
        st.session_state.advance = False
        st.rerun()
    st.button("Xóa lựa chọn", on_click=clear_all)

with center:
    m = folium.Map(location=[NODE_LAT.mean(), NODE_LON.mean()],
                   zoom_start=12, tiles="OpenStreetMap")

    for name, (lat, lon) in PLACES.items():
        folium.CircleMarker([lat, lon], radius=5, color="#1f77b4",
                            fill=True, tooltip=name).add_to(m)

    truncated = False
    if sim:
        state = sim.state
        done_pts, t1 = sample(state.done, MAX_DOTS * 2 // 3)
        front_pts, t2 = sample(state.frontier, MAX_DOTS // 3)
        truncated = t1 or t2
        add_dots(m, done_pts, "#888780", 3)
        add_dots(m, front_pts, "#EF9F27", 4)
        if state.checking:
            folium.PolyLine(path_latlons([state.checking]),
                            color="#1f77b4", weight=6, opacity=0.9).add_to(m)
        if state.current is not None:
            n = G.nodes[state.current]
            folium.CircleMarker([n["y"], n["x"]], radius=8, color="#1f77b4",
                                fill=True, fill_opacity=1).add_to(m)
        final = sim.final_path()
        if final and final[1]:
            folium.PolyLine(path_latlons(final[1]),
                            color="#d62728", weight=5, opacity=0.9).add_to(m)

    for which, color in (("start", "green"), ("end", "red")):
        p = st.session_state[which]
        if p:
            folium.Marker([p["lat"], p["lon"]], tooltip=p["label"],
                          icon=folium.Icon(color=color)).add_to(m)

    returned = ["last_clicked"] if sim is None else []
    out = st_folium(m, height=560, use_container_width=True,
                    returned_objects=returned, key="map")
    click = out.get("last_clicked") if out else None
    if sim is None and click and click != st.session_state.last_click:
        st.session_state.last_click = click
        which = "start" if st.session_state.click_target == "Điểm xuất phát" else "end"
        st.session_state[which] = make_point(
            click["lat"], click["lng"], "Vị trí chọn trên bản đồ")
        reset_result()
        st.rerun()

    if sim:
        if truncated:
            st.caption(f"Bản đồ chỉ vẽ tối đa {MAX_DOTS} chấm (lấy mẫu đều).")
        c1, c2, c3, c4 = st.columns(4)
        c1.button("Reset", on_click=sim_reset, use_container_width=True)
        c2.button("Previous", on_click=sim_prev, use_container_width=True)
        if st.session_state.playing:
            c3.button("Pause", on_click=sim_pause, use_container_width=True)
        else:
            c3.button("Play", on_click=sim_play, use_container_width=True)
        c4.button("Next", on_click=sim_next, use_container_width=True)
        if sim.n > 1:
            st.slider("Bước", 0, sim.n - 1, key="step_slider", on_change=sim_goto)
        st.select_slider("Số bước mỗi lần làm mới (khi Play)",
                         options=SPEEDS, key="speed")

with right:
    st.subheader("Thông tin")
    for which, title in (("start", "Điểm xuất phát"), ("end", "Điểm đích")):
        p = st.session_state[which]
        if p:
            st.markdown(f"**{title}:** {p['label']}  \n"
                        f"Nút gần nhất: `{p['node']}` (cách {p['snap_m']:.0f} m)")
            if p["snap_m"] > MAX_SNAP_M:
                st.warning(f"{title} cách nút gần nhất hơn {MAX_SNAP_M} m.")
        else:
            st.markdown(f"**{title}:** chưa chọn")

    if sim:
        state = sim.state
        ev = state.event
        st.divider()
        st.markdown(f"**Bước:** {sim.pos + 1} / {sim.n}  \n"
                    f"**Sự kiện:** `{ev['type']}`  \n"
                    f"**Nút đang xét:** `{state.current if state.current is not None else '—'}`")
        if ev["type"] == "check":
            st.markdown(f"**Cạnh:** `{ev['from']}` → `{ev['to']}` "
                        f"({ev['weight']:.1f} m)  \n"
                        f"**Khoảng cách mới:** {fmt_dist(ev['new_dist'])}  \n"
                        f"**Khoảng cách cũ:** {fmt_dist(ev['old_dist'])}  \n"
                        f"**Cập nhật:** {'có' if ev['updated'] else 'không'}")
        st.markdown(f"**Đã xét:** {len(state.done)}  \n"
                    f"**Đang chờ:** {len(state.frontier)}")
        st.markdown(pseudo_html(ev), unsafe_allow_html=True)
        st.caption("Code thật còn bỏ qua phần tử cũ trong heap, "
                   "bỏ qua khuyên, lưu key cạnh song song.")

        if state.finished:
            st.divider()
            res = st.session_state.result
            if not res["found"]:
                st.error("Không tìm thấy đường đi giữa hai điểm.")
            else:
                st.metric("Tổng chiều dài", f"{res['length']:,.1f} m")
                st.metric("Tính theo km", f"{res['length'] / 1000:.3f} km")
                st.write(f"Số nút trên đường đi: {len(res['path_nodes'])}")

if sim and st.session_state.playing:
    time.sleep(TICK)
    st.session_state.advance = True
    st.rerun()