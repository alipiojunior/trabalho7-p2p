import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.animation import FuncAnimation


def _build_nx_graph(network):
    g = nx.Graph()
    for node_id in network.nodes:
        g.add_node(node_id)
    for u, v in network.edges:
        g.add_edge(u, v)
    return g


def show_network(network, title="Topologia da Rede P2P"):
    g = _build_nx_graph(network)
    pos = nx.spring_layout(g, seed=42)

    fig, ax = plt.subplots(figsize=(10, 7))
    labels = {
        nid: f"{nid}\n({','.join(sorted(node.resources))})"
        for nid, node in network.nodes.items()
    }

    nx.draw_networkx_edges(g, pos, ax=ax, edge_color="#888888", width=1.6)
    nx.draw_networkx_nodes(
        g,
        pos,
        ax=ax,
        node_color="#74add1",
        edgecolors="#1d3557",
        node_size=1400,
    )
    nx.draw_networkx_labels(g, pos, labels=labels, ax=ax, font_size=8, font_weight="bold")

    ax.set_title(
        f"{title} ({len(network.nodes)} nos | {len(network.edges)} arestas)",
        fontsize=12,
        fontweight="bold",
    )
    ax.axis("off")
    plt.tight_layout()
    plt.show()


def animate_search(network, result, interval_ms=2000):
    g = _build_nx_graph(network)
    pos = nx.spring_layout(g, seed=42)
    nodes_order = list(g.nodes())
    edges_order = list(g.edges())

    fig, ax = plt.subplots(figsize=(10.5, 7.5))

    legend_handles = [
        mpatches.Patch(color="#d9d9d9", label="Nao visitado"),
        mpatches.Patch(color="#74add1", label="Visitado"),
        mpatches.Patch(color="#fdae61", label="Ativo na etapa"),
        mpatches.Patch(color="#2ca25f", label="Encontrado / Cache hit"),
    ]

    def update(frame_idx):
        ax.clear()
        frame = result.frames[frame_idx]
        visited = set(frame["visited_nodes"])
        active = set(frame["active_nodes"])
        found_node = frame["found_node"]
        active_edges_set = {
            tuple(sorted((u, v))) for u, v in frame["active_edges"]
        }

        node_colors = []
        for nid in nodes_order:
            if nid == found_node:
                node_colors.append("#2ca25f")
            elif nid in active:
                node_colors.append("#fdae61")
            elif nid in visited:
                node_colors.append("#74add1")
            else:
                node_colors.append("#d9d9d9")

        edge_colors = []
        edge_widths = []
        for u, v in edges_order:
            if tuple(sorted((u, v))) in active_edges_set:
                if frame["phase"] == "return":
                    edge_colors.append("#2ca25f")
                else:
                    edge_colors.append("#d73027")
                edge_widths.append(3.0)
            else:
                edge_colors.append("#bbbbbb")
                edge_widths.append(1.2)

        labels = {
            nid: f"{nid}\n({','.join(sorted(network.nodes[nid].resources))})"
            for nid in nodes_order
        }

        nx.draw_networkx_edges(
            g, pos, ax=ax, edge_color=edge_colors, width=edge_widths
        )
        nx.draw_networkx_nodes(
            g,
            pos,
            ax=ax,
            nodelist=nodes_order,
            node_color=node_colors,
            edgecolors="#222222",
            node_size=1350,
        )
        nx.draw_networkx_labels(
            g, pos, labels=labels, ax=ax, font_size=8, font_weight="bold"
        )

        ax.legend(handles=legend_handles, loc="upper left", fontsize=8)
        ax.set_title(
            f"{result.algo} | Origem: {result.start_node} | Recurso: {result.resource_id} | "
            f"TTL: {result.initial_ttl}\nEtapa {frame_idx + 1}/{len(result.frames)} - {frame['label']}",
            fontsize=10,
            fontweight="bold",
        )
        ax.axis("off")

    anim = FuncAnimation(
        fig,
        update,
        frames=len(result.frames),
        interval=interval_ms,
        repeat=False,
    )
    plt.tight_layout()
    plt.show()
    return anim