# ZooCode Init

> AI-Powered Project Configuration Generator for the [ZooCode](https://github.com/Zoo-Code-Org/Zoo-Code) AI Coding Agent

ZooCode Init reads your project's `README.md`, analyzes it with AI via the [OpenRouter](https://openrouter.ai/) API, and generates a complete ZooCode agent configuration — including separate **single-source-of-truth** files for your database schema and UI specification.

## What It Does

1. **Reads** your project `README.md`
2. **Detects** the target technology from your configured technology definitions
3. **Analyzes** the project description using an LLM via OpenRouter
4. **Generates** ZooCode configuration files:
   - `.roomodes` — Custom ZooCode modes tailored to your project
   - `.roo/rules/database-schema.md` — Database schema (single source of truth)
   - `.roo/rules/ui-specification.md` — UI specification (single source of truth)
   - `.roo/rules/project-rules.md` — Development rules and guidelines
   - `AGENTS.md` — Agent guidance file
   - `.roo/rules-{tech}/{tech}-rules.md` — Technology-specific rules (from your config)

## Why?

When developing with ZooCode, having well-structured configuration files dramatically improves the AI agent's output quality. This tool automates the creation of these files based on your project description, ensuring:

- **Database schema** is defined upfront as a reference for all data-related code generation
- **UI specification** serves as the blueprint for all frontend work
- **Custom modes** are tailored to your project's specific needs
- **Rules** enforce consistent coding standards and patterns

When you later modify the database schema or UI specification files, ZooCode will use them as the authoritative reference to update code accordingly.

## Prerequisites

- Python 3.10+
- An [OpenRouter](https://openrouter.ai/) API key (see below for setup)
- A project `README.md` describing your project

## Installation

```bash
cd zoocode-init
pip install -r requirements.txt
```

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

You have three options to provide the key:

**Option A: Environment Variable (Recommended)**
```bash
export OPENROUTER_API_KEY="sk-or-v1-..."
```
Add this to your `~/.bashrc`, `~/.zshrc`, or `~/.profile` to persist it.

**Option B: Command Line Argument**
```bash
python zoocode_init.py --api-key "sk-or-v1-..." --readme ./README.md
```

**Option C: `.env` File**
Create a `.env` file in the zoocode-init directory:
```
OPENROUTER_API_KEY=sk-or-v1-...
```
Then load it before running (or use a tool like `direnv`).

### Step 4: Choose a Model (Optional)

By default, ZooCode Init uses `anthropic/claude-sonnet-4` — a fast, capable model that works well for configuration generation. You can use any model available on OpenRouter.

**How to choose:**

1. Browse available models at [https://openrouter.ai/models](https://openrouter.ai/models)
2. Each model has a page showing its capabilities, pricing, and context window
3. Copy the **model ID** (format: `provider/model-name`)

**Popular models for this tool:**

| Model ID | Provider | Quality | Speed | Cost |
|----------|----------|---------|-------|------|
| `anthropic/claude-sonnet-4` | Anthropic | Excellent | Fast | $$ |
| `anthropic/claude-3.5-sonnet` | Anthropic | Excellent | Fast | $$ |
| `openai/gpt-4o` | OpenAI | Excellent | Fast | $$ |
| `openai/gpt-4o-mini` | OpenAI | Good | Very Fast | $ |
| `google/gemini-2.5-pro-preview` | Google | Excellent | Fast | $ |
| `google/gemini-2.0-flash-001` | Google | Good | Very Fast | $ |
| `meta-llama/llama-3.3-70b-instruct` | Meta | Good | Fast | $ |
| `deepseek/deepseek-chat` | DeepSeek | Good | Fast | $ |
| `mistralai/mistral-large` | Mistral | Good | Fast | $$ |

**Configure the model:**

```bash
# Via environment variable
export OPENROUTER_MODEL="openai/gpt-4o"

# Via command line
python zoocode_init.py --model "openai/gpt-4o" --readme ./README.md
```

**Tips:**
- For best results, use models with large context windows (100K+) since your README and the system prompt are both sent
- Claude and GPT-4o models produce the most structured and reliable JSON output
- Cheaper models (GPT-4o-mini, Gemini Flash) work well for simpler projects
- Check [OpenRouter pricing](https://openrouter.ai/models) — costs vary significantly between models

## Quick Start

```bash
# 1. Set your API key
export OPENROUTER_API_KEY="sk-or-v1-..."

# 2. Run the tool
python zoocode_init.py --readme /path/to/your/project/README.md
```

The tool will:
1. Load technology definitions from `technologies.yaml`
2. Auto-detect the technology from your README
3. Prompt you for project name and output path
4. Generate all configuration files

## Usage

### Basic

```bash
python zoocode_init.py --readme ./my-project/README.md
```

### Full Options

```bash
python zoocode_init.py \
    --readme ./my-project/README.md \
    --project-name "My Awesome App" \
    --project-path ./my-project \
    --technologies ./my-tech.yaml \
    --api-key sk-or-... \
    --model anthropic/claude-sonnet-4
```

### Using Environment Variables

```bash
export OPENROUTER_API_KEY="sk-or-..."
export OPENROUTER_MODEL="anthropic/claude-sonnet-4"  # optional
export TECHNOLOGIES_PATH="./my-tech.yaml"              # optional

python zoocode_init.py --readme ./README.md
```

### Non-Interactive Mode

```bash
python zoocode_init.py \
    --readme ./README.md \
    --project-name "MyApp" \
    --project-path ./output \
    --non-interactive
```

## Command Line Arguments

| Argument | Short | Description | Required |
|----------|-------|-------------|----------|
| `--readme` | `-r` | Path to the project README.md | Yes |
| `--project-name` | `-n` | Project name | No (prompted) |
| `--project-path` | `-p` | Output path for config files | No (prompted) |
| `--technologies` | `-t` | Path to technologies config file | No |
| `--model` | `-m` | OpenRouter model to use | No |
| `--api-key` | `-k` | OpenRouter API key | No (uses env var) |
| `--non-interactive` | | Run without prompts | No |

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `OPENROUTER_API_KEY` | Your OpenRouter API key | (required) |
| `OPENROUTER_MODEL` | Model to use for analysis | `anthropic/claude-sonnet-4` |
| `TECHNOLOGIES_PATH` | Path to technologies config | `technologies.yaml` |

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
python zoocode_init.py --readme ./README.md --technologies technologies.json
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

## Generated File Structure

```
your-project/
├── .roomodes                          # Custom ZooCode modes
├── AGENTS.md                          # Agent guidance
└── .roo/
    └── rules/
        ├── database-schema.md         # Database schema (single source of truth)
        ├── ui-specification.md        # UI specification (single source of truth)
        ├── project-rules.md           # Development rules
        └── rules-{tech}/
            └── {tech}-rules.md        # Technology-specific rules (from config)
```

## How to Use the Generated Configuration

1. **Open your project** in VS Code with [ZooCode](https://marketplace.visualstudio.com/items?itemName=ZooCodeOrganization.zoo-code) installed
2. **Review** the generated configuration files
3. **Customize** as needed:
   - Edit `.roo/rules/database-schema.md` to refine your data model
   - Edit `.roo/rules/ui-specification.md` to refine your UI design
   - Adjust `.roomodes` if you want different custom modes
4. **Start developing** — ZooCode will use these files as reference during code generation
5. **Iterate** — When you change the schema or UI spec files, ZooCode will adapt its code generation accordingly

## License

MIT
