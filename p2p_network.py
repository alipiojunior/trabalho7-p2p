import json
from collections import deque


class Node:
    def __init__(self, node_id, resources):
        self.node_id = node_id
        self.resources = set(resources)
        self.neighbors = []
        self.cache = {}

    def add_neighbor(self, neighbor_id):
        if neighbor_id not in self.neighbors:
            self.neighbors.append(neighbor_id)

    def clear_cache(self):
        self.cache.clear()


class P2PNetwork:
    def __init__(self):
        self.num_nodes = 0
        self.min_neighbors = 0
        self.max_neighbors = 0
        self.nodes = {}
        self.edges = []

    @classmethod
    def from_json(cls, filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        network = cls()
        network._build_and_validate(data)
        return network

    def _build_and_validate(self, data):
        erros = []
        campos_obrigatorios = [
            "num_nodes",
            "min_neighbors",
            "max_neighbors",
            "resources",
            "edges",
        ]
        for campo in campos_obrigatorios:
            if campo not in data:
                erros.append(f"Campo obrigatorio ausente no JSON: '{campo}'.")

        if erros:
            raise ValueError("\n".join(erros))

        self.num_nodes = data["num_nodes"]
        self.min_neighbors = data["min_neighbors"]
        self.max_neighbors = data["max_neighbors"]
        resources_map = data["resources"]
        edges_list = data["edges"]

        if not isinstance(self.num_nodes, int) or self.num_nodes <= 0:
            erros.append("num_nodes deve ser um inteiro maior que zero.")

        if self.min_neighbors < 0 or self.max_neighbors < self.min_neighbors:
            erros.append(
                f"Limites de vizinhos invalidos: min={self.min_neighbors}, max={self.max_neighbors}."
            )

        if len(resources_map) != self.num_nodes:
            erros.append(
                f"Quantidade de nos em 'resources' ({len(resources_map)}) difere de num_nodes ({self.num_nodes})."
            )

        recursos_globais = {}
        for node_id, res_list in resources_map.items():
            if not res_list:
                erros.append(f"O no '{node_id}' nao possui recursos informados.")
            vistos_no = set()
            for r in res_list:
                if r in vistos_no:
                    erros.append(f"Recurso duplicado '{r}' no proprio no '{node_id}'.")
                vistos_no.add(r)
                if r in recursos_globais and recursos_globais[r] != node_id:
                    erros.append(
                        f"Recurso '{r}' duplicado nos nos '{recursos_globais[r]}' e '{node_id}'."
                    )
                else:
                    recursos_globais[r] = node_id
            self.nodes[node_id] = Node(node_id, res_list)

        arestas_vistas = set()
        for edge in edges_list:
            if not isinstance(edge, list) or len(edge) != 2:
                erros.append(f"Aresta com formato invalido: {edge}.")
                continue
            u, v = edge[0], edge[1]
            if u == v:
                erros.append(f"Auto-aresta invalida detectada no no '{u}'.")
                continue
            if u not in self.nodes or v not in self.nodes:
                erros.append(f"Aresta referencia no inexistente: ({u}, {v}).")
                continue
            par = tuple(sorted((u, v)))
            if par in arestas_vistas:
                erros.append(f"Aresta duplicada detectada entre '{u}' e '{v}'.")
                continue
            arestas_vistas.add(par)
            self.edges.append((u, v))
            self.nodes[u].add_neighbor(v)
            self.nodes[v].add_neighbor(u)

        for node_id, node in self.nodes.items():
            grau = len(node.neighbors)
            if grau < self.min_neighbors:
                erros.append(
                    f"No '{node_id}' possui {grau} vizinho(s), abaixo do minimo ({self.min_neighbors})."
                )
            if grau > self.max_neighbors:
                erros.append(
                    f"No '{node_id}' possui {grau} vizinho(s), acima do maximo ({self.max_neighbors})."
                )

        if self.nodes and not self._is_connected():
            erros.append("A rede esta particionada (existem nos ou grupos isolados).")

        if erros:
            raise ValueError("Erros de validacao na topologia:\n- " + "\n- ".join(erros))

    def _is_connected(self):
        inicio = next(iter(self.nodes))
        visitados = {inicio}
        fila = deque([inicio])
        while fila:
            atual = fila.popleft()
            for vizinho in self.nodes[atual].neighbors:
                if vizinho not in visitados:
                    visitados.add(vizinho)
                    fila.append(vizinho)
        return len(visitados) == len(self.nodes)

    def clear_all_caches(self):
        for node in self.nodes.values():
            node.clear_cache()

    def get_all_resources(self):
        recursos = []
        for node in self.nodes.values():
            recursos.extend(sorted(node.resources))
        return sorted(recursos)

    def find_resource_owner(self, resource_id):
        for node_id, node in self.nodes.items():
            if resource_id in node.resources:
                return node_id
        return None