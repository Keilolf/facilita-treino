# Arquitetura e armazenamento

## Organização do código

A implementação está concentrada em `main.py`. O arquivo reúne o catálogo inicial, a criação do banco, a validação de dados, as operações de persistência e as telas e eventos do Flet. O `pyproject.toml` define os parâmetros do projeto e da compilação Android. A pasta `assets` contém os recursos visuais.

## Modelo de dados

![Diagrama de entidade e relacionamento](der.png)

O diagrama apresenta as seis tabelas da aplicação, com suas chaves e relações. PK representa uma chave primária e FK representa uma chave estrangeira. A versão editável em formato Graphviz está em [der.dot](der.dot).

| Tabela | Responsabilidade |
| --- | --- |
| `grupos_musculares` | Classificação fixa dos exercícios. |
| `exercicios` | Catálogo predefinido e personalizado, com nome normalizado e estado de arquivamento. |
| `modelos_treino` | Identificação e estado dos modelos reutilizáveis. |
| `modelo_exercicios` | Associação dos exercícios aos modelos, ordem e valores opcionais. |
| `sessoes` | Identificação sequencial das sessões e referência ao modelo. |
| `sessao_exercicios` | Valores registrados para cada exercício de uma sessão. |

As seis tabelas possuem 26 campos no total. O SQLite também gerencia suas estruturas internas, como `sqlite_sequence`.

## Integridade dos registros

- O catálogo inicial é inserido na primeira inicialização, em uma transação que também cria o esquema.
- As chaves estrangeiras são habilitadas a cada conexão com o banco.
- Os nomes são normalizados para pesquisas e controle de duplicidade, ignorando diferenças de acentuação, capitalização e espaços excedentes.
- Os exercícios possuem nomes únicos, inclusive quando arquivados. Os modelos ativos possuem nomes únicos entre si.
- As associações impedem a repetição do mesmo exercício dentro de um modelo ou sessão.
- Os campos numéricos aceitam inteiros não negativos. Ao salvar uma sessão, campos vazios são registrados como zero.
- O registro de uma sessão e a atualização dos valores do modelo ocorrem em uma única transação.
- O arquivamento mantém as referências utilizadas pelo histórico. Os valores das sessões anteriores não são reescritos ao editar os modelos.

## Armazenamento e privacidade

O aplicativo cria o banco `facilita_treino.db` no diretório de dados disponibilizado pelo Flet. No ambiente de desenvolvimento, o caminho alternativo fica em `.flet/storage/data`. Não existe servidor, autenticação remota ou sincronização de registros implementada pelo aplicativo.

## Verificações da versão 1.0.0

O responsável pelo projeto confirmou 71 verificações funcionais no Windows, nove verificações de funcionamento sem permissões de rede e 11 verificações de homologação no Android. A assinatura e o manifesto do APK também foram inspecionados com `apksigner` e `aapt2`.

O manifesto da versão homologada declara API mínima 24 e API de destino 36, desativa as cópias automáticas e não solicita permissões de internet ou de consulta ao estado da rede. A compatibilidade declarada não equivale à realização de testes em todas as versões do Android.
