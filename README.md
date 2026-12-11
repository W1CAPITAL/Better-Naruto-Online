# Better Naruto Online

Launcher Windows para Naruto Online BR.

## Estado do repositorio

O projeto foi desenvolvido e testado localmente. O pacote-fonte completo foi gerado como artefato desta conversa, mas ainda nao foi anexado integralmente a este repositorio. Portanto, esta pagina nao representa um build Windows publicado.

## O que o launcher local implementa

- Interface desktop redesenhada, com arte e icones originais.
- Localizacao e verificacao da instalacao original.
- Inicializacao do executavel oficial, sem substitui-lo.
- Diagnostico local e exportacao sanitizada.
- Agenda local de eventos com lembretes.
- Integracao preparada com PC Companion e PC Inspector.

## Compatibilidade analisada

O cliente fornecido identifica .NET Framework 4.5.2, CEF 75.1.14 / Chromium 75.0.3770.100, CefSharp e Flash PPAPI. O launcher novo atua como camada externa e mantem login e selecao de servidor no cliente original.

## Testes locais

- Launcher/core: 10 testes aprovados.
- PC Companion: 12 testes aprovados.
- PC Inspector: 8 testes aprovados.

A compilacao final do Windows e o teste com o cliente real ainda precisam ser executados em uma maquina Windows. Nenhum executavel ou cliente proprietario foi publicado aqui.

## Distribuicao

A distribuicao deve conter o launcher e ferramentas proprias. Naruto Online, CEF/CefSharp, Flash PPAPI, perfis de navegador e arquivos de conta nao sao redistribuidos por este repositorio.

Consulte a licenca e os avisos de terceiros antes de redistribuir qualquer componente.
