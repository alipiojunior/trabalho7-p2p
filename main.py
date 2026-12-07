import os
from p2p_network import P2PNetwork
from search_engine import VALID_ALGOS, run_search
from visualizer import animate_search, show_network


def listar_topologias(pasta="topologias"):
    if not os.path.isdir(pasta):
        return []
    return sorted(f for f in os.listdir(pasta) if f.endswith(".json"))


def carregar_topologia_interativa():
    arquivos = listar_topologias()
    print("\nTopologias disponiveis em 'topologias/':")
    for idx, nome in enumerate(arquivos, start=1):
        print(f"  {idx}. {nome}")
    escolha = input("Escolha o numero ou digite o caminho do JSON: ").strip()

    if escolha.isdigit() and 1 <= int(escolha) <= len(arquivos):
        caminho = os.path.join("topologias", arquivos[int(escolha) - 1])
    else:
        caminho = escolha

    try:
        net = P2PNetwork.from_json(caminho)
        print(
            f"\nTopologia '{caminho}' carregada e validada com sucesso "
            f"({len(net.nodes)} nos, {len(net.edges)} arestas)."
        )
        return net, caminho
    except Exception as e:
        print(f"\nFalha ao carregar '{caminho}':\n{e}")
        return None, None


def exibir_resumo(network, caminho):
    print(f"\n=== RESUMO DA REDE ({caminho}) ===")
    print(
        f"Nos: {network.num_nodes} | Arestas: {len(network.edges)} | "
        f"Vizinhos permitidos: [{network.min_neighbors}, {network.max_neighbors}]"
    )
    for nid, node in network.nodes.items():
        recursos = ", ".join(sorted(node.resources))
        vizinhos = ", ".join(node.neighbors)
        cache_str = ", ".join(f"{k}->{v}" for k, v in sorted(node.cache.items()))
        print(
            f"  {nid:4s} | Recursos: [{recursos}] | Vizinhos ({len(node.neighbors)}): [{vizinhos}]"
            + (f" | Cache: {{{cache_str}}}" if cache_str else "")
        )


def executar_busca_interativa(network):
    print("\nNos disponiveis:", ", ".join(network.nodes.keys()))
    node_id = input("No de origem (ex: n1): ").strip()
    print("Recursos disponiveis:", ", ".join(network.get_all_resources()))
    resource_id = input("Recurso a buscar (ex: r15): ").strip()
    ttl_str = input("TTL (inteiro maior que 0, ex: 4): ").strip()

    algos_ordenados = sorted(VALID_ALGOS)
    print("Algoritmos disponiveis:")
    for idx, nome in enumerate(algos_ordenados, start=1):
        print(f"  {idx}. {nome}")
    algo_in = input("Escolha o numero ou nome do algoritmo: ").strip()

    if algo_in.isdigit() and 1 <= int(algo_in) <= len(algos_ordenados):
        algo = algos_ordenados[int(algo_in) - 1]
    else:
        algo = algo_in

    try:
        ttl = int(ttl_str)
        result = run_search(network, node_id, resource_id, ttl, algo)
    except Exception as e:
        print(f"\nErro nos parametros da busca: {e}")
        return

    print("\n=== RASTRO DA EXECUCAO ===")
    for linha in result.trace:
        print(linha)

    print("\n=== METRICAS FINAIS ===")
    print(f"Encontrado: {'Sim' if result.found else 'Nao'}")
    if result.found:
        print(f"Detentor do recurso: {result.owner_node}")
        print(f"Resolvido por: {result.resolved_by} (Cache hit: {'Sim' if result.cache_hit else 'Nao'})")
    print(f"Total de mensagens trocadas: {result.total_messages}")
    print(f"Total de nos envolvidos: {result.nodes_involved}")

    ver_anim = input("\nDeseja exibir a animacao desta busca? (s/n): ").strip().lower()
    if ver_anim == "s":
        animate_search(network, result)


def main():
    caminho_padrao = os.path.join("topologias", "rede_12_nos.json")
    network = None
    caminho_atual = None

    if os.path.exists(caminho_padrao):
        network = P2PNetwork.from_json(caminho_padrao)
        caminho_atual = caminho_padrao
        print(f"Rede padrao carregada: {caminho_atual}")

    while True:
        print("\n=== SIMULADOR DE BUSCAS P2P ===")
        print(f"Rede atual: {caminho_atual or 'Nenhuma'}")
        print("1. Carregar topologia JSON")
        print("2. Exibir resumo da rede (nos, recursos, vizinhos e caches)")
        print("3. Exibir visualizacao estatica da rede")
        print("4. Executar busca (rastro + metricas + animacao)")
        print("5. Limpar todas as caches da rede")
        print("0. Sair")

        opcao = input("Opcao: ").strip()

        if opcao == "1":
            nova_rede, novo_caminho = carregar_topologia_interativa()
            if nova_rede is not None:
                network, caminho_atual = nova_rede, novo_caminho
        elif opcao == "2":
            if network:
                exibir_resumo(network, caminho_atual)
            else:
                print("Carregue uma topologia primeiro.")
        elif opcao == "3":
            if network:
                show_network(network, title=f"Topologia - {os.path.basename(caminho_atual)}")
            else:
                print("Carregue uma topologia primeiro.")
        elif opcao == "4":
            if network:
                executar_busca_interativa(network)
            else:
                print("Carregue uma topologia primeiro.")
        elif opcao == "5":
            if network:
                network.clear_all_caches()
                print("Caches de todos os nos foram limpas.")
            else:
                print("Carregue uma topologia primeiro.")
        elif opcao == "0":
            break
        else:
            print("Opcao invalida.")


if __name__ == "__main__":
    main()