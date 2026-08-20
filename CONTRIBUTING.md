# Contributing

Obrigado por ajudar a deixar os agentes mais divertidos sem sacrificar previsibilidade.

## Desenvolvimento local

1. Clone o repositório.
2. Rode `npm test` ou `python3 -m unittest discover -s tests -v`.
3. Valide os manifestos com `npm run check:json`.
4. Para testar o OpenCode, use `OPENCODE_TUI_CONFIG="$PWD/opencode/tui.json" opencode`.
5. Para testar o Codex, adicione o repositório como marketplace local e inicie uma nova sessão.

## Regras de comportamento

- Nunca altere código, comandos, logs, diffs ou saídas estruturadas.
- Não adicione dependências de rede ou telemetria.
- Atualize o `CHANGELOG.md` quando modificar o comportamento.
- Mantenha as instruções do skill curtas e explícitas.
