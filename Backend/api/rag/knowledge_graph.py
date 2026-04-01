# api/rag/knowledge_graph.py
# NetworkX 기반 지식그래프 (KG)
# 장비 의존관계 + 공장/공정 계층을 그래프로 모델링

import networkx as nx
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger("rag.kg")

# 전역 그래프 캐시
_KG: Optional[nx.DiGraph] = None


def build_knowledge_graph(
    equipment_rows: List[Dict],
    dependency_rows: List[Dict],
    factory_rows: List[Dict],
) -> nx.DiGraph:
    """DB 데이터로 방향 그래프(DiGraph) 구성."""
    global _KG
    G = nx.DiGraph()

    # 1) 공장 노드
    for f in factory_rows:
        G.add_node(
            f["factory_id"],
            node_type="factory",
            name=f.get("factory_name", f["factory_id"]),
            location=f.get("location", ""),
        )

    # 2) 장비 노드
    for eq in equipment_rows:
        G.add_node(
            eq["equipment_id"],
            node_type="equipment",
            name=eq.get("name", eq["equipment_id"]),
            equipment_type=eq.get("equipment_type", ""),
            factory_id=eq.get("factory_id", ""),
            status=eq.get("status", "RUNNING"),
            criticality=eq.get("criticality", "B"),
            vendor=eq.get("vendor", ""),
        )
        # 공장 → 장비 엣지 (CONTAINS)
        if eq.get("factory_id"):
            G.add_edge(
                eq["factory_id"],
                eq["equipment_id"],
                relation="CONTAINS",
            )

    # 3) 장비 간 의존관계 엣지
    for dep in dependency_rows:
        frm = dep["from_equipment_id"]
        to = dep["to_equipment_id"]
        if G.has_node(frm) and G.has_node(to):
            G.add_edge(
                frm,
                to,
                relation=dep.get("dependency_type", "CONNECTED_TO"),
                link_type=dep.get("link_type", "LOGICAL"),
                description=dep.get("description", ""),
            )
            # 양방향(BI)인 경우 역방향 엣지 추가
            if dep.get("direction") == "BI":
                G.add_edge(to, frm, relation=dep.get("dependency_type", "CONNECTED_TO"))

    _KG = G
    logger.info("KG 구성 완료: 노드 %d, 엣지 %d", G.number_of_nodes(), G.number_of_edges())
    return G


def get_graph() -> Optional[nx.DiGraph]:
    return _KG


def get_neighbors(equipment_id: str, depth: int = 2) -> List[Dict[str, Any]]:
    """특정 장비에서 depth 홉 이내 이웃 노드 + 경로 반환."""
    G = _KG
    if G is None or not G.has_node(equipment_id):
        return []

    paths = []
    # BFS로 인접 노드 탐색 (양방향)
    visited = set()
    queue = [(equipment_id, 0)]
    while queue:
        node, d = queue.pop(0)
        if node in visited or d > depth:
            continue
        visited.add(node)

        # 후계 노드
        for succ in G.successors(node):
            edge_data = G.get_edge_data(node, succ, {})
            paths.append({
                "from_id": node,
                "to_id": succ,
                "relation": edge_data.get("relation", "CONNECTED_TO"),
                "from_name": G.nodes[node].get("name", node),
                "to_name": G.nodes[succ].get("name", succ),
            })
            if d + 1 <= depth:
                queue.append((succ, d + 1))

        # 선행 노드
        for pred in G.predecessors(node):
            edge_data = G.get_edge_data(pred, node, {})
            paths.append({
                "from_id": pred,
                "to_id": node,
                "relation": edge_data.get("relation", "CONNECTED_TO"),
                "from_name": G.nodes[pred].get("name", pred),
                "to_name": G.nodes[node].get("name", node),
            })
            if d + 1 <= depth:
                queue.append((pred, d + 1))

    # 중복 제거
    seen = set()
    unique_paths = []
    for p in paths:
        key = (p["from_id"], p["to_id"])
        if key not in seen:
            seen.add(key)
            unique_paths.append(p)

    return unique_paths


def get_impact_scope(equipment_id: str) -> List[str]:
    """장비 장애 시 영향 받을 하위 장비 목록 (다운스트림)."""
    G = _KG
    if G is None or not G.has_node(equipment_id):
        return []
    try:
        return list(nx.descendants(G, equipment_id))
    except Exception:
        return []


def find_common_cause_equipment(equipment_ids: List[str]) -> List[str]:
    """여러 장비가 공통 의존하는 상위 장비 탐색."""
    G = _KG
    if G is None:
        return []
    ancestors_sets = []
    for eq_id in equipment_ids:
        if G.has_node(eq_id):
            try:
                ancestors_sets.append(set(nx.ancestors(G, eq_id)))
            except Exception:
                pass
    if not ancestors_sets:
        return []
    common = ancestors_sets[0]
    for s in ancestors_sets[1:]:
        common = common & s
    return list(common)


def graph_to_dict() -> Dict[str, Any]:
    """KG를 JSON 직렬화 가능 형태로 변환."""
    G = _KG
    if G is None:
        return {"nodes": [], "edges": []}
    nodes = [
        {"id": n, **G.nodes[n]}
        for n in G.nodes
        if G.nodes[n].get("node_type") == "equipment"
    ]
    edges = [
        {
            "from": u,
            "to": v,
            "relation": G.get_edge_data(u, v, {}).get("relation", ""),
        }
        for u, v in G.edges
        if G.nodes[u].get("node_type") == "equipment"
        and G.nodes[v].get("node_type") == "equipment"
    ]
    return {"nodes": nodes, "edges": edges}
