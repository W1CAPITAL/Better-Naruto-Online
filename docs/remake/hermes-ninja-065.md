# Hermes Ninja — integração inicial BNO 0.6.5

Base: build/play-win-065-br, commit 20397b6f. Abra Central BR → HERMES NINJA • DIAGNÓSTICO. A primeira versão coordena evidências locais já existentes, sem executar o cliente ou consultar rede. Reutiliza o inventário carregado, resultado da instalação, lembretes locais e JSON do calendário no Central-BR.html, sem executar scripts. A interface usa o worker existente do launcher. Histórico SQLite em user_data_dir()/hermes.sqlite3, máximo 100 observações alteradas consecutivas. Nenhuma nota de lembrete, caminho privado, credencial ou dado jurídico é persistido. Não há serviço residente nem dependência adicional. O índice não prova integridade SHA-256 ou disponibilidade no jogo. O calendário aceita apenas o esquema datado de dezembro de 2026 e distingue anúncio, expiração e ausência. Revisar esquema no próximo ciclo; não inventar elegibilidade.

## Proveniência
- Infinitum lib/hermes-snapshot-reconciliation.mjs: evidência posterior e identidade.
- Infinitum supabase/functions/blackhole-hermes-scan/core.mjs: fila limitada e priorização.
- LexisPredict supabase/functions/hermes-background/core.mjs: normalização e preservação.
- LexisPredict src/lib/hermes-diagnostics-policy.ts: indicadores e lacunas.
Adaptação independente em Python, sem código jurídico, Supabase, APIs privadas ou serviços externos.

## Validação
Em play/windows: python -m unittest discover -s tests -p test_hermes.py -v; python -m unittest discover -s tests -v; python tests/smoke.py (Windows com dependências e assets). Workflow Hermes Ninja cobre testes focados e compilação sintática. Ambiente local indisponível nesta sessão: não declarar RED/GREEN concluídos antes do resultado do CI. Testar abertura real do diálogo e empacotamento antes de release.

## Próximas tarefas
Integrar auditoria BR por ID/hash e evidência de animação; importar anúncios oficiais versionados e comparar snapshots por servidor; integrar medições reais de desempenho e recomendações; conectar fila de farm e formação da Central; oferecer lembretes e controles nativos permitidos, sem automação competitiva, alteração de estado, gasto ou acesso a conta. Execução offline autorizada separada. Não duplicar inventário ou motores existentes. Hermes 3D opcional apenas após medição. Nenhuma nova versão pública, APK ou EXE criada por este commit.
