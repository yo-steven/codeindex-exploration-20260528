"""Terraform repository analyzer.

Parses .tf files using regex to extract resources, data sources, and module calls.
Creates one node per resource/data source/module and links module calls to their source.
"""
import re
from pathlib import Path

from .base import load_gitignore_patterns, is_ignored, is_skip_dir, dir_group

TF_EXTENSIONS = {".tf", ".tfvars", ".tf.json"}

# Patterns
# Resource: resource "type" "name" { ... }
_RESOURCE_RE = re.compile(r'^resource\s+"([^"]+)"\s+"([^"]+)"', re.MULTILINE)
# Data source: data "type" "name" { ... }
_DATA_RE = re.compile(r'^data\s+"([^"]+)"\s+"([^"]+)"', re.MULTILINE)
# Module: module "name" { ... source = "..." }
_MODULE_RE = re.compile(r'module\s+"([^"]+)"\s*{', re.MULTILINE)
_MODULE_SOURCE_RE = re.compile(r'source\s*=\s*"([^"]+)"', re.MULTILINE)
# Output: output "name" { ... }
_OUTPUT_RE = re.compile(r'^output\s+"([^"]+)"', re.MULTILINE)


def collect_files(root: Path, patterns: list):
    files = []
    for ext in TF_EXTENSIONS:
        for p in root.rglob(f"*{ext}"):
            if is_skip_dir(p) or is_ignored(p, root, patterns):
                continue
            files.append(p)
    return sorted(set(files))


def analyze(root: Path, group_map: dict):
    """
    Returns (nodes, external_nodes, links_map, meta).
    nodes: each resource/data source/module call is a node.
    links: module calls to their referenced module source (if internal).
    """
    patterns = load_gitignore_patterns(root)
    tf_files = collect_files(root, patterns)

    if not tf_files:
        return [], [], {}, {"total_files": 0, "total_loc": 0}

    all_rel = {str(f.relative_to(root)) for f in tf_files}
    nodes = []
    links_map = {}
    external_nodes = {}
    total_loc = 0

    for f in tf_files:
        rel = str(f.relative_to(root))
        try:
            source = f.read_text(errors="replace")
        except OSError:
            continue

        loc = source.count("\n") + 1
        total_loc += loc

        # Extract resources
        for m in _RESOURCE_RE.finditer(source):
            res_id = f"{rel}/{m.group(1)}.{m.group(2)}"
            nodes.append({
                "id": res_id,
                "type": "resource",
                "language": "terraform",
                "size": 50,
                "loc": 0,
                "group": dir_group(f, root, group_map),
                "imports": 0,
            })

        # Extract data sources
        for m in _DATA_RE.finditer(source):
            data_id = f"{rel}/data.{m.group(1)}.{m.group(2)}"
            nodes.append({
                "id": data_id,
                "type": "resource",
                "language": "terraform",
                "size": 50,
                "loc": 0,
                "group": dir_group(f, root, group_map),
                "imports": 0,
            })

        # Extract outputs
        for m in _OUTPUT_RE.finditer(source):
            output_id = f"{rel}/output.{m.group(1)}"
            nodes.append({
                "id": output_id,
                "type": "resource",
                "language": "terraform",
                "size": 50,
                "loc": 0,
                "group": dir_group(f, root, group_map),
                "imports": 0,
            })

        # Extract module calls and their source
        module_names = [m.group(1) for m in _MODULE_RE.finditer(source)]
        module_sources = _MODULE_SOURCE_RE.findall(source)
        # Pair them up (assume order matches)
        for i, name in enumerate(module_names):
            mod_id = f"{rel}/{name}"
            source_path = module_sources[i] if i < len(module_sources) else ""
            nodes.append({
                "id": mod_id,
                "type": "module",
                "language": "terraform",
                "size": 50,
                "loc": 0,
                "group": dir_group(f, root, group_map),
                "imports": 1,
            })
            # Try to resolve source as internal relative path
            if source_path and not source_path.startswith("http") and not source_path.startswith("git::"):
                # Assume local module path relative to root
                mod_dir = root / source_path
                if mod_dir.is_dir():
                    # Look for .tf files in that directory
                    for tf_file in mod_dir.rglob("*.tf"):
                        if str(tf_file.relative_to(root)) in all_rel:
                            key = (mod_id, str(tf_file.relative_to(root)))
                            links_map[key] = links_map.get(key, 0) + 1
                else:
                    # Try as file path
                    candidate = root / source_path
                    if candidate.is_file() and candidate.suffix in TF_EXTENSIONS:
                        rel_candidate = str(candidate.relative_to(root))
                        if rel_candidate in all_rel:
                            key = (mod_id, rel_candidate)
                            links_map[key] = links_map.get(key, 0) + 1

    return nodes, [], links_map, {
        "total_files": len(tf_files),
        "total_loc": total_loc,
    }
