#!/usr/bin/env python3
"""
ZooCode Init - AI-Powered Project Configuration Generator for ZooCode Agent

This tool reads a project README.md, uses OpenRouter API to generate an optimal
ZooCode agent configuration, and creates the necessary configuration files including
separate single-point-of-truth files for database schema and UI specifications.

Technologies are defined externally in a YAML/JSON configuration file, allowing
users to add arbitrary technology stacks without modifying the tool.

Usage:
    python zoocode_init.py --readme PATH [--technologies PATH]
    python zoocode_init.py --readme PATH --project-name NAME --project-path PATH
"""

import argparse
import json
import os
import sys
import re
import textwrap
from pathlib import Path
from datetime import datetime

try:
    import requests
except ImportError:
    print("Error: 'requests' library is required. Install with: pip install requests")
    sys.exit(1)

try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False


# ============================================================================
# Constants
# ============================================================================

OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"

DEFAULT_TECHNOLOGIES_PATH = "technologies.yaml"

TECHNOLOGIES_JSON_SCHEMA = """
{
  "type": "object",
  "description": "Map of technology key to technology definition",
  "additionalProperties": {
    "type": "object",
    "required": ["display", "framework_hints", "rules"],
    "properties": {
      "display": {
        "type": "string",
        "description": "Human-readable technology name (e.g. 'Python', 'ASP.NET (C#)')"
      },
      "framework_hints": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Keywords to detect this technology in a README (case-insensitive)"
      },
      "extensions": {
        "type": "array",
        "items": {"type": "string"},
        "description": "File extensions associated with this technology (optional, for documentation)"
      },
      "rules": {
        "type": "string",
        "description": "Markdown content for technology-specific development rules. This is injected into .roo/rules-{tech}/ as the rules file."
      }
    }
  }
}
"""


# ============================================================================
# Technology Configuration Loader
# ============================================================================

def load_technologies(path: str) -> dict:
    """Load technology definitions from a YAML or JSON file.
    
    Returns a dict mapping technology keys to their definitions.
    Each definition must have: display, framework_hints, rules
    Optional: extensions
    """
    tech_path = Path(path)
    if not tech_path.exists():
        print(f"Error: Technologies configuration file not found: {path}")
        print(f"Create one using the example file or specify --technologies PATH")
        sys.exit(1)

    content = tech_path.read_text(encoding="utf-8")

    if tech_path.suffix in (".yaml", ".yml"):
        if not HAS_YAML:
            print("Error: PyYAML is required for YAML files. Install with: pip install pyyaml")
            print("Alternatively, use a .json file for technology definitions.")
            sys.exit(1)
        try:
            data = yaml.safe_load(content)
        except yaml.YAMLError as e:
            print(f"Error parsing YAML file {path}: {e}")
            sys.exit(1)
    elif tech_path.suffix == ".json":
        try:
            data = json.loads(content)
        except json.JSONDecodeError as e:
            print(f"Error parsing JSON file {path}: {e}")
            sys.exit(1)
    else:
        print(f"Error: Unsupported file format: {tech_path.suffix}. Use .yaml, .yml, or .json")
        sys.exit(1)

    if not isinstance(data, dict):
        print(f"Error: Technologies file must be a mapping of tech_key -> definition")
        sys.exit(1)

    # Validate each entry
    for key, definition in data.items():
        if not isinstance(definition, dict):
            print(f"Error: Technology '{key}' must be an object, got {type(definition).__name__}")
            sys.exit(1)
        for required_field in ("display", "framework_hints", "rules"):
            if required_field not in definition:
                print(f"Error: Technology '{key}' is missing required field '{required_field}'")
                sys.exit(1)
        if not isinstance(definition["framework_hints"], list):
            print(f"Error: Technology '{key}' -> 'framework_hints' must be a list of strings")
            sys.exit(1)
        if not isinstance(definition["rules"], str):
            print(f"Error: Technology '{key}' -> 'rules' must be a string (markdown content)")
            sys.exit(1)

    return data


def detect_technology(readme_content: str, technologies: dict) -> str | None:
    """Detect the target technology from README content using configured hints."""
    content_lower = readme_content.lower()
    scores = {}

    for tech_key, tech_info in technologies.items():
        score = 0
        for hint in tech_info["framework_hints"]:
            count = content_lower.count(hint.lower())
            score += count
        scores[tech_key] = score

    if max(scores.values()) == 0:
        return None

    return max(scores, key=scores.get)


def get_technology_display(technologies: dict, tech_key: str) -> str:
    """Get the display name for a technology key."""
    if tech_key in technologies:
        return technologies[tech_key].get("display", tech_key)
    return tech_key


# ============================================================================
# OpenRouter API Client
# ============================================================================

class OpenRouterClient:
    """Client for interacting with the OpenRouter API."""

    def __init__(self, api_key: str, model: str = "anthropic/claude-sonnet-4"):
        self.api_key = api_key
        self.model = model
        self.base_url = OPENROUTER_API_URL

    def chat(self, system_prompt: str, user_message: str, temperature: float = 0.3) -> str:
        """Send a chat completion request to OpenRouter."""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/Zoo-Code-Org/Zoo-Code",
            "X-Title": "ZooCode Init",
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            "temperature": temperature,
            "max_tokens": 16000,
        }

        try:
            response = requests.post(self.base_url, headers=headers, json=payload, timeout=120)
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
        except requests.exceptions.RequestException as e:
            print(f"Error communicating with OpenRouter API: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"Response: {e.response.text}")
            sys.exit(1)
        except (KeyError, IndexError) as e:
            print(f"Unexpected API response format: {e}")
            sys.exit(1)


# ============================================================================
# AI Configuration Generator
# ============================================================================

def build_system_prompt(technologies: dict) -> str:
    """Build the system prompt dynamically based on available technologies."""
    tech_list = "\n".join(
        f'  - **{key}**: {info["display"]} (keywords: {", ".join(info["framework_hints"][:5])})'
        for key, info in technologies.items()
    )

    return f"""You are an expert configuration generator for the ZooCode AI coding agent (https://github.com/Zoo-Code-Org/Zoo-Code).

ZooCode is a VS Code extension that acts as an AI-powered dev team. It uses custom modes, rules files, and structured configurations to guide AI behavior during development.

Your task is to analyze a project README.md and generate optimal ZooCode configuration files.

## Available Technologies

The following technology stacks are configured. You MUST choose one of these as the project's technology:

{tech_list}

## ZooCode Configuration Structure

ZooCode uses these key configuration files:

### 1. `.roomodes` (YAML)
Defines custom modes for the project. Format:
```yaml
customModes:
  - slug: mode-name
    name: Display Name
    roleDefinition: Detailed role description
    whenToUse: When to use this mode
    description: Short description
    customInstructions: Specific instructions
    groups:
      - read
      - edit
      - command
      - mcp
    source: project
```

Available tool groups: `read`, `edit`, `command`, `mcp`
- `read`: File reading, listing, searching
- `edit`: File modification and creation (can restrict with fileRegex)
- `command`: Terminal command execution
- `mcp`: Model Context Protocol interactions

Edit group can be restricted:
```yaml
groups:
  - read
  - - edit
    - fileRegex: "\\\\.(cs|cshtml)$"
      description: "C# files only"
  - command
```

### 2. `.roo/rules/` directory
Contains workspace-wide rules as .md files. These are loaded alphabetically.

### 3. `.roo/rules-{{modeSlug}}/` directory
Contains mode-specific rules.

### 4. `AGENTS.md`
Standard agent rules file in workspace root.

## Your Output

You MUST respond with a valid JSON object (no markdown code fences, just raw JSON) containing the configuration analysis:

```json
{{
  "technology": "MUST match one of the configured technology keys",
  "technology_display": "Human readable tech name",
  "detected_frameworks": ["list", "of", "frameworks"],
  "project_summary": "Brief description of what the project does",
  "database_schema": {{
    "entities": [
      {{
        "name": "EntityName",
        "description": "What this entity represents",
        "fields": [
          {{"name": "fieldName", "type": "type", "nullable": true/false, "description": "what this field stores"}}
        ],
        "relationships": [
          {{"type": "one-to-many|many-to-one|many-to-many|one-to-one", "target": "OtherEntity", "description": "relationship description"}}
        ]
      }}
    ],
    "indexes": [],
    "notes": "Additional schema notes"
  }},
  "ui_specification": {{
    "pages": [
      {{
        "name": "Page Name",
        "route": "/route-path",
        "description": "What this page shows",
        "components": [
          {{"name": "ComponentName", "type": "list|form|detail|chart|table|modal|navigation", "description": "What it does"}}
        ],
        "actions": ["list of user actions on this page"]
      }}
    ],
    "navigation": {{
      "structure": "Description of navigation hierarchy"
    }},
    "theme": {{
      "description": "Visual style notes"
    }}
  }},
  "custom_modes": [
    {{
      "slug": "mode-slug",
      "name": "Display Name",
      "roleDefinition": "Detailed role definition for this mode",
      "whenToUse": "When to activate this mode",
      "description": "Short description",
      "customInstructions": "Specific instructions for this mode",
      "groups": ["read", "edit", "command"]
    }}
  ],
  "project_rules": [
    "Rule 1 for development",
    "Rule 2 for development"
  ]
}}
```

IMPORTANT:
- The "technology" field MUST exactly match one of the configured technology keys listed above
- Be thorough and detailed in the database schema - this becomes the single source of truth
- Include ALL entities, their fields with types, and relationships
- The UI specification should cover all pages/views with their components
- Custom modes should be tailored to the project's specific needs
- Rules should be actionable and specific
- If the README mentions specific technologies, frameworks, or patterns, incorporate them
- Do NOT include technology_specific_rules in the output — those come from the external configuration"""


def generate_configuration(client: OpenRouterClient, readme_content: str, detected_tech: str, technologies: dict) -> dict:
    """Use AI to generate the ZooCode configuration from the README."""
    tech_list = ", ".join(technologies.keys())
    user_message = f"""Please analyze the following project README.md and generate a complete ZooCode configuration.

Available technology keys: [{tech_list}]
The auto-detected technology is: {detected_tech or 'not detected - please determine from the README and pick the best matching key from the available technologies'}

--- README CONTENT START ---
{readme_content}
--- README CONTENT END ---

Generate the complete configuration JSON as specified in your instructions."""

    print("  Sending README to OpenRouter API for analysis...")
    system_prompt = build_system_prompt(technologies)
    response_text = client.chat(system_prompt, user_message)

    # Try to extract JSON from the response
    json_match = re.search(r'```(?:json)?\s*\n?(.*?)\n?```', response_text, re.DOTALL)
    if json_match:
        json_str = json_match.group(1).strip()
    else:
        json_str = response_text.strip()

    try:
        return json.loads(json_str)
    except json.JSONDecodeError as e:
        print(f"Warning: Could not parse AI response as JSON: {e}")
        print(f"Raw response (first 500 chars): {response_text[:500]}")
        print("\nAttempting to fix common JSON issues...")

        fixed = re.sub(r',\s*([}\]])', r'\1', json_str)
        try:
            return json.loads(fixed)
        except json.JSONDecodeError:
            print("Could not fix JSON. Please check the raw response above.")
            sys.exit(1)


# ============================================================================
# File Generators
# ============================================================================

def generate_roomodes(config: dict) -> str:
    """Generate .roomodes YAML content from the configuration."""
    modes = config.get("custom_modes", [])

    lines = ["customModes:"]

    for mode in modes:
        lines.append(f'  - slug: {mode["slug"]}')
        lines.append(f'    name: {mode["name"]}')

        role_def = mode.get("roleDefinition", "")
        if "\n" in role_def:
            lines.append("    roleDefinition: |-")
            for line in role_def.split("\n"):
                lines.append(f"      {line}")
        else:
            # Escape double quotes inside the string for YAML safety
            escaped = role_def.replace('"', '\\"')
            lines.append(f'    roleDefinition: "{escaped}"')

        when_to_use = mode.get("whenToUse", "")
        if when_to_use:
            if "\n" in when_to_use:
                lines.append("    whenToUse: |-")
                for line in when_to_use.split("\n"):
                    lines.append(f"      {line}")
            else:
                escaped = when_to_use.replace('"', '\\"')
                lines.append(f'    whenToUse: "{escaped}"')

        description = mode.get("description", "")
        if description:
            escaped = description.replace('"', '\\"')
            lines.append(f'    description: "{escaped}"')

        custom_instructions = mode.get("customInstructions", "")
        if custom_instructions:
            if "\n" in custom_instructions:
                lines.append("    customInstructions: |-")
                for line in custom_instructions.split("\n"):
                    lines.append(f"      {line}")
            else:
                escaped = custom_instructions.replace('"', '\\"')
                lines.append(f'    customInstructions: "{escaped}"')

        groups = mode.get("groups", ["read", "edit", "command"])
        lines.append("    groups:")
        for g in groups:
            if isinstance(g, list):
                lines.append(f"      - - {g[0]}")
                lines.append(f"        - fileRegex: {g[1]['fileRegex']}")
                if "description" in g[1]:
                    lines.append(f'          description: "{g[1]["description"]}"')
            else:
                lines.append(f"      - {g}")

        lines.append("    source: project")
        lines.append("")

    return "\n".join(lines)


def generate_database_schema_md(config: dict, tech_display: str) -> str:
    """Generate the database schema markdown file (single source of truth)."""
    schema = config.get("database_schema", {})
    entities = schema.get("entities", [])
    notes = schema.get("notes", "")

    lines = [
        "# Database Schema \u2014 Single Source of Truth",
        "",
        "> This file defines the database schema for the project.",
        "> ZooCode uses this as the authoritative reference when generating or modifying database-related code.",
        "> **Edit this file to reflect schema changes** \u2014 the AI agent will update code accordingly.",
        "",
        f"**Technology:** {tech_display}",
        f"**Last Updated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "",
        "---",
        "",
        "## Entities",
        "",
    ]

    for entity in entities:
        lines.append(f"### {entity['name']}")
        lines.append("")
        lines.append(f"{entity.get('description', '')}")
        lines.append("")

        fields = entity.get("fields", [])
        if fields:
            lines.append("#### Fields")
            lines.append("")
            lines.append("| Field | Type | Nullable | Description |")
            lines.append("|-------|------|----------|-------------|")
            for field in fields:
                nullable = "Yes" if field.get("nullable", False) else "No"
                lines.append(f"| `{field['name']}` | `{field['type']}` | {nullable} | {field.get('description', '')} |")
            lines.append("")

        relationships = entity.get("relationships", [])
        if relationships:
            lines.append("#### Relationships")
            lines.append("")
            for rel in relationships:
                lines.append(f"- **{rel['type'].replace('-', ' ').title()}** `{rel['target']}`: {rel.get('description', '')}")
            lines.append("")

        lines.append("---")
        lines.append("")

    indexes = schema.get("indexes", [])
    if indexes:
        lines.append("## Indexes")
        lines.append("")
        for idx in indexes:
            if isinstance(idx, dict):
                lines.append(f"- `{idx.get('name', 'unnamed')}`: {idx.get('description', '')}")
            else:
                lines.append(f"- {idx}")
        lines.append("")

    if notes:
        lines.append("## Additional Notes")
        lines.append("")
        lines.append(notes)
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## How to Modify This Schema")
    lines.append("")
    lines.append("1. Edit the entity definitions above (add/remove/modify fields, relationships, etc.)")
    lines.append("2. ZooCode will detect changes to this file and update:")
    lines.append("   - Database migration files")
    lines.append("   - Model/entity classes")
    lines.append("   - API endpoints that interact with changed entities")
    lines.append("   - Repository/data access layer code")
    lines.append("")

    return "\n".join(lines)


def generate_ui_specification_md(config: dict, tech_display: str) -> str:
    """Generate the UI specification markdown file (single source of truth)."""
    ui = config.get("ui_specification", {})
    pages = ui.get("pages", [])
    navigation = ui.get("navigation", {})
    theme = ui.get("theme", {})

    lines = [
        "# UI Specification \u2014 Single Source of Truth",
        "",
        "> This file defines the user interface specification for the project.",
        "> ZooCode uses this as the authoritative reference when generating or modifying UI code.",
        "> **Edit this file to reflect UI changes** \u2014 the AI agent will update code accordingly.",
        "",
        f"**Technology:** {tech_display}",
        f"**Last Updated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "",
        "---",
        "",
        "## Pages / Views",
        "",
    ]

    for page in pages:
        lines.append(f"### {page['name']}")
        lines.append("")
        if page.get("route"):
            lines.append(f"**Route:** `{page['route']}`")
            lines.append("")
        lines.append(f"{page.get('description', '')}")
        lines.append("")

        components = page.get("components", [])
        if components:
            lines.append("#### Components")
            lines.append("")
            lines.append("| Component | Type | Description |")
            lines.append("|-----------|------|-------------|")
            for comp in components:
                lines.append(f"| `{comp['name']}` | `{comp['type']}` | {comp.get('description', '')} |")
            lines.append("")

        actions = page.get("actions", [])
        if actions:
            lines.append("#### User Actions")
            lines.append("")
            for action in actions:
                lines.append(f"- {action}")
            lines.append("")

        lines.append("---")
        lines.append("")

    if navigation:
        lines.append("## Navigation Structure")
        lines.append("")
        if isinstance(navigation, dict):
            for key, value in navigation.items():
                lines.append(f"- **{key}:** {value}")
        else:
            lines.append(str(navigation))
        lines.append("")

    if theme:
        lines.append("## Theme & Styling")
        lines.append("")
        if isinstance(theme, dict):
            for key, value in theme.items():
                lines.append(f"- **{key}:** {value}")
        else:
            lines.append(str(theme))
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## How to Modify This Specification")
    lines.append("")
    lines.append("1. Edit the page/component definitions above")
    lines.append("2. ZooCode will detect changes to this file and update:")
    lines.append("   - UI component files (widgets, pages, views)")
    lines.append("   - Routing configuration")
    lines.append("   - Navigation components")
    lines.append("   - Style/theme files")
    lines.append("")

    return "\n".join(lines)


def generate_project_rules_md(config: dict) -> str:
    """Generate the project rules markdown file."""
    rules = config.get("project_rules", [])

    lines = [
        "# Project Development Rules",
        "",
        "> These rules guide ZooCode's behavior when working on this project.",
        "",
        "---",
        "",
        "## General Project Rules",
        "",
    ]

    for i, rule in enumerate(rules, 1):
        lines.append(f"{i}. {rule}")
        lines.append("")

    return "\n".join(lines)


def generate_agents_md(config: dict, project_name: str, tech_display: str) -> str:
    """Generate the AGENTS.md file."""
    lines = [
        f"# AGENTS.md \u2014 {project_name}",
        "",
        "This file provides guidance to AI agents when working with code in this repository.",
        "",
        f"**Technology:** {tech_display}",
        f"**Project:** {project_name}",
        "",
        "---",
        "",
        "## Key Configuration Files",
        "",
        "| File | Purpose |",
        "|------|---------|",
        "| `.roomodes` | Custom ZooCode modes for this project |",
        "| `.roo/rules/database-schema.md` | Database schema (single source of truth) |",
        "| `.roo/rules/ui-specification.md` | UI specification (single source of truth) |",
        "| `.roo/rules/project-rules.md` | Development rules and guidelines |",
        "",
        "## Architecture",
        "",
        f"**Project Summary:** {config.get('project_summary', 'N/A')}",
        "",
        "### Database",
        "",
        "- The database schema is defined in `.roo/rules/database-schema.md`",
        "- This is the **single source of truth** for all data models",
        "- When modifying the schema, edit the file FIRST, then update code accordingly",
        "",
        "### User Interface",
        "",
        "- The UI specification is defined in `.roo/rules/ui-specification.md`",
        "- This is the **single source of truth** for all UI components and pages",
        "- When modifying the UI, edit the file FIRST, then update code accordingly",
        "",
        "## Development Workflow",
        "",
        "1. Schema/UI changes: Update the respective `.roo/rules/` file first",
        "2. ZooCode will use these files as reference when generating or modifying code",
        "3. Always maintain consistency between the specification files and actual implementation",
        "",
    ]

    detected_frameworks = config.get("detected_frameworks", [])
    if detected_frameworks:
        lines.extend([
            "## Detected Frameworks & Libraries",
            "",
        ])
        for fw in detected_frameworks:
            lines.append(f"- {fw}")
        lines.append("")

    return "\n".join(lines)


def generate_tech_rules(config: dict, technologies: dict, tech_key: str) -> str:
    """Get technology-specific rules from the configuration.
    
    The rules content is taken directly from the 'rules' field of the
    technology definition in the technologies config file.
    """
    if tech_key in technologies:
        return technologies[tech_key].get("rules", "")
    return ""


# ============================================================================
# Main Application
# ============================================================================

def read_readme(path: str) -> str:
    """Read the README.md file."""
    readme_path = Path(path)
    if not readme_path.exists():
        print(f"Error: File not found: {path}")
        sys.exit(1)

    with open(readme_path, "r", encoding="utf-8") as f:
        content = f.read()

    if not content.strip():
        print(f"Error: File is empty: {path}")
        sys.exit(1)

    return content


def get_project_info(readme_path: str) -> tuple:
    """Get project name and path from user or arguments."""
    readme_dir = Path(readme_path).parent.resolve()
    default_name = readme_dir.name

    print("\n" + "=" * 60)
    print("  ZooCode Init \u2014 Project Configuration Generator")
    print("=" * 60 + "\n")

    project_name = input(f"Project name [{default_name}]: ").strip()
    if not project_name:
        project_name = default_name

    project_path = input(f"Project path [{readme_dir}]: ").strip()
    if not project_path:
        project_path = str(readme_dir)

    project_path = Path(project_path).resolve()
    if not project_path.exists():
        create = input(f"Directory {project_path} does not exist. Create it? [Y/n]: ").strip().lower()
        if create in ("", "y", "yes"):
            project_path.mkdir(parents=True, exist_ok=True)
        else:
            print("Aborted.")
            sys.exit(0)

    return project_name, str(project_path)


def create_configuration_files(project_path: str, config: dict, project_name: str,
                                tech_key: str, technologies: dict):
    """Create all ZooCode configuration files."""
    base_path = Path(project_path)
    tech_display = get_technology_display(technologies, tech_key)

    # Create .roo/rules/ directory
    rules_dir = base_path / ".roo" / "rules"
    rules_dir.mkdir(parents=True, exist_ok=True)

    # Create technology-specific rules directory
    tech_rules_dir = base_path / ".roo" / f"rules-{tech_key}"
    tech_rules_dir.mkdir(parents=True, exist_ok=True)

    files_to_create = []

    # 1. .roomodes
    roomodes_content = generate_roomodes(config)
    roomodes_path = base_path / ".roomodes"
    files_to_create.append((str(roomodes_path), roomodes_content))

    # 2. .roo/rules/database-schema.md
    db_schema_content = generate_database_schema_md(config, tech_display)
    db_schema_path = rules_dir / "database-schema.md"
    files_to_create.append((str(db_schema_path), db_schema_content))

    # 3. .roo/rules/ui-specification.md
    ui_spec_content = generate_ui_specification_md(config, tech_display)
    ui_spec_path = rules_dir / "ui-specification.md"
    files_to_create.append((str(ui_spec_path), ui_spec_content))

    # 4. .roo/rules/project-rules.md
    project_rules_content = generate_project_rules_md(config)
    project_rules_path = rules_dir / "project-rules.md"
    files_to_create.append((str(project_rules_path), project_rules_content))

    # 5. AGENTS.md
    agents_content = generate_agents_md(config, project_name, tech_display)
    agents_path = base_path / "AGENTS.md"
    files_to_create.append((str(agents_path), agents_content))

    # 6. Technology-specific rules (from external config)
    tech_rules_content = generate_tech_rules(config, technologies, tech_key)
    if tech_rules_content:
        tech_rules_path = tech_rules_dir / f"{tech_key}-rules.md"
        files_to_create.append((str(tech_rules_path), tech_rules_content))

    # Write all files
    created_files = []
    for filepath, content in files_to_create:
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        created_files.append(str(path))

    return created_files


def print_summary(project_name: str, project_path: str, tech_key: str,
                  technologies: dict, config: dict, created_files: list):
    """Print a summary of what was created."""
    tech_display = get_technology_display(technologies, tech_key)

    print("\n" + "=" * 60)
    print("  Configuration Complete!")
    print("=" * 60)
    print(f"\n  Project: {project_name}")
    print(f"  Path:    {project_path}")
    print(f"  Tech:    {tech_display} ({tech_key})")
    print(f"\n  Project Summary:")
    print(f"  {config.get('project_summary', 'N/A')}")
    print(f"\n  Detected Frameworks: {', '.join(config.get('detected_frameworks', []))}")

    entities = config.get("database_schema", {}).get("entities", [])
    print(f"\n  Database Entities: {len(entities)}")
    for entity in entities:
        print(f"    - {entity['name']} ({len(entity.get('fields', []))} fields)")

    pages = config.get("ui_specification", {}).get("pages", [])
    print(f"\n  UI Pages: {len(pages)}")
    for page in pages:
        print(f"    - {page['name']} ({page.get('route', 'no route')})")

    modes = config.get("custom_modes", [])
    print(f"\n  Custom Modes: {len(modes)}")
    for mode in modes:
        print(f"    - {mode['name']} ({mode['slug']})")

    print(f"\n  Created Files:")
    for f in created_files:
        rel = os.path.relpath(f, project_path)
        print(f"    \u2713 {rel}")

    print(f"\n  Next Steps:")
    print(f"    1. Open {project_path} in VS Code with ZooCode installed")
    print(f"    2. Review and customize the generated configuration files")
    print(f"    3. Edit .roo/rules/database-schema.md to refine your data model")
    print(f"    4. Edit .roo/rules/ui-specification.md to refine your UI design")
    print(f"    5. Use ZooCode's Architect mode to plan implementation")
    print(f"    6. Use ZooCode's Code mode to build your project\n")


def main():
    parser = argparse.ArgumentParser(
        description="ZooCode Init \u2014 AI-Powered Project Configuration Generator for ZooCode Agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""\
            Examples:
              python zoocode_init.py --readme ./my-project/README.md
              python zoocode_init.py --readme ./README.md --project-name "My App" --project-path ./output
              python zoocode_init.py --readme ./README.md --technologies ./my-tech.yaml
              
            Environment Variables:
              OPENROUTER_API_KEY    Your OpenRouter API key (required)
              OPENROUTER_MODEL      Model to use (default: anthropic/claude-sonnet-4)
              TECHNOLOGIES_PATH     Path to technologies config (default: technologies.yaml)
        """),
    )
    parser.add_argument("--readme", "-r", required=True, help="Path to the project README.md file")
    parser.add_argument("--project-name", "-n", help="Project name (prompted if not provided)")
    parser.add_argument("--project-path", "-p", help="Project output path (prompted if not provided)")
    parser.add_argument("--model", "-m", help="OpenRouter model to use (overrides OPENROUTER_MODEL env var)")
    parser.add_argument("--api-key", "-k", help="OpenRouter API key (overrides OPENROUTER_API_KEY env var)")
    parser.add_argument("--technologies", "-t",
                        help=f"Path to technologies configuration file (default: {DEFAULT_TECHNOLOGIES_PATH})")
    parser.add_argument("--non-interactive", action="store_true", help="Run without interactive prompts")

    args = parser.parse_args()

    # Get API key
    api_key = args.api_key or os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        print("Error: OpenRouter API key is required.")
        print("Set OPENROUTER_API_KEY environment variable or use --api-key flag.")
        sys.exit(1)

    # Get model
    model = args.model or os.environ.get("OPENROUTER_MODEL", "anthropic/claude-sonnet-4")

    # Load technologies configuration
    tech_path = args.technologies or os.environ.get("TECHNOLOGIES_PATH", DEFAULT_TECHNOLOGIES_PATH)
    print(f"Loading technologies from: {tech_path}")
    technologies = load_technologies(tech_path)
    print(f"  Loaded {len(technologies)} technology definitions: {', '.join(technologies.keys())}")

    # Read README
    print(f"\nReading README from: {args.readme}")
    readme_content = read_readme(args.readme)

    # Detect technology
    detected_tech = detect_technology(readme_content, technologies)
    if detected_tech:
        print(f"Detected technology: {get_technology_display(technologies, detected_tech)}")
    else:
        print("Could not auto-detect technology from README.")

    # Get project info
    if args.non_interactive:
        if not args.project_name or not args.project_path:
            print("Error: --project-name and --project-path are required in non-interactive mode.")
            sys.exit(1)
        project_name = args.project_name
        project_path = args.project_path
    else:
        project_name = args.project_name
        project_path = args.project_path
        if not project_name or not project_path:
            name, path = get_project_info(args.readme)
            project_name = project_name or name
            project_path = project_path or path

    # Initialize OpenRouter client
    client = OpenRouterClient(api_key=api_key, model=model)
    print(f"\nUsing model: {model}")

    # Generate configuration
    print("\nAnalyzing README and generating ZooCode configuration...")
    config = generate_configuration(client, readme_content, detected_tech, technologies)

    # Determine technology key — use AI's choice if it matches a configured key
    ai_tech = config.get("technology", "")
    if ai_tech in technologies:
        tech_key = ai_tech
    elif detected_tech and detected_tech in technologies:
        tech_key = detected_tech
    else:
        # Fallback: pick the first available technology
        tech_key = list(technologies.keys())[0]
        print(f"Warning: Could not match technology. Falling back to '{tech_key}'")

    print(f"Technology for configuration: {get_technology_display(technologies, tech_key)} ({tech_key})")

    # Create files
    print(f"\nCreating configuration files in: {project_path}")
    created_files = create_configuration_files(project_path, config, project_name, tech_key, technologies)

    # Print summary
    print_summary(project_name, project_path, tech_key, technologies, config, created_files)


if __name__ == "__main__":
    main()
