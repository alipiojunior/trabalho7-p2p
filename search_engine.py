import random
from dataclasses import dataclass, field


VALID_ALGOS = {
    "flooding",
    "informed_flooding",
    "random_walk",
    "informed_random_walk",
}


@dataclass
class SearchResult:
    algo: str
    start_node: str
    resource_id: str
    initial_ttl: int
    found: bool
    owner_node: str = None
    resolved_by: str = None
    cache_hit: bool = False
    total_messages: int = 0
    nodes_involved: int = 0
    visited_nodes: list = field(default_factory=list)
    trace: list = field(default_factory=list)
    frames: list = field(default_factory=list)


def _record_return_path(
    network,
    path,
    resource_id,
    owner_node,
    use_cache,
    trace,
    frames,
    visited_nodes,
):
    return_messages = 0
    if len(path) <= 1:
        return return_messages

    for idx in range(len(path) - 1, 0, -1):
        src = path[idx]
        dst = path[idx - 1]
        return_messages += 1
        visited_nodes.add(dst)
        if use_cache:
            network.nodes[dst].cache[resource_id] = owner_node
            trace.append(
                f"[RETORNO] {src} -> {dst} | Recurso '{resource_id}' em '{owner_node}' (cache de {dst} atualizada)"
            )
        else:
            trace.append(
                f"[RETORNO] {src} -> {dst} | Recurso '{resource_id}' em '{owner_node}'"
            )
        frames.append(
            {
                "phase": "return",
                "active_nodes": [dst],
                "active_edges": [(src, dst)],
                "visited_nodes": sorted(visited_nodes),
                "found_node": path[-1],
                "label": f"Retorno: {src} -> {dst} (recurso em {owner_node})",
            }
        )
    return return_messages


def _run_flooding(network, start_node, resource_id, ttl, use_cache, algo):
    trace = [
        f"[INICIO] Algoritmo: {algo} | Origem: {start_node} | Recurso: {resource_id} | TTL: {ttl}"
    ]
    visited_nodes = {start_node}
    frames = [
        {
            "phase": "start",
            "active_nodes": [start_node],
            "active_edges": [],
            "visited_nodes": [start_node],
            "found_node": None,
            "label": f"Inicio em {start_node} (TTL={ttl})",
        }
    ]

    origin = network.nodes[start_node]
    if resource_id in origin.resources:
        trace.append(f"[ENCONTRADO] Recurso '{resource_id}' ja pertence ao no de origem '{start_node}'.")
        frames.append(
            {
                "phase": "found",
                "active_nodes": [start_node],
                "active_edges": [],
                "visited_nodes": [start_node],
                "found_node": start_node,
                "label": f"Encontrado localmente em {start_node}",
            }
        )
        return SearchResult(
            algo=algo,
            start_node=start_node,
            resource_id=resource_id,
            initial_ttl=ttl,
            found=True,
            owner_node=start_node,
            resolved_by=start_node,
            cache_hit=False,
            total_messages=0,
            nodes_involved=1,
            visited_nodes=[start_node],
            trace=trace,
            frames=frames,
        )

    if use_cache and resource_id in origin.cache:
        owner = origin.cache[resource_id]
        trace.append(
            f"[CACHE HIT] No '{start_node}' ja possui '{resource_id}' na cache local (detentor: '{owner}')."
        )
        frames.append(
            {
                "phase": "found",
                "active_nodes": [start_node],
                "active_edges": [],
                "visited_nodes": [start_node],
                "found_node": start_node,
                "label": f"Cache hit na origem {start_node} (detentor: {owner})",
            }
        )
        return SearchResult(
            algo=algo,
            start_node=start_node,
            resource_id=resource_id,
            initial_ttl=ttl,
            found=True,
            owner_node=owner,
            resolved_by=start_node,
            cache_hit=True,
            total_messages=0,
            nodes_involved=1,
            visited_nodes=[start_node],
            trace=trace,
            frames=frames,
        )

    total_messages = 0
    seen_query = {start_node}
    current_wave = [(start_node, None, ttl, [start_node])]
    round_num = 0
    found_info = None

    while current_wave and found_info is None:
        round_num += 1
        next_wave = []
        round_edges = []
        round_active = set()

        for curr_id, sender_id, curr_ttl, path in current_wave:
            if curr_ttl <= 0:
                trace.append(
                    f"[TTL=0] No '{curr_id}' atingiu TTL 0 e encerrou o encaminhamento."
                )
                continue

            neighbors = [n for n in network.nodes[curr_id].neighbors if n != sender_id]
            for nb in neighbors:
                new_ttl = curr_ttl - 1
                total_messages += 1
                visited_nodes.add(nb)
                round_edges.append((curr_id, nb))
                round_active.add(nb)
                trace.append(
                    f"[RONDA {round_num}] {curr_id} -> {nb} | TTL restante: {new_ttl}"
                )

                if nb in seen_query:
                    trace.append(
                        f"  -> No '{nb}' ja processou esta consulta e descartou a copia."
                    )
                    continue

                seen_query.add(nb)
                new_path = path + [nb]
                nb_node = network.nodes[nb]

                if resource_id in nb_node.resources:
                    trace.append(
                        f"[ENCONTRADO] No '{nb}' possui o recurso '{resource_id}' (TTL restante: {new_ttl})."
                    )
                    if found_info is None:
                        found_info = (nb, nb, False, new_path)
                elif use_cache and resource_id in nb_node.cache:
                    owner = nb_node.cache[resource_id]
                    trace.append(
                        f"[CACHE HIT] No '{nb}' conhece a localizacao de '{resource_id}' em '{owner}' (TTL restante: {new_ttl})."
                    )
                    if found_info is None:
                        found_info = (owner, nb, True, new_path)
                else:
                    if new_ttl > 0:
                        next_wave.append((nb, curr_id, new_ttl, new_path))
                    else:
                        trace.append(
                            f"[TTL=0] Mensagem chegou a '{nb}' com TTL 0; encaminhamento interrompido."
                        )

        if round_edges:
            frames.append(
                {
                    "phase": "search",
                    "active_nodes": sorted(round_active),
                    "active_edges": round_edges,
                    "visited_nodes": sorted(visited_nodes),
                    "found_node": found_info[1] if found_info else None,
                    "label": f"Ronda {round_num} | Mensagens acumuladas: {total_messages}",
                }
            )

        current_wave = next_wave

    if found_info is not None:
        owner, resolved_by, cache_hit, found_path = found_info
        return_msgs = _record_return_path(
            network,
            found_path,
            resource_id,
            owner,
            use_cache,
            trace,
            frames,
            visited_nodes,
        )
        total_messages += return_msgs
        trace.append(
            f"[FIM] Recurso '{resource_id}' encontrado em '{owner}'. Total de mensagens: {total_messages} | Nos envolvidos: {len(visited_nodes)}"
        )
        return SearchResult(
            algo=algo,
            start_node=start_node,
            resource_id=resource_id,
            initial_ttl=ttl,
            found=True,
            owner_node=owner,
            resolved_by=resolved_by,
            cache_hit=cache_hit,
            total_messages=total_messages,
            nodes_involved=len(visited_nodes),
            visited_nodes=sorted(visited_nodes),
            trace=trace,
            frames=frames,
        )

    trace.append(
        f"[FIM] Recurso '{resource_id}' NAO encontrado dentro do TTL={ttl}. Total de mensagens: {total_messages} | Nos envolvidos: {len(visited_nodes)}"
    )
    frames.append(
        {
            "phase": "not_found",
            "active_nodes": [],
            "active_edges": [],
            "visited_nodes": sorted(visited_nodes),
            "found_node": None,
            "label": f"Nao encontrado (TTL esgotado) | Mensagens: {total_messages}",
        }
    )
    return SearchResult(
        algo=algo,
        start_node=start_node,
        resource_id=resource_id,
        initial_ttl=ttl,
        found=False,
        total_messages=total_messages,
        nodes_involved=len(visited_nodes),
        visited_nodes=sorted(visited_nodes),
        trace=trace,
        frames=frames,
    )


def _run_random_walk(network, start_node, resource_id, ttl, use_cache, algo, seed=None):
    rng = random.Random(seed) if seed is not None else random
    trace = [
        f"[INICIO] Algoritmo: {algo} | Origem: {start_node} | Recurso: {resource_id} | TTL: {ttl}"
    ]
    visited_nodes = {start_node}
    frames = [
        {
            "phase": "start",
            "active_nodes": [start_node],
            "active_edges": [],
            "visited_nodes": [start_node],
            "found_node": None,
            "label": f"Inicio em {start_node} (TTL={ttl})",
        }
    ]

    origin = network.nodes[start_node]
    if resource_id in origin.resources:
        trace.append(f"[ENCONTRADO] Recurso '{resource_id}' ja pertence ao no de origem '{start_node}'.")
        frames.append(
            {
                "phase": "found",
                "active_nodes": [start_node],
                "active_edges": [],
                "visited_nodes": [start_node],
                "found_node": start_node,
                "label": f"Encontrado localmente em {start_node}",
            }
        )
        return SearchResult(
            algo=algo,
            start_node=start_node,
            resource_id=resource_id,
            initial_ttl=ttl,
            found=True,
            owner_node=start_node,
            resolved_by=start_node,
            cache_hit=False,
            total_messages=0,
            nodes_involved=1,
            visited_nodes=[start_node],
            trace=trace,
            frames=frames,
        )

    if use_cache and resource_id in origin.cache:
        owner = origin.cache[resource_id]
        trace.append(
            f"[CACHE HIT] No '{start_node}' ja possui '{resource_id}' na cache local (detentor: '{owner}')."
        )
        frames.append(
            {
                "phase": "found",
                "active_nodes": [start_node],
                "active_edges": [],
                "visited_nodes": [start_node],
                "found_node": start_node,
                "label": f"Cache hit na origem {start_node} (detentor: {owner})",
            }
        )
        return SearchResult(
            algo=algo,
            start_node=start_node,
            resource_id=resource_id,
            initial_ttl=ttl,
            found=True,
            owner_node=owner,
            resolved_by=start_node,
            cache_hit=True,
            total_messages=0,
            nodes_involved=1,
            visited_nodes=[start_node],
            trace=trace,
            frames=frames,
        )

    total_messages = 0
    curr_id = start_node
    prev_id = None
    remaining_ttl = ttl
    path = [start_node]
    step = 0

    while remaining_ttl > 0:
        step += 1
        neighbors = network.nodes[curr_id].neighbors
        candidates = [n for n in neighbors if n != prev_id]
        if not candidates:
            candidates = neighbors

        nxt = rng.choice(candidates)
        remaining_ttl -= 1
        total_messages += 1
        visited_nodes.add(nxt)
        path.append(nxt)
        trace.append(f"[SALTO {step}] {curr_id} -> {nxt} | TTL restante: {remaining_ttl}")

        nxt_node = network.nodes[nxt]
        if resource_id in nxt_node.resources:
            trace.append(
                f"[ENCONTRADO] No '{nxt}' possui o recurso '{resource_id}' (TTL restante: {remaining_ttl})."
            )
            frames.append(
                {
                    "phase": "found",
                    "active_nodes": [nxt],
                    "active_edges": [(curr_id, nxt)],
                    "visited_nodes": sorted(visited_nodes),
                    "found_node": nxt,
                    "label": f"Salto {step}: encontrado em {nxt} (TTL={remaining_ttl})",
                }
            )
            return_msgs = _record_return_path(
                network,
                path,
                resource_id,
                nxt,
                use_cache,
                trace,
                frames,
                visited_nodes,
            )
            total_messages += return_msgs
            trace.append(
                f"[FIM] Recurso '{resource_id}' encontrado em '{nxt}'. Total de mensagens: {total_messages} | Nos envolvidos: {len(visited_nodes)}"
            )
            return SearchResult(
                algo=algo,
                start_node=start_node,
                resource_id=resource_id,
                initial_ttl=ttl,
                found=True,
                owner_node=nxt,
                resolved_by=nxt,
                cache_hit=False,
                total_messages=total_messages,
                nodes_involved=len(visited_nodes),
                visited_nodes=sorted(visited_nodes),
                trace=trace,
                frames=frames,
            )

        if use_cache and resource_id in nxt_node.cache:
            owner = nxt_node.cache[resource_id]
            trace.append(
                f"[CACHE HIT] No '{nxt}' conhece a localizacao de '{resource_id}' em '{owner}' (TTL restante: {remaining_ttl})."
            )
            frames.append(
                {
                    "phase": "found",
                    "active_nodes": [nxt],
                    "active_edges": [(curr_id, nxt)],
                    "visited_nodes": sorted(visited_nodes),
                    "found_node": nxt,
                    "label": f"Salto {step}: cache hit em {nxt} (detentor: {owner})",
                }
            )
            return_msgs = _record_return_path(
                network,
                path,
                resource_id,
                owner,
                use_cache,
                trace,
                frames,
                visited_nodes,
            )
            total_messages += return_msgs
            trace.append(
                f"[FIM] Recurso '{resource_id}' encontrado em '{owner}' via cache. Total de mensagens: {total_messages} | Nos envolvidos: {len(visited_nodes)}"
            )
            return SearchResult(
                algo=algo,
                start_node=start_node,
                resource_id=resource_id,
                initial_ttl=ttl,
                found=True,
                owner_node=owner,
                resolved_by=nxt,
                cache_hit=True,
                total_messages=total_messages,
                nodes_involved=len(visited_nodes),
                visited_nodes=sorted(visited_nodes),
                trace=trace,
                frames=frames,
            )

        frames.append(
            {
                "phase": "search",
                "active_nodes": [nxt],
                "active_edges": [(curr_id, nxt)],
                "visited_nodes": sorted(visited_nodes),
                "found_node": None,
                "label": f"Salto {step}: {curr_id} -> {nxt} (TTL={remaining_ttl})",
            }
        )

        if remaining_ttl == 0:
            trace.append(
                f"[TTL=0] Mensagem chegou a '{nxt}' com TTL 0; busca encerrada."
            )

        prev_id = curr_id
        curr_id = nxt

    trace.append(
        f"[FIM] Recurso '{resource_id}' NAO encontrado dentro do TTL={ttl}. Total de mensagens: {total_messages} | Nos envolvidos: {len(visited_nodes)}"
    )
    frames.append(
        {
            "phase": "not_found",
            "active_nodes": [],
            "active_edges": [],
            "visited_nodes": sorted(visited_nodes),
            "found_node": None,
            "label": f"Nao encontrado (TTL esgotado) | Mensagens: {total_messages}",
        }
    )
    return SearchResult(
        algo=algo,
        start_node=start_node,
        resource_id=resource_id,
        initial_ttl=ttl,
        found=False,
        total_messages=total_messages,
        nodes_involved=len(visited_nodes),
        visited_nodes=sorted(visited_nodes),
        trace=trace,
        frames=frames,
    )


def run_search(network, node_id, resource_id, ttl, algo, seed=None):
    if node_id not in network.nodes:
        raise ValueError(f"No de origem inexistente na rede: '{node_id}'.")
    if not isinstance(ttl, int) or ttl <= 0:
        raise ValueError("O TTL deve ser um numero inteiro maior que zero.")
    if algo not in VALID_ALGOS:
        raise ValueError(f"Algoritmo invalido: '{algo}'. Opcoes: {sorted(VALID_ALGOS)}")

    if algo == "flooding":
        return _run_flooding(network, node_id, resource_id, ttl, False, algo)
    if algo == "informed_flooding":
        return _run_flooding(network, node_id, resource_id, ttl, True, algo)
    if algo == "random_walk":
        return _run_random_walk(network, node_id, resource_id, ttl, False, algo, seed)
    return _run_random_walk(network, node_id, resource_id, ttl, True, algo, seed)