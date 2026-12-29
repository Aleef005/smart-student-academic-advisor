"""Module 8: Interactive Knowledge Graph Visualization (NetworkX + Plotly)."""

from __future__ import annotations

from typing import Dict, List

import networkx as nx
import plotly.graph_objects as go
import streamlit as st

from core.knowledge_representation import humanize
from database.db_manager import DatabaseManager
from modules.ui_helpers import render_hero, render_pills


NODE_COLORS: Dict[str, str] = {
    "Language": "#2563EB",        # Royal Blue
    "Subject": "#0D9488",         # Teal
    "Skill": "#7C3AED",           # Violet
    "Specialization": "#059669",  # Emerald
    "Career": "#D97706",          # Amber
    "Concept": "#64748B",         # Slate
}


def render(db: DatabaseManager) -> None:
    render_hero(
        "Knowledge Graph Visualization",
        "Explore the semantic network linking Programming Languages, Academic Subjects, "
        "Technical Skills, Specializations, and Career Paths. Zoom, pan, filter relationships, "
        "and inspect any concept node in detail.",
        badge="Module 8 • NetworkX + Plotly",
    )

    kb = db.load_domain_kb()
    edges = kb.to_semantic_edges()

    # Controls
    c1, c2, c3 = st.columns([1.4, 1.4, 1])
    all_relations = sorted({e.relation for e in edges})
    with c1:
        selected_rels = st.multiselect("Relationship Types", all_relations, default=all_relations)
    all_types = sorted({e.source_type for e in edges} | {e.target_type for e in edges})
    with c2:
        selected_types = st.multiselect("Node Categories", all_types, default=all_types)
    with c3:
        layout_choice = st.selectbox("Graph Layout", ["Spring Force", "Kamada-Kawai", "Circular", "Shell"])

    # Build directed NetworkX graph
    G = nx.DiGraph()
    for e in edges:
        if e.relation not in selected_rels:
            continue
        if e.source_type not in selected_types or e.target_type not in selected_types:
            continue
        if e.source not in G:
            G.add_node(e.source, node_type=e.source_type, label=humanize(e.source))
        if e.target not in G:
            G.add_node(e.target, node_type=e.target_type, label=humanize(e.target))
        G.add_edge(e.source, e.target, relation=e.relation, description=e.description)

    if G.number_of_nodes() == 0:
        st.warning("No nodes match the selected filters. Select at least one relationship and node category.")
        return

    # Compute layout
    if layout_choice == "Kamada-Kawai":
        try:
            pos = nx.kamada_kawai_layout(G)
        except ImportError:
            st.info("Kamada-Kawai layout requires `scipy`; falling back to Spring Force layout.")
            pos = nx.spring_layout(G, k=1.15, iterations=80, seed=42)
    elif layout_choice == "Circular":
        pos = nx.circular_layout(G)
    elif layout_choice == "Shell":
        shells: Dict[str, List[str]] = {}
        for n, data in G.nodes(data=True):
            shells.setdefault(data.get("node_type", "Concept"), []).append(n)
        pos = nx.shell_layout(G, nlist=list(shells.values()))
    else:
        pos = nx.spring_layout(G, k=1.15, iterations=80, seed=42)

    # Edge line traces + midpoint hover labels
    edge_x, edge_y = [], []
    mid_x, mid_y, mid_text = [], [], []
    annotations = []

    for u, v, data in G.edges(data=True):
        x0, y0 = pos[u]
        x1, y1 = pos[v]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])
        mid_x.append((x0 + x1) / 2.0)
        mid_y.append((y0 + y1) / 2.0)
        rel_human = humanize(data.get("relation", "related"))
        mid_text.append(f"{humanize(u)} → <b>{rel_human}</b> → {humanize(v)}")
        annotations.append(
            dict(
                ax=x0,
                ay=y0,
                x=x1,
                y=y1,
                xref="x",
                yref="y",
                axref="x",
                ayref="y",
                showarrow=True,
                arrowhead=2,
                arrowsize=1.0,
                arrowwidth=1.0,
                arrowcolor="#94A3B8",
                standoff=12,
                startstandoff=12,
            )
        )

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=edge_x,
            y=edge_y,
            mode="lines",
            line=dict(width=1.2, color="#CBD5E1"),
            hoverinfo="none",
            showlegend=False,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=mid_x,
            y=mid_y,
            mode="markers",
            marker=dict(size=6, color="rgba(148,163,184,0.35)"),
            hoverinfo="text",
            hovertext=mid_text,
            showlegend=False,
        )
    )

    # Group nodes by category for colored legend entries
    grouped_nodes: Dict[str, List[str]] = {}
    for n, data in G.nodes(data=True):
        ntype = data.get("node_type", "Concept")
        grouped_nodes.setdefault(ntype, []).append(n)

    for ntype, nodes in sorted(grouped_nodes.items()):
        nx_vals = [pos[n][0] for n in nodes]
        ny_vals = [pos[n][1] for n in nodes]
        labels = [humanize(n) for n in nodes]
        sizes = [18 + min(18, G.degree(n) * 3) for n in nodes]
        hovers = [
            f"<b>{humanize(n)}</b><br>"
            f"Category: {ntype}<br>"
            f"Connections: {G.degree(n)} (in: {G.in_degree(n)}, out: {G.out_degree(n)})"
            for n in nodes
        ]
        fig.add_trace(
            go.Scatter(
                x=nx_vals,
                y=ny_vals,
                mode="markers+text",
                name=ntype,
                text=labels,
                textposition="top center",
                textfont=dict(size=10, color="#1E293B"),
                hoverinfo="text",
                hovertext=hovers,
                marker=dict(
                    size=sizes,
                    color=NODE_COLORS.get(ntype, "#64748B"),
                    line=dict(width=2, color="#FFFFFF"),
                ),
            )
        )

    fig.update_layout(
        title=f"Interactive Semantic Knowledge Graph ({G.number_of_nodes()} nodes, {G.number_of_edges()} edges)",
        title_font=dict(size=15, color="#0F172A"),
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="center", x=0.5),
        hovermode="closest",
        margin=dict(b=15, l=10, r=10, t=60),
        annotations=annotations,
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        plot_bgcolor="#F8FAFC",
        paper_bgcolor="#FFFFFF",
        height=600,
        dragmode="pan",
    )

    st.plotly_chart(fig, width="stretch", config={"scrollZoom": True, "displaylogo": False})

    # Node Inspector (replaces click-state dependency reliably across Streamlit versions)
    st.markdown('<div class="section-title">Node Inspector & Path Explorer</div>', unsafe_allow_html=True)
    sorted_nodes = sorted(G.nodes(), key=lambda n: humanize(n))
    ic1, ic2 = st.columns([1.2, 1.8])
    with ic1:
        selected_node = st.selectbox(
            "Inspect Concept Node:",
            options=sorted_nodes,
            format_func=lambda n: f"{humanize(n)} ({G.nodes[n].get('node_type', 'Concept')})",
        )
        ntype = G.nodes[selected_node].get("node_type", "Concept")
        st.markdown(
            f"""
            <div class="info-card">
                <h4>{humanize(selected_node)}</h4>
                <p><b>Category:</b> {render_pills([ntype], 'blue')}<br/>
                <b>Incoming Links:</b> {G.in_degree(selected_node)} &nbsp;|&nbsp;
                <b>Outgoing Links:</b> {G.out_degree(selected_node)}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with ic2:
        out_edges = list(G.out_edges(selected_node, data=True))
        in_edges = list(G.in_edges(selected_node, data=True))
        st.markdown("**Outgoing Relationships (Source → Target)**")
        if out_edges:
            for _, target, ed in out_edges:
                st.write(f"• **{humanize(selected_node)}** —`{humanize(ed['relation'])}`→ **{humanize(target)}** ({ed.get('description', '')})")
        else:
            st.caption("No outgoing relationships.")

        st.markdown("**Incoming Relationships (Source → Target)**")
        if in_edges:
            for src, _, ed in in_edges:
                st.write(f"• **{humanize(src)}** —`{humanize(ed['relation'])}`→ **{humanize(selected_node)}** ({ed.get('description', '')})")
        else:
            st.caption("No incoming relationships.")

    # Shortest semantic chain finder
    with st.expander("🧭 Discover Multi-Hop Semantic Path Between Two Concepts"):
        pc1, pc2, pc3 = st.columns([1.2, 1.2, 0.8])
        src_node = pc1.selectbox("Start Concept", sorted_nodes, index=0, key="path_src", format_func=humanize)
        dst_node = pc2.selectbox("End Concept", sorted_nodes, index=min(5, len(sorted_nodes) - 1), key="path_dst", format_func=humanize)
        if pc3.button("Find Path", width="stretch"):
            try:
                path = nx.shortest_path(G, source=src_node, target=dst_node)
                chain_parts = []
                for i in range(len(path) - 1):
                    rel = humanize(G[path[i]][path[i + 1]]["relation"])
                    chain_parts.append(f"**{humanize(path[i])}** —`{rel}`→")
                chain_parts.append(f"**{humanize(path[-1])}**")
                st.success(" ".join(chain_parts))
            except nx.NetworkXNoPath:
                st.warning(f"No directed path exists from {humanize(src_node)} to {humanize(dst_node)}.")
