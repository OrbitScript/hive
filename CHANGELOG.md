# Changelog

## [1.0.0] - 2026-04-18

### Added
- Queen agent that decomposes tasks and assigns specialist workers
- 6 worker personalities: Analyst, Builder, Critic, Visionary, Researcher, Devil's Advocate
- Live terminal dashboard with real-time agent status at 6fps
- Parallel worker execution via Python threads
- Provider-agnostic: works with Anthropic, OpenAI, Ollama, Groq, and any OpenAI-compatible API
- Interactive mode for multi-task sessions
- Setup wizard with provider selection
- `--file` flag to attach file content to tasks
- Activity log with timestamped events
- Zero external dependencies — pure Python stdlib
