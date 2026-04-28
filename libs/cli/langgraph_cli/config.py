"""CLI configuration utilities."""

from __future__ import annotations

import json
import pathlib
import re
from typing import Any, Dict, List, Literal, Optional, Sequence, TypedDict, Union

import click

# Build tools that can be removed
_BUILD_TOOLS = ("pip", "setuptools", "wheel")

# Valid Python versions
VALID_PYTHON_VERSIONS = ("3.11", "3.12", "3.13")
MIN_NODE_VERSION = 20

# Valid image distros
VALID_IMAGE_DISTROS = ("debian", "wolfi")

# Valid pip installers
VALID_PIP_INSTALLERS = ("auto", "pip", "uv")


class Config(TypedDict, total=False):
    """Configuration type for langgraph."""

    base_image: Optional[str]
    python_version: Optional[str]
    node_version: Optional[str]
    pip_config_file: Optional[str]
    pip_installer: str
    image_distro: str
    dockerfile_lines: List[str]
    dependencies: List[str]
    graphs: Dict[str, str]
    env: Union[str, Dict[str, str]]
    store: Optional[Dict[str, Any]]
    auth: Optional[Dict[str, Any]]
    encryption: Optional[Dict[str, Any]]
    webhooks: Optional[Dict[str, Any]]
    checkpointer: Optional[Dict[str, Any]]
    http: Optional[Dict[str, Any]]
    ui: Optional[Dict[str, Any]]
    ui_config: Optional[Dict[str, Any]]
    keep_pkg_tools: Optional[Union[bool, List[str]]]
    api_version: Optional[str]
    _INTERNAL_docker_tag: Optional[str]


def validate_config(config: Dict[str, Any]) -> Config:
    """Validate a configuration dictionary."""
    # Check Python version format
    python_version = config.get("python_version")
    node_version = config.get("node_version")

    # Determine platform from graphs
    graphs = config.get("graphs", {})
    has_python_graph = any(
        g.endswith(".py:graph") or ":graph" in g and not any(g.endswith(ext) for ext in (".js", ".mjs", ".mts", ".jsx", ".tsx"))
        for g in graphs.values()
    )
    has_js_graph = any(
        any(g.endswith(ext) for ext in (".js:graph", ".mjs:graph", ".mts:graph", ".jsx:graph", ".tsx:graph"))
        for g in graphs.values()
    )

    # Infer versions if needed
    if has_js_graph and not node_version:
        node_version = "20"
    if has_python_graph and not python_version:
        python_version = "3.11"
    if not python_version and not node_version:
        python_version = "3.11"

    # Validate Python version
    if python_version:
        # Check for bullseye (deprecated)
        if "bullseye" in str(python_version).lower():
            raise click.UsageError("Bullseye images were deprecated. Please use a standard Python version.")

        # Allow slim suffix
        base_version = python_version.split("-")[0]

        # Check format (must be X.Y)
        if not re.match(r"^\d+\.\d+$", base_version):
            raise click.UsageError(f"Invalid Python version format: {python_version}. Use format like '3.11'")

        # Check minimum version
        major, minor = map(int, base_version.split("."))
        if major < 3 or (major == 3 and minor < 11):
            raise click.UsageError(f"Minimum required version is 3.11, got {python_version}")

    # Validate image_distro
    image_distro = config.get("image_distro", "debian")
    if image_distro == "bullseye":
        raise click.UsageError("Bullseye images were deprecated. Please use 'debian' or 'wolfi'.")
    if image_distro not in VALID_IMAGE_DISTROS:
        raise click.UsageError(f"Invalid image_distro: '{image_distro}'. Must be one of {VALID_IMAGE_DISTROS}")

    # Validate pip_installer
    pip_installer = config.get("pip_installer", "auto")
    if pip_installer not in VALID_PIP_INSTALLERS:
        raise click.UsageError(f"Invalid pip_installer: '{pip_installer}'. Must be 'auto', 'pip', or 'uv'")

    # Check required fields for Python projects
    if python_version and not node_version:
        if "dependencies" not in config:
            raise click.UsageError("Missing 'dependencies' in config")
        if "graphs" not in config:
            raise click.UsageError("Missing 'graphs' in config")

    # Check required fields for JS projects
    if node_version and not python_version:
        if "graphs" not in config:
            raise click.UsageError("Missing 'graphs' in config")

    # Validate http.app format
    if http := config.get("http"):
        if app := http.get("app"):
            if app.startswith(".."):
                raise ValueError(f"Invalid http.app format: {app}")

    # Validate encryption path format
    if encryption := config.get("encryption"):
        if path := encryption.get("path"):
            if ":" not in path:
                raise ValueError(f"Invalid encryption.path format: {path}. Must be 'path/to/file.py:attribute'")

    result: Config = {
        "base_image": config.get("base_image"),
        "python_version": python_version,
        "node_version": node_version,
        "pip_config_file": config.get("pip_config_file"),
        "pip_installer": pip_installer,
        "image_distro": image_distro,
        "dockerfile_lines": config.get("dockerfile_lines", []),
        "dependencies": config.get("dependencies", []),
        "graphs": config.get("graphs", {}),
        "env": config.get("env"),
        "store": config.get("store"),
        "auth": config.get("auth"),
        "encryption": config.get("encryption"),
        "webhooks": config.get("webhooks"),
        "checkpointer": config.get("checkpointer"),
        "http": config.get("http"),
        "ui": config.get("ui"),
        "ui_config": config.get("ui_config"),
        "keep_pkg_tools": config.get("keep_pkg_tools"),
    }

    # Copy optional fields
    if "api_version" in config:
        result["api_version"] = config["api_version"]
    if "_INTERNAL_docker_tag" in config:
        result["_INTERNAL_docker_tag"] = config["_INTERNAL_docker_tag"]

    return result


def validate_config_file(config_path: pathlib.Path) -> Config:
    """Validate a configuration file."""
    with open(config_path) as f:
        config = json.load(f)

    validated = validate_config(config)

    # Check package.json for Node.js projects
    if validated.get("node_version"):
        package_json_path = config_path.parent / "package.json"
        if package_json_path.exists():
            try:
                with open(package_json_path) as f:
                    pkg = json.load(f)

                engines = pkg.get("engines", {})
                if engines:
                    # Check for unsupported engines
                    if len(engines) > 1 or (len(engines) == 1 and "node" not in engines):
                        raise click.UsageError("Only 'node' engine is supported in package.json")

                    node_version = engines.get("node", "")
                    if node_version:
                        # Check version format
                        if "." in node_version:
                            raise click.UsageError(f"Use major version only in package.json engines.node, got {node_version}")

                        try:
                            major = int(node_version)
                            if major < MIN_NODE_VERSION:
                                raise click.UsageError(f"Node.js version must be >= {MIN_NODE_VERSION}, got {major}")
                        except ValueError:
                            pass
            except json.JSONDecodeError:
                raise click.UsageError("Invalid package.json")

    return validated


def _get_pip_cleanup_lines(
    install_cmd: str,
    to_uninstall: Sequence[str],
    pip_installer: str,
) -> str:
    """Generate cleanup lines for pip/uv."""
    lines = []

    # Remove uv if used
    if pip_installer == "uv":
        lines.append("RUN rm /usr/bin/uv /usr/bin/uvx")

    # Uninstall build tools
    if to_uninstall:
        lines.append(f"RUN pip uninstall -y {' '.join(to_uninstall)}")

        # Remove site-packages
        for pkg in to_uninstall:
            lines.append(f"RUN rm -rf /usr/local/lib/python*/site-packages/{pkg}*")

    return "\n".join(lines)


def docker_tag(
    config: Config,
    *,
    base_image: Optional[str] = None,
    api_version: Optional[str] = None,
) -> str:
    """Generate a Docker tag for the given configuration."""
    python_version = config.get("python_version")
    node_version = config.get("node_version")
    image_distro = config.get("image_distro", "debian")
    internal_tag = config.get("_INTERNAL_docker_tag")
    config_api_version = config.get("api_version")

    # Use config api_version if not overridden
    if api_version is None:
        api_version = config_api_version

    # Determine base image
    if base_image is None:
        if node_version and not python_version:
            base_image = "langchain/langgraphjs-api"
        else:
            base_image = "langchain/langgraph-api"

    # Handle internal tag override
    if internal_tag:
        return f"{base_image}:{internal_tag}"

    # Build tag
    if api_version:
        # Format: base_image:api_version-pyX.Y or base_image:api_version-nodeXX
        if python_version:
            tag = f"{api_version}-py{python_version.split('-')[0]}"
        elif node_version:
            tag = f"{api_version}-node{node_version}"
        else:
            tag = api_version
    else:
        # Format: base_image:X.Y or base_image:XX
        if python_version:
            tag = python_version
        elif node_version:
            tag = node_version
        else:
            tag = "latest"

    # Add distro suffix for non-default
    if image_distro != "debian":
        tag = f"{tag}-{image_distro}"

    return f"{base_image}:{tag}"


def default_base_image(
    config: Config,
    engine_runtime_mode: Optional[str] = None,
) -> str:
    """Get the default base image for a config."""
    # Check for explicit base_image
    if config.get("base_image"):
        return config["base_image"]

    # Check for distributed mode
    if engine_runtime_mode == "distributed":
        return "langchain/langgraph-executor"

    # Node.js or Python
    if config.get("node_version") and not config.get("python_version"):
        return "langchain/langgraphjs-api"

    return "langchain/langgraph-api"


def config_to_docker(
    config_path: pathlib.Path,
    config: Config,
    base_image: str,
    *,
    api_version: Optional[str] = None,
) -> tuple[str, dict[str, str]]:
    """Convert a config to a Dockerfile."""
    import copy

    python_version = config.get("python_version")
    node_version = config.get("node_version")
    dependencies = config.get("dependencies", [])
    graphs = config.get("graphs", {})
    pip_config_file = config.get("pip_config_file")
    dockerfile_lines = config.get("dockerfile_lines", [])
    image_distro = config.get("image_distro", "debian")
    pip_installer = config.get("pip_installer", "auto")
    auth = config.get("auth")
    ui = config.get("ui")
    ui_config = config.get("ui_config")
    http = config.get("http")
    encryption = config.get("encryption")
    webhooks = config.get("webhooks")
    keep_pkg_tools = config.get("keep_pkg_tools")

    config_dir = config_path.parent.resolve()
    additional_contexts: dict[str, str] = {}

    # Determine pip command
    pip_cmd = "pip install"
    use_uv = False
    if pip_installer == "uv" or (pip_installer == "auto" and "0.2.47" in base_image):
        pip_cmd = "uv pip install --system"
        use_uv = True

    # Build tag
    tag = docker_tag(config, base_image=base_image, api_version=api_version)

    lines = []

    # Add syntax line if needed
    if dependencies and any(d not in (".", "./") and not d.startswith("./") and not d.startswith("../") for d in dependencies):
        pass  # Will be handled by checking paths

    # Check for outside paths
    has_outside_paths = False
    for dep in dependencies:
        dep_path = (config_dir / dep).resolve()
        if not str(dep_path).startswith(str(config_dir)):
            has_outside_paths = True
            break

    if has_outside_paths:
        lines.append("# syntax=docker/dockerfile:1.4")

    lines.append(f"FROM {tag}")

    # Add dockerfile_lines
    for line in dockerfile_lines:
        lines.append(line)

    # Add pip config file
    if pip_config_file:
        lines.append(f"ADD {pip_config_file} /pipconfig.txt")

    pip_env = ""
    if pip_config_file:
        pip_env = "PIP_CONFIG_FILE=/pipconfig.txt "

    # Install Node.js for Python projects with UI or multiplatform
    has_js_ui = ui is not None
    has_js_graph = any(
        any(g.endswith(ext) for ext in (".js:graph", ".mjs:graph", ".mts:graph", ".jsx:graph", ".tsx:graph"))
        for g in graphs.values()
    )

    if python_version and (has_js_ui or has_js_graph):
        lines.append("RUN /storage/install-node.sh")

    # Process dependencies
    pypi_deps = []
    local_deps = []

    for dep in dependencies:
        if dep.startswith("./") or dep.startswith("../") or dep == ".":
            local_deps.append(dep)
        else:
            pypi_deps.append(dep)

    # Install PyPI dependencies
    if pypi_deps:
        lines.append(f"RUN {pip_env}PYTHONDONTWRITEBYTECODE=1 {pip_cmd} --no-cache-dir -c /api/constraints.txt {' '.join(pypi_deps)}")

    # Process local dependencies
    graph_path_map: dict[str, str] = {}
    for graph_name, graph_path in graphs.items():
        graph_path_map[graph_name] = graph_path

    # Track what we've processed
    local_pkg_lines = []
    requirements_lines = []

    for dep in local_deps:
        dep_path = (config_dir / dep).resolve()

        if not dep_path.exists():
            raise FileNotFoundError(f"Dependency not found: {dep}")

        dep_name = dep_path.name
        is_outside = not str(dep_path).startswith(str(config_dir))

        # Check for requirements.txt
        req_file = dep_path / "requirements.txt"
        if req_file.exists() and is_outside:
            context_name = f"outer-requirements.txt"
            additional_contexts[context_name] = str(req_file)
            requirements_lines.append(f"# -- Installing local requirements --")
            requirements_lines.append(f"COPY --from={context_name} requirements.txt /deps/outer-{dep_name}/{dep_name}/requirements.txt")
            requirements_lines.append(f"RUN PYTHONDONTWRITEBYTECODE=1 {pip_cmd} --no-cache-dir -c /api/constraints.txt -r /deps/outer-{dep_name}/{dep_name}/requirements.txt")
            requirements_lines.append(f"# -- End of local requirements install --")

        # Check if it's a package
        has_pyproject = (dep_path / "pyproject.toml").exists()
        has_setup_py = (dep_path / "setup.py").exists()
        is_package = has_pyproject or has_setup_py

        if is_package:
            local_pkg_lines.append(f"# -- Adding local package {dep} --")
            if is_outside:
                context_name = dep_name
                additional_contexts[context_name] = str(dep_path)
                local_pkg_lines.append(f"COPY --from={context_name} . /deps/{dep_name}")
            else:
                local_pkg_lines.append(f"ADD {dep} /deps/{dep_name}")
            local_pkg_lines.append(f"# -- End of local package {dep} --")
        else:
            # Non-package dependency
            local_pkg_lines.append(f"# -- Adding non-package dependency {dep_name} --")
            container_path = f"/deps/outer-{dep_name}"

            if is_outside:
                context_name = f"outer-{dep_name}"
                additional_contexts[context_name] = str(dep_path)
                local_pkg_lines.append(f"COPY --from={context_name} . {container_path}/{dep_name}")
            else:
                if dep == ".":
                    local_pkg_lines.append(f"ADD . {container_path}/{dep_name}")
                else:
                    local_pkg_lines.append(f"ADD {dep} {container_path}/src")

            # Generate pyproject.toml
            local_pkg_lines.append(f"""RUN set -ex && \\
    for line in '[project]' \\
                'name = "{dep_name}"' \\
                'version = "0.1"' \\
                '[tool.setuptools.package-data]' \\
                '"*" = ["**/*"]' \\
                '[build-system]' \\
                'requires = ["setuptools>=61"]' \\
                'build-backend = "setuptools.build_meta"'; do \\
        echo "$line" >> {container_path}/pyproject.toml; \\
    done""")
            local_pkg_lines.append(f"# -- End of non-package dependency {dep_name} --")

    # Add requirements first, then local packages
    lines.extend(requirements_lines)
    lines.extend(local_pkg_lines)

    # Install all local dependencies
    if local_deps:
        lines.append("# -- Installing all local dependencies --")
        lines.append(f"RUN for dep in /deps/*; do \\\n            echo \"Installing $dep\"; \\\n            if [ -d \"$dep\" ]; then \\\n                echo \"Installing $dep\"; \\\n                (cd \"$dep\" && {pip_env}PYTHONDONTWRITEBYTECODE=1 {pip_cmd} --no-cache-dir -c /api/constraints.txt -e .); \\\n            fi; \\\n        done")
        lines.append("# -- End of local dependencies install --")

    # Update graph paths
    updated_graphs = {}
    for graph_name, graph_path in graphs.items():
        # Find the container path
        for dep in local_deps:
            dep_path = (config_dir / dep).resolve()
            dep_name = dep_path.name
            is_outside = not str(dep_path).startswith(str(config_dir))

            # Check if graph is in this dependency
            graph_file = graph_path.split(":")[0]
            full_graph_path = (config_dir / graph_file).resolve()

            if str(full_graph_path).startswith(str(dep_path)):
                rel_path = full_graph_path.relative_to(dep_path)
                has_pyproject = (dep_path / "pyproject.toml").exists()

                if has_pyproject:
                    container_graph_path = f"/deps/{dep_name}/{rel_path}:{graph_path.split(':')[1]}"
                else:
                    if dep == ".":
                        container_graph_path = f"/deps/outer-{dep_name}/{dep_name}/{rel_path}:{graph_path.split(':')[1]}"
                    else:
                        container_graph_path = f"/deps/outer-{dep_name}/src/{rel_path}:{graph_path.split(':')[1]}"

                updated_graphs[graph_name] = container_graph_path
                break
        else:
            # Graph path not found in local deps
            raise FileNotFoundError(f"Graph file not found: {graph_path}")

    # Add http env
    if http:
        http_config = dict(http)
        if "app" in http_config:
            app_path = http_config["app"]
            app_file = app_path.split(":")[0]
            full_app_path = (config_dir / app_file).resolve()

            # Find container path
            for dep in local_deps:
                dep_path = (config_dir / dep).resolve()
                dep_name = dep_path.name

                if str(full_app_path).startswith(str(dep_path)):
                    rel_path = full_app_path.relative_to(dep_path)
                    is_outside = not str(dep_path).startswith(str(config_dir))
                    has_pyproject = (dep_path / "pyproject.toml").exists()

                    if has_pyproject:
                        container_app_path = f"/deps/{dep_name}/{rel_path}:{app_path.split(':')[1]}"
                    else:
                        container_app_path = f"/deps/{dep_name}/{rel_path}:{app_path.split(':')[1]}"

                    http_config["app"] = container_app_path
                    break

        lines.append(f"ENV LANGGRAPH_HTTP='{json.dumps(http_config)}'")

    # Add auth env
    if auth:
        lines.append(f"ENV LANGGRAPH_AUTH='{json.dumps(auth)}'")

    # Add encryption env
    if encryption:
        enc_config = dict(encryption)
        if "path" in enc_config:
            enc_path = enc_config["path"]
            enc_file = enc_path.split(":")[0]
            full_enc_path = (config_dir / enc_file).resolve()

            for dep in local_deps:
                dep_path = (config_dir / dep).resolve()
                dep_name = dep_path.name

                if str(full_enc_path).startswith(str(dep_path)) or dep == ".":
                    rel_path = full_enc_path.relative_to(dep_path) if str(full_enc_path).startswith(str(dep_path)) else enc_file
                    container_enc_path = f"/deps/outer-{dep_name}/{dep_name}/{rel_path}:{enc_path.split(':')[1]}"
                    enc_config["path"] = container_enc_path
                    break

        lines.append(f"ENV LANGGRAPH_ENCRYPTION='{json.dumps(enc_config)}'")

    # Add webhooks env
    if webhooks:
        lines.append(f"ENV LANGGRAPH_WEBHOOKS='{json.dumps(webhooks)}'")

    # Add UI envs
    if ui:
        lines.append(f"ENV LANGGRAPH_UI='{json.dumps(ui)}'")
    if ui_config:
        lines.append(f"ENV LANGGRAPH_UI_CONFIG='{json.dumps(ui_config)}'")

    # Add graphs env
    lines.append(f"ENV LANGSERVE_GRAPHS='{json.dumps(updated_graphs)}'")

    # Install JS dependencies
    if python_version and (has_js_ui or has_js_graph):
        lines.append("# -- Installing JS dependencies --")
        lines.append(f"ENV NODE_VERSION={node_version or '20'}")
        workdir = list(updated_graphs.values())[0].split(":")[0].rsplit("/", 1)[0]
        lines.append(f"RUN cd {workdir} && npm i && tsx /api/langgraph_api/js/build.mts")
        lines.append("# -- End of JS dependencies install --")

    # Add cleanup lines
    to_uninstall = list(_BUILD_TOOLS) if keep_pkg_tools is False else []
    if isinstance(keep_pkg_tools, list):
        to_uninstall = [t for t in _BUILD_TOOLS if t not in keep_pkg_tools]

    cleanup = _get_pip_cleanup_lines(pip_cmd, to_uninstall, "uv" if use_uv else "pip")
    if cleanup:
        lines.append(cleanup)

    # Set workdir
    if updated_graphs:
        workdir = list(updated_graphs.values())[0].split(":")[0].rsplit("/", 1)[0]
        lines.append(f"WORKDIR {workdir}")

    # Node.js specific
    if node_version and not python_version:
        lines = []
        lines.append(f"FROM {tag}")
        for line in dockerfile_lines:
            lines.append(line)
        lines.append(f"ADD . /deps/{config_dir.name}")
        lines.append(f"RUN cd /deps/{config_dir.name} && npm i")

        if auth:
            lines.append(f"ENV LANGGRAPH_AUTH='{json.dumps(auth)}'")
        if ui:
            lines.append(f"ENV LANGGRAPH_UI='{json.dumps(ui)}'")
        if ui_config:
            lines.append(f"ENV LANGGRAPH_UI_CONFIG='{json.dumps(ui_config)}'")

        lines.append(f"ENV LANGSERVE_GRAPHS='{json.dumps(graphs)}'")
        lines.append(f"WORKDIR /deps/{config_dir.name}")
        lines.append("RUN (test ! -f /api/langgraph_api/js/build.mts && echo \"Prebuild script not found, skipping\") || tsx /api/langgraph_api/js/build.mts")

    return "\n".join(lines), additional_contexts


def config_to_compose(
    config_path: pathlib.Path,
    config: Config,
    base_image: str,
    *,
    watch: bool = False,
    api_version: Optional[str] = None,
    engine_runtime_mode: Optional[str] = None,
) -> str:
    """Convert a config to a docker-compose service definition."""
    import copy

    dockerfile, additional_contexts = config_to_docker(
        config_path, copy.deepcopy(config), base_image, api_version=api_version
    )

    # Escape $ for compose
    dockerfile = dockerfile.replace("$", "$$")

    lines = []

    # Add env file or env vars
    env = config.get("env")
    if isinstance(env, str):
        lines.append(f"        env_file: {env}")
    elif isinstance(env, dict):
        for key, value in env.items():
            lines.append(f"                        {key}: \"{value}\"")
        lines.append("        ")

    lines.append("        pull_policy: build")
    lines.append("        build:")
    lines.append("            context: .")
    lines.append("            dockerfile_inline: |")

    # Indent dockerfile
    for line in dockerfile.split("\n"):
        lines.append(f"                {line}")

    # Add watch config
    if watch:
        lines.append("        ")
        lines.append("        develop:")
        lines.append("            watch:")
        lines.append(f"                - path: {config_path.name}")
        lines.append("                  action: rebuild")
        for dep in config.get("dependencies", ["."]):
            lines.append(f"                - path: {dep}")
            lines.append("                  action: rebuild")

    result = "\n".join(lines)

    # Handle distributed mode
    if engine_runtime_mode == "distributed":
        executor_config = copy.deepcopy(config)
        executor_dockerfile, _ = config_to_docker(
            config_path, executor_config, "langchain/langgraph-executor", api_version=api_version
        )
        executor_dockerfile = executor_dockerfile.replace("$", "$$")

        result += f"""

    langgraph-orchestrator:
        image: langchain/langgraph-orchestrator:latest
        environment:
            EXECUTOR_TARGET: langgraph-executor:8188
        {"env_file: " + env if isinstance(env, str) else ""}
        depends_on:
            - langgraph-redis

    langgraph-executor:
        entrypoint: ["sh", "/storage/executor_entrypoint.sh"]
        environment:
            EXECUTOR_GRPC_PORT: "8188"
            ENGINE_GRPC_ADDRESS: "langgraph-orchestrator:8080"
            LSD_GRPC_SERVER_ADDRESS: "langgraph-api:8080"
            LANGGRAPH_HTTP: ""
            REDIS_URI: redis://langgraph-redis:6379
        {"env_file: " + env if isinstance(env, str) else ""}
        build:
            context: .
            dockerfile_inline: |
"""
        for line in executor_dockerfile.split("\n"):
            result += f"                {line}\n"

    return result


def has_disallowed_build_command_content(cmd: str) -> bool:
    """Check if a build command contains disallowed characters or patterns."""
    # Disallowed characters
    disallowed_chars = {'"', '`', '\\', '\n', '\r', '\0', '\t', '|', ';', '$', '>', '<'}

    for char in disallowed_chars:
        if char in cmd:
            return True

    # Check for single & (but not &&)
    i = 0
    while i < len(cmd):
        if cmd[i] == '&':
            if i + 1 < len(cmd) and cmd[i + 1] == '&':
                i += 2  # Skip &&
            else:
                return True  # Single &
        else:
            i += 1

    return False
