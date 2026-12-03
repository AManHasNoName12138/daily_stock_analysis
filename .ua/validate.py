#!/usr/bin/env python3
"""Validate the committed Understand-Anything snapshot without application dependencies."""

import json
from collections import Counter
from pathlib import Path, PurePosixPath


def main():
    data_dir = Path(__file__).resolve().parent
    root = data_dir.parent
    errors = []

    def check(condition, message):
        if not condition:
            errors.append(message)

    def read(name):
        return json.loads((data_dir / name).read_text(encoding="utf-8"))

    graph = read("knowledge-graph.json")
    scan = read("intermediate/scan-result.json")
    meta = read("meta.json")
    fingerprints = read("fingerprints.json")
    lessons = read("code-lessons.json")
    files = {f["path"]: f for f in scan["files"]}
    nodes = graph["nodes"]
    by_id = {n["id"]: n for n in nodes}
    file_types = {
        "file", "config", "document", "service", "pipeline", "table",
        "schema", "resource", "endpoint",
    }
    line_counts = {}
    check(len(by_id) == len(nodes), "Duplicate node IDs")
    check(scan["totalFiles"] == len(files), "Scan file count differs from inventory")
    for path in files:
        p = PurePosixPath(path)
        check(not p.is_absolute() and ".." not in p.parts, f"Unsafe path: {path}")
        check(not path.startswith(".ua/"), f"Generated artifact in inventory: {path}")
        source = root / path
        check(source.is_file(), f"Missing source file: {path}")
        if source.is_file():
            line_counts[path] = len(source.read_text(encoding="utf-8").splitlines())

    file_nodes = [n for n in nodes if n["type"] in file_types]
    path_index = {}
    for node in file_nodes:
        path = node.get("filePath")
        if path and (path not in path_index or node["id"] == f'{node["type"]}:{path}'):
            path_index[path] = node["id"]
    check(set(path_index) == set(files), "Graph file coverage differs from scan inventory")

    def check_range(value, path, context):
        valid = (
            isinstance(value, list) and len(value) == 2
            and all(type(i) is int for i in value)
            and 1 <= value[0] <= value[1] <= line_counts.get(path, 0)
        )
        check(valid, f"Invalid line range: {context}: {value}")
        return valid

    for node in nodes:
        for field in ("id", "type", "name", "summary", "tags", "complexity"):
            check(bool(node.get(field)), f"Missing {field}: {node['id']}")
        check(node.get("complexity") in {"simple", "moderate", "complex"},
              f"Invalid complexity: {node['id']}")
        path = node.get("filePath")
        if path:
            check(path in files, f"Node references unscanned file: {node['id']}")
        if "lineRange" in node:
            check_range(node["lineRange"], path, node["id"])

    edge_keys = set()
    for edge in graph["edges"]:
        key = (edge["source"], edge["target"], edge["type"])
        check(key not in edge_keys, f"Duplicate edge: {key}")
        edge_keys.add(key)
        check(edge["source"] in by_id and edge["target"] in by_id,
              f"Dangling edge: {key}")
        check(edge["source"] != edge["target"], f"Self edge: {key}")
    for source, targets in scan["importMap"].items():
        for target in targets:
            if source != target:
                key = (path_index.get(source), path_index.get(target), "imports")
                check(key in edge_keys, f"Missing scanned import: {source} -> {target}")

    assigned = Counter()
    for layer in graph["layers"]:
        for node_id in layer["nodeIds"]:
            check(node_id in by_id, f"Dangling layer reference: {node_id}")
            assigned[node_id] += 1
        for label in layer.get("containerLabels", []):
            check(len(label["nodeIds"]) >= 2, f"Container too small: {label['name']}")
            check(set(label["nodeIds"]) <= set(layer["nodeIds"]),
                  f"Container crosses layers: {label['name']}")
    for node in file_nodes:
        check(assigned[node["id"]] == 1, f"File node must have one layer: {node['id']}")

    steps = {step["order"]: step for step in graph["tour"]}
    check(len(steps) == len(graph["tour"]), "Duplicate tour orders")
    check(sorted(steps) == list(range(1, len(steps) + 1)), "Tour order is not contiguous")
    for step in steps.values():
        check(bool(step["nodeIds"]), f"Empty tour step: {step['order']}")
        check(set(step["nodeIds"]) <= set(by_id), f"Dangling tour: {step['order']}")

    check(set(lessons["files"]) == set(files), "Lesson coverage differs from inventory")
    detailed = 0
    for path, lesson in lessons["files"].items():
        check(bool(lesson["overview"]), f"Missing lesson overview: {path}")
        sections = lesson["sections"]
        detailed += bool(sections)
        check(len(sections) <= 10, f"Too many lesson sections: {path}")
        previous_end = 0
        for section in sorted(sections, key=lambda s: s["lineRange"][0]):
            if check_range(section["lineRange"], path, section["title"]):
                check(section["lineRange"][0] > previous_end, f"Overlapping lessons: {path}")
                previous_end = section["lineRange"][1]
            if "tourOrder" in section:
                step = steps.get(section["tourOrder"])
                check(step is not None, f"Unknown lesson tour order: {path}")
                if step:
                    check(any(by_id.get(i, {}).get("filePath") == path for i in step["nodeIds"]),
                          f"Lesson anchor does not cover file: {path}")
    check(set(fingerprints["files"]) == set(files), "Fingerprint coverage differs from inventory")
    check(meta["analyzedFiles"] == len(files), "Metadata file count mismatch")
    check(meta["gitCommitHash"] == graph["project"]["gitCommitHash"], "Metadata commit mismatch")
    check(fingerprints["gitCommitHash"] == meta["gitCommitHash"], "Fingerprint commit mismatch")
    result = {
        "ok": not errors,
        "files": len(files), "nodes": len(nodes), "edges": len(graph["edges"]),
        "layers": len(graph["layers"]), "tourSteps": len(steps),
        "detailedLessons": detailed, "overviewOnlyLessons": len(files) - detailed,
        "nodeTypes": dict(Counter(n["type"] for n in nodes)),
        "edgeTypes": dict(Counter(e["type"] for e in graph["edges"])),
        "errors": errors,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
