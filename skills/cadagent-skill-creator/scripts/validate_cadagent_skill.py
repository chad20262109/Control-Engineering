"""Read-only CadAgent package checks; requires the caller's existing PyYAML."""
import argparse
import ast
import json
import os
import re
import unicodedata
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml


class UniqueLoader(yaml.SafeLoader):
    pass


def unique_mapping(loader, node, deep=False):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in result:
            raise ValueError(f"duplicate YAML key: {key}")
        result[key] = loader.construct_object(value_node, deep=deep)
    return result


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)


def validate(package):
    root = Path(package).absolute()
    errors, warnings = [], []
    def linked(item):
        return item.is_symlink() or (hasattr(item, "is_junction") and item.is_junction())

    if any(linked(component) for component in (root, *root.parents)):
        return {"package": str(root), "errors": ["package path contains a linked/reparse component"], "warnings": []}
    if not root.is_dir():
        return {"package": str(root), "errors": ["package directory missing"], "warnings": []}
    files = []
    for directory, directories, filenames in os.walk(root, followlinks=False):
        for name in directories[:] + filenames:
            item = Path(directory) / name
            if linked(item):
                errors.append(f"linked/reparse resource is not allowed: {item.relative_to(root)}")
                if name in directories:
                    directories.remove(name)
                continue
            if item.is_file():
                files.append(item)
    if len(files) > 512 or sum(item.stat().st_size for item in files) > 16 << 20:
        errors.append("package exceeds 512 files or 16 MiB")
    for item in files:
        if item.stat().st_size > 8 << 20:
            errors.append(f"resource exceeds 8 MiB: {item.relative_to(root)}")
    entry = root / "SKILL.md"
    if entry not in files:
        return {"package": str(root), "files": len(files), "errors": errors + ["SKILL.md missing or rejected"], "warnings": warnings}
    try:
        raw = entry.read_bytes()
        text = raw.decode("utf-8").replace("\r\n", "\n")
        if len(raw) > 256 << 10 or "\x00" in text:
            raise ValueError("SKILL.md exceeds metadata limit or contains NUL")
        match = re.match(r"\A---\n(.*?)\n---(?:\n|$)", text, re.S)
        if not match:
            raise ValueError("SKILL.md needs YAML frontmatter, UTF-8 without BOM")
        meta = yaml.load(match.group(1), Loader=UniqueLoader)
        if not isinstance(meta, dict):
            raise ValueError("frontmatter must be a mapping")
        for key, maximum in (("name", 256), ("description", 4096)):
            value = meta.get(key, "")
            if not isinstance(value, str) or (key == "name" and not value.strip()) or len(value.encode("utf-8")) > maximum:
                errors.append(f"{key} must be text within {maximum} UTF-8 bytes; name cannot be empty")
            elif key == "description" and not value.strip():
                warnings.append("provide a description for discovery; empty description is accepted by the current Local parser")
        name = meta.get("name", "")
        if isinstance(name, str) and (name != root.name or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) or len(name) > 64):
            warnings.append("new-package convention: prefer a short lowercase hyphen name matching the leaf directory; not a runtime requirement")
        metadata = meta.get("metadata", {})
        if not isinstance(metadata, dict):
            warnings.append("prefer mapping metadata for new packages; the current Local parser ignores scalar/list ordinary metadata")
            metadata = {}
        cad = metadata.get("cadagent", {})
        if not isinstance(cad, dict):
            warnings.append("prefer mapping metadata.cadagent for explicit conditions; current Local parsing ignores this non-mapping value")
            cad = {}
        for key in ("platforms", "conditions", "requires_any_tools", "requires_any_toolsets"):
            if key in cad:
                errors.append(f"unsupported metadata.cadagent condition: {key}")
        for key, value in (("platforms", meta.get("platforms", [])), ("requires_tools", cad.get("requires_tools", [])), ("requires_toolsets", cad.get("requires_toolsets", []))):
            if not isinstance(value, list) or len(value) > 128:
                errors.append(f"{key} must be a list of at most 128 strings")
                continue
            seen = set()
            for item in value:
                if not isinstance(item, str) or not item or len(item.encode("utf-8")) > 128 or any(c.isspace() or unicodedata.category(c) == "Cc" for c in item):
                    errors.append(f"invalid {key} item: {item!r}")
                    continue
                if item in seen:
                    errors.append(f"duplicate {key} item: {item}")
                seen.add(item)
                if key == "platforms" and item not in {"windows", "linux", "darwin"}:
                    errors.append(f"unknown platform: {item}")
            if key == "requires_toolsets" and value:
                warnings.append("requires_toolsets needs current server configuration verification; this check does not enable tools")
    except (OSError, UnicodeError, ValueError, TypeError, yaml.YAMLError) as exc:
        errors.append(str(exc))
    for item in files:
        relative = item.relative_to(root)
        try:
            if item.suffix == ".py":
                ast.parse(item.read_text(encoding="utf-8-sig"), filename=str(relative))
            if item.suffix.lower() != ".md":
                continue
            body = item.read_text(encoding="utf-8")
            for language, snippet in re.findall(r"^```([^\n]*)\n(.*?)^```[ \t]*$", body, re.M | re.S):
                if language.strip().lower() in {"python", "py"}:
                    ast.parse(snippet, filename=f"{relative}:python-fence")
            # Example links describe generated packages, not this package's files.
            prose = re.sub(r"^```[^\n]*\n.*?^```[ \t]*$", "", body, flags=re.M | re.S)
            prose = re.sub(r"(`+).*?\1", "", prose, flags=re.S)
            for target in re.findall(r"\]\(([^\n)]+)\)", prose):
                target = target.strip().strip("<>")
                url = urlsplit(target)
                if url.scheme in {"http", "https", "mailto"}:
                    continue
                if url.scheme or url.netloc:
                    errors.append(f"nonportable absolute/resource link: {relative} -> {target}")
                    continue
                if not url.path:
                    continue
                decoded = unquote(url.path)
                resolved = (item.parent / decoded).resolve()
                if "\\" in decoded or not resolved.is_relative_to(root.resolve()):
                    errors.append(f"link leaves package: {relative} -> {target}")
                elif not resolved.exists():
                    errors.append(f"missing reference: {relative} -> {target}")
        except (OSError, UnicodeError, ValueError, SyntaxError) as exc:
            errors.append(f"{relative}: {exc}")
    return {"package": str(root), "files": len(files), "errors": errors, "warnings": warnings}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packages", nargs="+")
    args = parser.parse_args()
    results = [validate(package) for package in args.packages]
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return int(any(result["errors"] for result in results))


if __name__ == "__main__":
    raise SystemExit(main())
