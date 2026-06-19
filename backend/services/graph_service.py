import logging
from typing import List, Dict, Any

from neo4j import GraphDatabase

from backend.config import settings

logger = logging.getLogger(__name__)


class GraphService:
    def __init__(self):
        self.driver = None
        self._connect()

    # ── Connection ────────────────────────────────────────────────────────────

    def _connect(self):
        try:
            self.driver = GraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
            )
            self.driver.verify_connectivity()
            logger.info("✅ Connected to Neo4j")
            self._create_indexes()
        except Exception as e:
            logger.warning(f"⚠️  Neo4j unavailable — graph features disabled. ({e})")
            self.driver = None

    @property
    def is_connected(self) -> bool:
        return self.driver is not None

    def _create_indexes(self):
        with self.driver.session() as session:
            session.run(
                "CREATE INDEX entity_name IF NOT EXISTS FOR (e:Entity) ON (e.name)"
            )

    # ── Write ─────────────────────────────────────────────────────────────────

    def add_entities_and_relationships(
        self,
        entities: List[Dict],
        relationships: List[Dict],
        source_doc: str = "",
    ) -> Dict[str, int]:
        if not self.driver:
            return {"entities": 0, "relationships": 0}

        entity_count = 0
        rel_count = 0

        with self.driver.session() as session:
            for ent in entities:
                name = ent.get("name", "").strip()
                if not name:
                    continue
                session.run(
                    """
                    MERGE (e:Entity {name: $name})
                    SET e.type = $type,
                        e.description = $description,
                        e.source = $source
                    """,
                    name=name,
                    type=ent.get("type", "OTHER"),
                    description=ent.get("description", ""),
                    source=source_doc,
                )
                entity_count += 1

            for rel in relationships:
                src = rel.get("source", "").strip()
                tgt = rel.get("target", "").strip()
                if not src or not tgt:
                    continue
                rtype = (
                    rel.get("type", "RELATED_TO")
                    .replace(" ", "_")
                    .replace("-", "_")
                    .upper()
                )
                if not rtype.replace("_", "").isalpha():
                    rtype = "RELATED_TO"
                try:
                    session.run(
                        f"""
                        MATCH (a:Entity {{name: $src}})
                        MATCH (b:Entity {{name: $tgt}})
                        MERGE (a)-[r:{rtype}]->(b)
                        SET r.description = $desc
                        """,
                        src=src,
                        tgt=tgt,
                        desc=rel.get("description", ""),
                    )
                    rel_count += 1
                except Exception as e:
                    logger.warning(f"Relationship creation failed: {e}")

        return {"entities": entity_count, "relationships": rel_count}

    # ── Read ──────────────────────────────────────────────────────────────────

    def query_graph(self, entity_names: List[str], depth: int = 2) -> str:
        if not self.driver or not entity_names:
            return ""

        lines = []
        with self.driver.session() as session:
            for name in entity_names[:5]:
                result = session.run(
                    """
                    MATCH (e:Entity)
                    WHERE toLower(e.name) CONTAINS toLower($name)
                    MATCH path = (e)-[*1..2]-(related)
                    RETURN
                        e.name          AS source,
                        e.type          AS source_type,
                        type(last(relationships(path))) AS rel_type,
                        last(nodes(path)).name  AS target,
                        last(nodes(path)).type  AS target_type
                    LIMIT 20
                    """,
                    name=name,
                )
                for rec in result:
                    lines.append(
                        f"[{rec['source_type']}] {rec['source']} "
                        f"--[{rec['rel_type']}]--> "
                        f"[{rec['target_type']}] {rec['target']}"
                    )

        return "\n".join(lines)

    def get_all_graph_data(self, limit: int = 150) -> Dict[str, Any]:
        if not self.driver:
            return {"nodes": [], "edges": [], "total_nodes": 0, "total_edges": 0}

        nodes, edges = [], []
        with self.driver.session() as session:
            for rec in session.run(
                "MATCH (e:Entity) RETURN e.name AS name, e.type AS type LIMIT $limit",
                limit=limit,
            ):
                nodes.append({"id": rec["name"], "label": rec["name"], "type": rec["type"] or "OTHER"})

            for rec in session.run(
                """
                MATCH (a:Entity)-[r]->(b:Entity)
                RETURN a.name AS source, b.name AS target, type(r) AS type
                LIMIT $limit
                """,
                limit=limit,
            ):
                edges.append({"source": rec["source"], "target": rec["target"], "type": rec["type"]})

        return {"nodes": nodes, "edges": edges, "total_nodes": len(nodes), "total_edges": len(edges)}

    def get_stats(self) -> Dict[str, int]:
        if not self.driver:
            return {"nodes": 0, "relationships": 0}
        with self.driver.session() as session:
            nodes = session.run("MATCH (e:Entity) RETURN count(e) AS c").single()["c"]
            rels = session.run("MATCH ()-[r]->() RETURN count(r) AS c").single()["c"]
        return {"nodes": nodes, "relationships": rels}

    def close(self):
        if self.driver:
            self.driver.close()


# ── Singleton ─────────────────────────────────────────────────────────────────

_instance: GraphService | None = None


def get_graph_service() -> GraphService:
    global _instance
    if _instance is None:
        _instance = GraphService()
    return _instance
