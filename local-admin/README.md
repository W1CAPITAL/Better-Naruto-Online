# BNO — Módulo administrativo local independente

Versão 1.0. Backend de desenvolvimento com banco SQLite próprio, servidor HTTP somente no loopback e cliente separado. Não é patch, mod ou implementação do protocolo do Naruto Online. Não usa contas ou bancos externos. O Play para Windows 0.4.3 usava World na antiga aba Treino local. A nova campanha do Play 0.5.0 tem banco e regras próprios, independentes deste módulo.

## Executar a partir do código-fonte

Requisitos: Python 3.10 ou superior, sem dependências adicionais.

1. Entre nesta pasta e execute `INICIAR.bat` no Windows.
2. Crie um personagem de desenvolvimento pelo menu administrativo, guarde seu ID e token.
3. Execute `JOGADOR.bat` para abrir o cliente local.
4. Use `ADMIN.bat` para reabrir o menu administrativo, ou `TESTAR.bat` para testar.

Em Linux/macOS, execute `python3 server.py`, `python3 admin.py` e `python3 player.py` em terminais separados.

## Operações do mundo independente

- Saldos persistentes de lingotes, cupons, ryos, lua e sol; 0 a 1 bilhão por moeda.
- Nível de teste de 1 a 999 pelo método `World.set_level` usado no treino da versão 0.4.3.
- Multiplicador de movimento entre 0,5 e 4 aplicado pelo próprio servidor.
- Teleporte entre três mapas de desenvolvimento com validação de coordenadas.
- Liberação e bloqueio de loja, eventos, vestes, correio, missões e arena. Só a loja implementa compras; os outros sistemas implementam acesso e registro de visitas.
- Compras com débito e entrega de item na mesma transação.
- Auditoria com motivo e valores anteriores e posteriores.
- Token próprio por personagem, armazenado como hash.

Os comandos administrativos só funcionam sobre o banco próprio. Não há rota administrativa HTTP, proxy, redirecionamento externo, interceptação de tráfego ou integração com o cliente do jogo. O banco rejeita esquemas externos. Mantenha a pasta de dados protegida por permissões locais.

## Compilar o executável independente no Windows

```powershell
py -3 -m unittest discover -s tests -v
py -3 -m pip install pyinstaller==6.12.0
py -3 -m PyInstaller --clean --noconfirm --onefile --name BNO-Admin-Local executable.py
.\dist\BNO-Admin-Local.exe --help
```

O executável aceita três modos: `server`, `admin` e `player`. Execute cada modo em um terminal separado; todos usam o banco em `data/world.sqlite3` ao lado do executável. A pasta do executável deve permitir escrita pelo usuário. Não é necessário instalar Python para executar o binário já compilado.

O [workflow de build local](https://github.com/W1CAPITAL/Better-Naruto-Online/actions/workflows/build-local-admin.yml) é independente do workflow do launcher. Seus artefatos, quando a execução terminar com sucesso, incluem o EXE e o ZIP de fontes.

## Arquivos

| Arquivo | Função |
|---|---|
| world.py | Estado persistente, regras, transações e auditoria |
| server.py | API do jogador somente em 127.0.0.1:8765 |
| admin.py | Menu administrativo local |
| player.py | Cliente autenticado de desenvolvimento |
| executable.py | Entrada comum para empacotamento independente |
| tests/ | Testes de domínio, API local, CLI e empacotamento |

## Validação

29 testes aprovados em Linux em 11/12/2026: os 26 testes originais e três novos testes de empacotamento. A execução do EXE no Windows requer validação da build. Nenhuma compatibilidade com o protocolo do Naruto Online ou com o servidor privado existente foi demonstrada.
