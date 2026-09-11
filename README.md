# ZooCode Init

> AI-Powered Project Configuration Generator for the [ZooCode](https://github.com/Zoo-Code-Org/Zoo-Code) AI Coding Agent

ZooCode Init reads your project's `README.md`, analyzes it with AI via the [OpenRouter](https://openrouter.ai/) API, and generates a complete ZooCode agent configuration — including separate **single-source-of-truth** files for your database schema and UI specification.

## Table of Contents

1. [What It Does](#what-it-does)
2. [Installation & Uninstallation](#installation--uninstallation)
3. [Preparing Your Project for Best Results](#preparing-your-project-for-best-results)
4. [How to Use the Tool](#how-to-use-the-tool)
5. [OpenRouter API Setup](#openrouter-api-setup)
6. [How Technology Detection Works](#how-technology-detection-works)
7. [Technology Configuration](#technology-configuration)
8. [Generated File Structure](#generated-file-structure)
9. [Working With the Generated Configuration](#working-with-the-generated-configuration)
10. [Troubleshooting](#troubleshooting)

---

## What It Does

1. **Reads** your project `README.md`
2. **Detects** the target technology from your *configured technology definitions*
   (see [How Technology Detection Works](#how-technology-detection-works))
3. **Analyzes** the project description using an LLM via OpenRouter
4. **Generates** ZooCode configuration files (aligned with the current Zoo Code docs):
   - `.roomodes` — Custom ZooCode modes in the preferred YAML format (every mode gets a `whenToUse` field for orchestration)
   - `.roo/rules/01-database-schema.md` — Database schema (single source of truth)
   - `.roo/rules/02-ui-specification.md` — UI specification (single source of truth)
   - `.roo/rules/03-project-rules.md` — Development rules and guidelines
   - `AGENTS.md` — Agent guidance file (with `AGENTS.local.md` override hint)
   - `.roo/rules-{tech}/01-{tech}-rules.md` — Technology-specific rules (from your config)
   - `.rooignore` — Optional starter file (with `--rooignore`)

---

## Installation & Uninstallation

### Install (one command)

```bash
./install.sh
```

The installer picks the best available method automatically:

| Priority | Method | Requirement | Result |
|----------|--------|-------------|--------|
| 1 | **pipx** (preferred) | `pipx` installed | Isolated install, `zoocode-init` global |
| 2 | **uv** | `uv` installed | `uv tool install`, equally isolated |
| 3 | **Plain venv** (fallback) | Python 3.10+ | venv at `~/.local/share/zoocode-init-venv`, wrapper at `~/.local/bin/zoocode-init` |

Afterwards the tool runs from **any directory**:

```bash
zoocode-init --readme /path/to/your/project/README.md
```

**Updating** to a newer version of this repository:

```bash
./install.sh --update
```

### Uninstall

Depending on how it was installed:

```bash
# Installed via pipx:
pipx uninstall zoocode-init

# Installed via uv:
uv tool uninstall zoocode-init

# Installed via the venv fallback:
rm -rf ~/.local/share/zoocode-init-venv
rm ~/.local/bin/zoocode-init
```

<details>
<summary>Manual installation (alternative)</summary>

```bash
cd zoocode-init
pip install -r requirements.txt
python zoocode_init.py --readme ./README.md
```

</details>

---

## Preparing Your Project for Best Results

The quality of the generated configuration depends directly on the quality of your `README.md`.
The AI can only generate what the README describes. Use this checklist:

### 1. Describe the Domain, Not the Implementation

✅ **Good:**

```markdown
The application manages invoices. Each invoice belongs to exactly one customer
and contains multiple line items. Customers can have several invoices.
Overdue invoices trigger reminder emails.
```

❌ **Too vague:**

```markdown
An invoice app.
```

### 2. List Your Entities and Their Fields

Name every business object with its important attributes — this becomes the
**database schema** (single source of truth):

```markdown
### Entities
- **Customer**: name, email, VAT ID, created-at
- **Invoice**: number, date, due-date, status (draft/sent/paid/overdue), total
- **LineItem**: description, quantity, unit-price
```

### 3. Describe Relationships Explicitly

```markdown
- A Customer has many Invoices
- An Invoice has many LineItems
- Deleting a customer deletes their invoices (cascade)
```

### 4. Enumerate the Pages/Views of the UI

For each page: purpose, key components, and what the user can do there —
this becomes the **UI specification**:

```markdown
### Pages
- **Invoice List** (/invoices): table with filter by status, actions: create, open, delete
- **Invoice Detail** (/invoices/:id): form with line items editor, actions: save, mark as paid, export PDF
- **Dashboard** (/): KPI cards, chart of revenue by month
```

### 5. Mention the Technology Stack by Name

The auto-detection matches keywords from your `technologies.yaml` against the
README. Spell out framework names:

```markdown
Built with ASP.NET Core 10, Entity Framework Core and PostgreSQL 17.
The frontend uses Blazor with Tailwind CSS.
```

### 6. State Roles and Permissions

```markdown
Roles: Admin, Accountant, Viewer.
- Admin: full access, manages users
- Accountant: creates and edits invoices
- Viewer: read-only
```

### 7. Define What You Do NOT Want (Optional but Valuable)

```markdown
- No user self-registration; users are created by admins only
- Monetary amounts as decimal, never float
- All API endpoints require authentication
```

### 8. Keep It in One File

One `README.md` (German or English, both work) containing all of the above.
A 1–3 page README yields noticeably better results than 5 bullet points —
the entire content is sent to the model.

### Quick Quality Check

| Question | If "no"… |
|----------|----------|
| Can someone unfamiliar rebuild the data model from the README? | Add entities/fields |
| Are all pages/views named with their purpose? | Add UI section |
| Is the tech stack named explicitly (framework + version)? | Add tech section |
| Are user roles and permissions defined? | Add roles section |
| Are boundaries/constraints ("no X", "Y must always") listed? | Add constraints section |

---

## How to Use the Tool

### Quick Start

```bash
# 1. Set your API key (once)
export OPENROUTER_API_KEY="sk-or-v1-..."

# 2. Run the tool — from anywhere
zoocode-init --readme /path/to/your/project/README.md
```

The tool will:
1. Load technology definitions from `technologies.yaml`
2. Auto-detect the technology from your README
3. Prompt you for project name and output path
4. Generate all configuration files

### Command Line Arguments

| Argument | Short | Description | Required |
|----------|-------|-------------|----------|
| `--readme` | `-r` | Path to the project README.md | Yes |
| `--project-name` | `-n` | Project name | No (prompted) |
| `--project-path` | `-p` | Output path for config files | No (prompted) |
| `--technologies` | `-t` | Path to technologies config file | No |
| `--model` | `-m` | OpenRouter model to use | No |
| `--api-key` | `-k` | OpenRouter API key | No (uses env var) |
| `--non-interactive` | | Run without prompts | No |
| `--rooignore` | | Also generate a starter `.rooignore` file | No |
| `--force` | | Overwrite existing config files without `.bak` backups | No |
| `--dry-run` | | Show what would be created without writing files (still calls the API) | No |

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `OPENROUTER_API_KEY` | Your OpenRouter API key | (required) |
| `OPENROUTER_MODEL` | Model to use for analysis | `anthropic/claude-sonnet-4` |
| `TECHNOLOGIES_PATH` | Path to technologies config | `technologies.yaml` |

### Typical Workflows

**First run (interactive):**

```bash
zoocode-init --readme ./my-project/README.md
```

**CI / scripted runs:**

```bash
zoocode-init \
    --readme ./README.md \
    --project-name "MyApp" \
    --project-path ./output \
    --non-interactive
```

**Preview before writing anything** (the API is still called):

```bash
zoocode-init --readme ./README.md --dry-run
```

**Re-run after improving your README:**

```bash
# Existing files are backed up automatically (.roomodes -> .roomodes.bak)
zoocode-init --readme ./README.md
```

Use `--force` to skip the `.bak` backups.

---

## OpenRouter API Setup

ZooCode Init uses the [OpenRouter](https://openrouter.ai/) API to analyze your README and generate optimal configurations. OpenRouter is a unified API gateway that provides access to hundreds of AI models (Claude, GPT, Gemini, Llama, Mistral, etc.) through a single API.

### Step 1: Create an OpenRouter Account

1. Go to [https://openrouter.ai/](https://openrouter.ai/)
2. Click **Sign Up** and create an account (you can sign in with Google, GitHub, or email)
3. Once logged in, go to your [Dashboard](https://openrouter.ai/settings/keys)

### Step 2: Get Your API Key

1. In the OpenRouter Dashboard, navigate to **Keys** (or go to [https://openrouter.ai/settings/keys](https://openrouter.ai/settings/keys))
2. Click **Create Key**
3. Give it a name (e.g., "ZooCode Init")
4. Copy the key — it starts with `sk-or-v1-...`
5. **Store it securely** — you won't be able to see it again

### Step 3: Configure the API Key

**Option A: Environment Variable (Recommended)**
```bash
export OPENROUTER_API_KEY="sk-or-v1-..."
```
Add this to your `~/.bashrc`, `~/.zshrc`, or `~/.profile` to persist it.

**Option B: Command Line Argument**
```bash
zoocode-init --api-key "sk-or-v1-..." --readme ./README.md
```

**Option C: `.env` File**
Create a `.env` file in the zoocode-init directory:
```
OPENROUTER_API_KEY=sk-or-v1-...
```
Then load it before running (or use a tool like `direnv`).

### Step 4: Choose a Model (Optional)

By default, ZooCode Init uses `anthropic/claude-sonnet-4` — a fast, capable model that works well for configuration generation. You can use any model available on OpenRouter.

**Configure the model:**

```bash
# Via environment variable
export OPENROUTER_MODEL="openai/gpt-4o"

# Via command line
zoocode-init --model "openai/gpt-4o" --readme ./README.md
```

**Tips:**
- For best results, use models with large context windows (100K+) since your README and the system prompt are both sent
- Claude and GPT-4o models produce the most structured and reliable JSON output
- Cheaper models (GPT-4o-mini, Gemini Flash) work well for simpler projects
- Check [OpenRouter pricing](https://openrouter.ai/models) — costs vary significantly between models

---

## How Technology Detection Works

*"Detects the target technology from your configured technology definitions"*
means: the tool does **not** guess out of thin air — you define which technologies
it may choose from, and it matches them against your README.

**The mechanism ([`detect_technology()`](zoocode_init.py:141)):**

1. You list technologies in `technologies.yaml` (or pass your own file via
   `--technologies` / `TECHNOLOGIES_PATH`)
2. Each technology has a `framework_hints` list of keywords
3. The tool lowercases your README and **counts how often each keyword occurs**
   for every configured technology
4. The technology with the **highest total keyword count** wins and is proposed
   to the AI as the project's technology

**Example:** Your README mentions *"ASP.NET Core", "Entity Framework" twice and
"C#" once* → the `aspnet` entry scores high because its hints include
`asp.net`, `entity framework`, `c#` → detected: **ASP.NET (C#)**.

**Where the definitions live and how you define them:**

- The default definitions are in [`technologies.yaml`](technologies.yaml)
  next to the tool (ASP.NET, Python, Flutter are pre-configured)
- To define your **own** technology, create a YAML file with the format below
  and pass it via `--technologies my-tech.yaml`:

  ```yaml
  my-tech:
    display: "Human-readable name"          # shown in summaries
    framework_hints: ["keyword1", "c#", ...] # keywords the tool counts in the README
    rules: |                                 # rules written to .roo/rules-{tech}/
      # Development rules for this stack
      ...
  ```

- Detection happens **before** the AI call; if no keyword scores higher than
  zero, detection returns nothing and the AI itself picks the best matching
  configured key from the README content

**Practical tip:** The pre-configured entries cover common stacks. Only add a
custom entry if (a) your stack is missing and the AI keeps choosing the wrong
key, or (b) you want project-specific rules injected into `.roo/rules-{tech}/`.

Full format reference: [Technology Configuration](#technology-configuration)

---

## Technology Configuration

Technology stacks are defined externally in a YAML or JSON configuration file. This means you can define **any** technology — not just the pre-configured ones.

### Default: `technologies.yaml`

A default configuration file with ASP.NET, Python, and Flutter definitions is included. The file is loaded from the current directory or from the path specified via `--technologies` / `TECHNOLOGIES_PATH`.

### Configuration Format

```yaml
<tech_key>:
  display: "Human-readable name"
  framework_hints: ["keyword1", "keyword2", ...]  # for auto-detection
  extensions: [".ext1", ".ext2"]                   # optional
  rules: |                                         # markdown rules
    # Technology-specific development rules
    ...
```

### Required Fields

| Field | Type | Description |
|-------|------|-------------|
| `display` | string | Human-readable technology name |
| `framework_hints` | list of strings | Keywords for auto-detection from README (case-insensitive) |
| `rules` | string (markdown) | Technology-specific rules written to `.roo/rules-{tech}/` |

### Optional Fields

| Field | Type | Description |
|-------|------|-------------|
| `extensions` | list of strings | File extensions for documentation purposes |

### Example: Adding a Custom Technology

```yaml
# My custom Rust + Actix stack
rust-actix:
  display: "Rust (Actix Web)"
  extensions:
    - ".rs"
    - "Cargo.toml"
  framework_hints:
    - "rust"
    - "actix"
    - "tokio"
    - "serde"
    - "cargo"
    - "diesel"
    - "sqlx"
  rules: |
    # Rust Development Rules

    ## Coding Standards
    - Follow the Rust API Guidelines
    - Use `cargo fmt` and `cargo clippy` before committing
    - Prefer `Result<T, E>` over panics
    - Use `thiserror` for library errors, `anyhow` for application errors

    ## Async
    - Use `tokio` as the async runtime
    - Avoid blocking operations in async contexts
    - Use `tokio::spawn` for concurrent tasks

    ## Database
    - Use `sqlx` or `diesel` for database access
    - Always use parameterized queries
    - Use migrations for schema changes

    ## Testing
    - Write unit tests in the same file using `#[cfg(test)]`
    - Use integration tests in the `tests/` directory
    - Use `mockall` for mocking traits
```

### Using JSON Instead of YAML

If you prefer JSON, save the configuration as `.json`:

```bash
zoocode-init --readme ./README.md --technologies technologies.json
```

```json
{
  "python": {
    "display": "Python",
    "framework_hints": ["python", "django", "fastapi"],
    "rules": "# Python Rules\n\n- Follow PEP 8\n- Use type hints\n"
  }
}
```

---

## Generated File Structure

```
your-project/
├── .roomodes                                  # Custom ZooCode modes (YAML)
├── AGENTS.md                                  # Agent guidance (Agent Rules Standard)
├── .rooignore                                 # Context exclusions (with --rooignore)
└── .roo/
    ├── rules/                                 # Workspace-wide rules (loaded alphabetically)
    │   ├── 01-database-schema.md              # Database schema (single source of truth)
    │   ├── 02-ui-specification.md             # UI specification (single source of truth)
    │   └── 03-project-rules.md                # Development rules
    └── rules-{tech}/                          # Mode/tech-specific rules
        └── 01-{tech}-rules.md                 # Technology-specific rules (from config)
```

> Numeric filename prefixes enforce a deterministic loading order, because
> Zoo Code loads rules alphabetically.

---

## Working With the Generated Configuration

1. **Open your project** in VS Code with [ZooCode](https://marketplace.visualstudio.com/items?itemName=ZooCodeOrganization.zoo-code) installed
2. **Review** the generated configuration files
3. **Customize** as needed:
   - Edit `.roo/rules/01-database-schema.md` to refine your data model
   - Edit `.roo/rules/02-ui-specification.md` to refine your UI design
   - Adjust `.roomodes` if you want different custom modes
4. **Start developing** — ZooCode will use these files as reference during code generation
5. **Iterate** — When you change the schema or UI spec files, ZooCode will adapt its code generation accordingly
6. **Personal overrides** (optional): Create an `AGENTS.local.md` next to `AGENTS.md`
   for personal rules that stay out of version control

---

## Troubleshooting

| Problem | Cause | Solution |
|---------|-------|----------|
| `OpenRouter API key is required.` | Key not set | `export OPENROUTER_API_KEY="sk-or-v1-..."` or use `--api-key` |
| `Could not auto-detect technology` | README lacks tech keywords | Name frameworks explicitly (see [Preparation](#preparing-your-project-for-best-results)) or pass `--technologies` with a custom config |
| `Warning: Could not match technology` | AI chose an unknown key | Ensure a matching key exists in `technologies.yaml` |
| Existing configs were overwritten | Expected behavior | Restore from `.bak` files, or use `--dry-run` next time |
| Poor generated schema/UI spec | README too thin | Follow the [preparation checklist](#preparing-your-project-for-best-results) and re-run |
| YAML error in `.roomodes` after manual editing | Invalid YAML | The tool validates before writing; if you edited manually, check indentation (spaces, not tabs) |

---

## License

MIT
