"""Export recorded publications as JSON-LD using the W3C PROV-O vocabulary."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter
from urllib.parse import quote

from .artifacts import publish_directory, write_json


CONTEXT = {"prov": "http://www.w3.org/ns/prov#", "al": "urn:agentlineage:vocab:"}


def publication_graph(trace: dict, run_id: str) -> list[dict]:
    scenario = trace["scenario_id"]
    if not isinstance(scenario, str) or not scenario or not trace["events"]:
        raise ValueError("a named scenario with publication events is required")
    scope = f"urn:agentlineage:{quote(run_id, safe='')}:{quote(scenario, safe='')}"
    graph = []
    agents = set()
    versions = set()
    for step, event in enumerate(trace["events"]):
        if event["step"] != step:
            raise ValueError(f"{scenario}: publications must have contiguous step identifiers")
        parents = event["parents"]
        if len(set(parents)) != len(parents) or any(type(parent) is not int or not 0 <= parent < step for parent in parents):
            raise ValueError(f"{scenario}/{step}: each parent must identify a distinct earlier publication")
        key = (event["artifact"], event["version"])
        if key in versions:
            raise ValueError(f"{scenario}/{step}: artifact version appears twice")
        versions.add(key)
        actor = event["agent"]
        agent_id = f"{scope}:agent:{quote(actor, safe='')}"
        activity_id = f"{scope}:publish:{step}"
        if actor not in agents:
            graph.append({"@id": agent_id, "@type": ["prov:Agent", "prov:SoftwareAgent"], "al:role": actor})
            agents.add(actor)
        graph.append({"@id": activity_id, "@type": "prov:Activity", "al:scenarioId": scenario,
                      "al:publicationStep": step, "prov:wasAssociatedWith": {"@id": agent_id},
                      "prov:used": [{"@id": f"{scope}:version:{parent}"} for parent in parents]})
        graph.append({"@id": f"{scope}:version:{step}", "@type": "prov:Entity", "al:artifactKey": key[0],
                      "al:version": key[1], "prov:wasGeneratedBy": {"@id": activity_id}})
    return graph


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--traces", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("use a new output directory")
    started = perf_counter()
    source = args.traces.read_bytes()
    digest = sha256(source).hexdigest()
    graph = []
    cases = set()
    for line in source.splitlines():
        trace = json.loads(line)
        case = trace["scenario_id"]
        if case in cases:
            parser.error(f"duplicate scenario identifier {case}")
        graph.extend(publication_graph(trace, digest))
        cases.add(case)
    if not cases:
        parser.error("the input must contain publication traces")
    with publish_directory(args.output) as stage:
        write_json(stage / "publications.jsonld", {"@context": CONTEXT, "@graph": graph})
        write_json(stage / "metadata.json", {"input_sha256": digest, "scenarios": len(cases), "nodes": len(graph),
                   "scope": "offline_publication_history", "wall_seconds": round(perf_counter() - started, 3)})
    print(f"Exported {len(graph)} PROV-O nodes from {len(cases)} scenarios")


if __name__ == "__main__":
    main()
