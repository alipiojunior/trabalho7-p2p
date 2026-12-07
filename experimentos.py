import csv
import os
import statistics
import matplotlib.pyplot as plt
import numpy as np
from p2p_network import P2PNetwork
from search_engine import run_search

os.makedirs("resultados", exist_ok=True)
os.makedirs("graficos", exist_ok=True)

ALGOS = [
    "flooding",
    "informed_flooding",
    "random_walk",
    "informed_random_walk",
]
ALGO_LABELS = {
    "flooding": "Flooding",
    "informed_flooding": "Informed\nFlooding",
    "random_walk": "Random\nWalk",
    "informed_random_walk": "Informed\nRandom Walk",
}


def gerar_carga_consultas(network, total=20):
    nodes = list(network.nodes.keys())
    all_res = network.get_all_resources()
    populares = [all_res[i % len(all_res)] for i in [2, 6, 10, 14, 17]]
    consultas = []
    for i in range(total):
        start_node = nodes[(i * 3) % len(nodes)]
        res_id = populares[i % len(populares)]
        consultas.append((start_node, res_id))
    return consultas


def experimento_comparativo_topologias():
    topologias = [
        ("12 nos", "topologias/rede_12_nos.json", 12),
        ("15 nos", "topologias/rede_15_nos.json", 15),
    ]
    resumo = []

    for nome_topo, caminho, ttl in topologias:
        net = P2PNetwork.from_json(caminho)
        consultas = gerar_carga_consultas(net, total=20)

        for algo in ALGOS:
            is_random = "random_walk" in algo
            repeticoes = 20 if is_random else 1
            totais_msgs = []
            medias_nos = []
            taxas_sucesso = []
            totais_cache_hits = []

            for rep in range(repeticoes):
                net.clear_all_caches()
                msgs_rodada = 0
                nos_rodada = []
                sucessos = 0
                hits = 0

                for idx, (origem, recurso) in enumerate(consultas):
                    seed = (rep * 100 + idx) if is_random else None
                    res = run_search(net, origem, recurso, ttl, algo, seed=seed)
                    msgs_rodada += res.total_messages
                    nos_rodada.append(res.nodes_involved)
                    if res.found:
                        sucessos += 1
                    if res.cache_hit:
                        hits += 1

                totais_msgs.append(msgs_rodada)
                medias_nos.append(statistics.mean(nos_rodada))
                taxas_sucesso.append((sucessos / len(consultas)) * 100)
                totais_cache_hits.append(hits)

            resumo.append(
                {
                    "topologia": nome_topo,
                    "algoritmo": algo,
                    "total_mensagens_20_buscas": round(statistics.mean(totais_msgs), 2),
                    "media_mensagens_por_busca": round(
                        statistics.mean(totais_msgs) / len(consultas), 2
                    ),
                    "media_nos_envolvidos": round(statistics.mean(medias_nos), 2),
                    "taxa_sucesso_pct": round(statistics.mean(taxas_sucesso), 2),
                    "media_cache_hits": round(statistics.mean(totais_cache_hits), 2),
                }
            )

    with open("resultados/resumo_algoritmos.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(resumo[0].keys()))
        writer.writeheader()
        writer.writerows(resumo)

    x = np.arange(len(ALGOS))
    width = 0.35
    vals_12 = [
        r["total_mensagens_20_buscas"]
        for r in resumo
        if r["topologia"] == "12 nos"
    ]
    vals_15 = [
        r["total_mensagens_20_buscas"]
        for r in resumo
        if r["topologia"] == "15 nos"
    ]

    fig, ax = plt.subplots(figsize=(9.5, 5.5))
    b1 = ax.bar(x - width / 2, vals_12, width, label="Rede 12 nos (TTL=12)", color="#3776ab", edgecolor="black")
    b2 = ax.bar(x + width / 2, vals_15, width, label="Rede 15 nos (TTL=15)", color="#fdae61", edgecolor="black")

    max_v = max(max(vals_12), max(vals_15))
    ax.set_ylim(0, max_v * 1.18)
    for bars in (b1, b2):
        for rect in bars:
            h = rect.get_height()
            ax.text(
                rect.get_x() + rect.get_width() / 2.0,
                h + max_v * 0.015,
                f"{h:.1f}",
                ha="center",
                va="bottom",
                fontsize=8.5,
                fontweight="bold",
            )

    ax.set_ylabel("Total de Mensagens Trocadas (20 buscas)")
    ax.set_title("Comparativo de Mensagens por Algoritmo e Topologia")
    ax.set_xticks(x)
    ax.set_xticklabels([ALGO_LABELS[a] for a in ALGOS])
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig("graficos/comparativo_algoritmos_topologias.png", dpi=150)
    plt.close()

    return resumo


def experimento_random_walk_100():
    net = P2PNetwork.from_json("topologias/rede_12_nos.json")
    origem = "n1"
    recurso = "r15"
    ttl = 15

    res_flood = run_search(net, origem, recurso, ttl, "flooding")
    execucoes = []
    for i in range(100):
        res = run_search(net, origem, recurso, ttl, "random_walk", seed=i)
        execucoes.append(
            {
                "execucao": i + 1,
                "encontrado": res.found,
                "mensagens": res.total_messages,
                "nos_envolvidos": res.nodes_involved,
            }
        )

    with open("resultados/random_walk_100.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["execucao", "encontrado", "mensagens", "nos_envolvidos"]
        )
        writer.writeheader()
        writer.writerows(execucoes)

    msgs = [e["mensagens"] for e in execucoes]
    sucessos = sum(1 for e in execucoes if e["encontrado"])
    min_m = min(msgs)
    max_m = max(msgs)
    med_m = round(statistics.mean(msgs), 2)
    desvio_m = round(statistics.stdev(msgs), 2)

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(12, 5), gridspec_kw={"width_ratios": [2.2, 1]}
    )

    xs = [e["execucao"] for e in execucoes]
    ax1.plot(xs, msgs, marker="o", markersize=3.5, linewidth=1.0, color="#3776ab", alpha=0.8, label="Random Walk (por execucao)")
    ax1.axhline(med_m, color="#d73027", linestyle="--", linewidth=2, label=f"Media RW ({med_m:.2f})")
    ax1.axhline(min_m, color="#2ca25f", linestyle=":", linewidth=1.8, label=f"Minimo RW ({min_m})")
    ax1.axhline(max_m, color="#ff7f00", linestyle=":", linewidth=1.8, label=f"Maximo RW ({max_m})")
    ax1.axhline(
        res_flood.total_messages,
        color="#6a3d9a",
        linestyle="-.",
        linewidth=1.8,
        label=f"Flooding ({res_flood.total_messages})",
    )
    ax1.set_xlabel("Execucao (1 a 100)")
    ax1.set_ylabel("Mensagens Trocadas")
    ax1.set_title("Nao Determinismo do Random Walk (100 execucoes: n1 -> r15, TTL=15)")
    ax1.legend(fontsize=8, loc="upper right")
    ax1.grid(True, linestyle="--", alpha=0.4)

    categorias = ["Min RW", "Media RW", "Max RW", "Flooding"]
    valores = [min_m, med_m, max_m, res_flood.total_messages]
    cores = ["#2ca25f", "#d73027", "#ff7f00", "#6a3d9a"]
    bars = ax2.bar(categorias, valores, color=cores, edgecolor="black")
    ax2.set_ylim(0, max(valores) * 1.2)
    for rect in bars:
        h = rect.get_height()
        ax2.text(
            rect.get_x() + rect.get_width() / 2.0,
            h + max(valores) * 0.02,
            f"{h:.1f}",
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
        )
    ax2.set_ylabel("Mensagens Trocadas")
    ax2.set_title("Resumo Estatistico")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)

    plt.tight_layout()
    plt.savefig("graficos/random_walk_100_execucoes.png", dpi=150)
    plt.close()

    return {
        "origem": origem,
        "recurso": recurso,
        "ttl": ttl,
        "min": min_m,
        "media": med_m,
        "max": max_m,
        "desvio": desvio_m,
        "sucesso_pct": sucessos,
        "flooding_msgs": res_flood.total_messages,
    }


def experimento_impacto_ttl():
    net = P2PNetwork.from_json("topologias/rede_15_nos.json")
    origem = "n1"
    recurso = "r19"
    ttls = [1, 2, 3, 4, 5, 6, 8, 10]

    flood_msgs = []
    flood_sucesso = []
    rw_msgs = []
    rw_sucesso = []

    for ttl in ttls:
        rf = run_search(net, origem, recurso, ttl, "flooding")
        flood_msgs.append(rf.total_messages)
        flood_sucesso.append(100.0 if rf.found else 0.0)

        m_list = []
        s_count = 0
        for seed in range(50):
            rrw = run_search(net, origem, recurso, ttl, "random_walk", seed=seed)
            m_list.append(rrw.total_messages)
            if rrw.found:
                s_count += 1
        rw_msgs.append(round(statistics.mean(m_list), 2))
        rw_sucesso.append(round((s_count / 50) * 100, 1))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.8))

    ax1.plot(ttls, flood_msgs, marker="s", linewidth=2, color="#d73027", label="Flooding")
    ax1.plot(ttls, rw_msgs, marker="o", linewidth=2, color="#3776ab", label="Random Walk (media 50x)")
    ax1.set_xlabel("TTL Inicial")
    ax1.set_ylabel("Mensagens Trocadas")
    ax1.set_title("Custo de Mensagens por TTL (Rede 15 nos: n1 -> r19)")
    ax1.legend()
    ax1.grid(True, linestyle="--", alpha=0.5)

    ax2.plot(ttls, flood_sucesso, marker="s", linewidth=2, color="#d73027", label="Flooding")
    ax2.plot(ttls, rw_sucesso, marker="o", linewidth=2, color="#3776ab", label="Random Walk (50x)")
    ax2.set_xlabel("TTL Inicial")
    ax2.set_ylabel("Taxa de Sucesso (%)")
    ax2.set_ylim(-5, 110)
    ax2.set_title("Taxa de Sucesso por TTL (Rede 15 nos: n1 -> r19)")
    ax2.legend()
    ax2.grid(True, linestyle="--", alpha=0.5)

    plt.tight_layout()
    plt.savefig("graficos/impacto_ttl_flooding_vs_rw.png", dpi=150)
    plt.close()

    return list(zip(ttls, flood_msgs, flood_sucesso, rw_msgs, rw_sucesso))


if __name__ == "__main__":
    resumo_topo = experimento_comparativo_topologias()
    resumo_rw = experimento_random_walk_100()
    resumo_ttl = experimento_impacto_ttl()

    print("\n=== 1. COMPARATIVO DE ALGORITMOS (CARGA DE 20 BUSCAS) ===")
    for r in resumo_topo:
        print(
            f"{r['topologia']:7s} | {r['algoritmo']:20s} | Total Msgs: {r['total_mensagens_20_buscas']:6.2f} | "
            f"Media/Busca: {r['media_mensagens_por_busca']:5.2f} | Nos: {r['media_nos_envolvidos']:5.2f} | "
            f"Sucesso: {r['taxa_sucesso_pct']:5.1f}% | Cache Hits: {r['media_cache_hits']:4.1f}"
        )

    print("\n=== 2. RANDOM WALK - 100 EXECUCOES (REDE 12 NOS: n1 -> r15, TTL=15) ===")
    print(
        f"Min: {resumo_rw['min']} | Media: {resumo_rw['media']} | Max: {resumo_rw['max']} | "
        f"Desvio Padrao: {resumo_rw['desvio']} | Sucesso: {resumo_rw['sucesso_pct']}% | "
        f"Flooding (referencia): {resumo_rw['flooding_msgs']} msgs"
    )

    print("\n=== 3. IMPACTO DO TTL (REDE 15 NOS: n1 -> r19) ===")
    for ttl, fm, fs, rwm, rws in resumo_ttl:
        print(
            f"TTL {ttl:2d} | Flooding: {fm:4d} msgs ({fs:5.1f}%) | "
            f"Random Walk: {rwm:5.2f} msgs ({rws:5.1f}%)"
        )

    print("\nGraficos salvos na pasta graficos/ e CSVs na pasta resultados/.")