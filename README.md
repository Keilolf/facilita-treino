# Facilita Treino

Facilita Treino é um aplicativo gratuito para Android que permite organizar, registrar e consultar treinos de musculação de maneira simples e prática. A interface prioriza a legibilidade e a facilidade de navegação. Os registros são armazenados no próprio dispositivo, sem cadastro e sem conexão com a internet.

## Funcionalidades

- Catálogo inicial com 86 exercícios distribuídos em 15 grupos musculares.
- Pesquisa por nome e filtro por grupo muscular.
- Cadastro, edição, arquivamento e restauração de exercícios personalizados.
- Criação, edição, arquivamento e restauração de modelos de treino.
- Registro de séries, repetições e cargas informadas pelo usuário.
- Preenchimento dos campos com os valores salvos no modelo.
- Inclusão de exercícios durante uma sessão.
- Consulta ao histórico geral, aos detalhes de uma sessão e ao histórico individual de exercícios.
- Consulta ao histórico individual durante o registro de uma sessão.

## Interface

Capturas reais do aplicativo em execução no Android.

| Menu principal | Catálogo de exercícios | Modelos de treino |
| :---: | :---: | :---: |
| <img src="docs/telas/menu.png" alt="Menu principal" width="220"> | <img src="docs/telas/exercicios.png" alt="Catálogo de exercícios" width="220"> | <img src="docs/telas/treinos.png" alt="Lista de modelos de treino" width="220"> |

| Gerenciamento de treino | Histórico geral |
| :---: | :---: |
| <img src="docs/telas/gerenciar-treino.png" alt="Gerenciamento de um modelo de treino" width="220"> | <img src="docs/telas/historico.png" alt="Histórico geral das sessões" width="220"> |

## Download e instalação

O arquivo `facilita_treino.apk` será disponibilizado na seção [Releases](../../releases) deste repositório.

| Informação | Especificação |
| --- | --- |
| Versão | 1.0.0 |
| Plataforma | Android |
| Compatibilidade mínima declarada | Android 7.0 (API 24) |
| Identificador | `br.com.facilitatreino.app` |
| Formato | APK |
| Licenciamento do código | MIT |
| Conexão com a internet para uso | Não necessária |
| Cadastro de usuário | Não necessário |

A instalação está sujeita às regras de segurança e verificação do Android. A autorização de dispositivos poderá ser necessária, conforme o status do registro de distribuição e o aparelho utilizado. Não contorne os mecanismos de proteção do sistema.

## Tecnologias utilizadas

| Tecnologia | Aplicação |
| --- | --- |
| Python 3.14.2 | Lógica e regras de negócio |
| Flet 1.1.3 | Interface gráfica |
| SQLite | Banco de dados local |
| SQL | Estruturação e manipulação dos dados |
| Visual Studio Code | Ambiente de desenvolvimento |
| Draw.io | Modelagem e diagramas |
| Flutter SDK 3.47.9 | Compilação para Android |
| Dart 3.13.7 | Infraestrutura do Flutter |
| OpenJDK 17 | Ambiente de compilação |
| Android SDK 36 | Ferramentas de desenvolvimento Android |
| Gradle | Automatização da compilação |
| Git e GitHub | Controle de versão e distribuição |

## Arquitetura e banco de dados

A implementação utiliza uma arquitetura monolítica, organizada em um único arquivo Python, com persistência em SQLite. O banco contém seis tabelas relacionais responsáveis pelo catálogo, pelos modelos de treino e pelo histórico das sessões.

![Diagrama de entidade e relacionamento](docs/der.png)

Consulte a [documentação técnica](docs/arquitetura.md) para conhecer a estrutura do banco, as regras de integridade e o funcionamento do armazenamento.

## Estrutura do projeto

```text
facilita-treino/
  assets/
    icon.png
  docs/
    telas/
    arquitetura.md
    der.png
    der.dot
  main.py
  pyproject.toml
  .gitignore
  LICENSE
  NOTAS_V1.0.0.md
  README.md
```

## Execução em ambiente de desenvolvimento

No Windows, utilizando o Prompt de Comando, crie e ative um ambiente virtual:

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install flet==1.1.3
flet run main.py
```

## Compilação para Android

Com o ambiente de compilação configurado, execute:

```cmd
flet build apk
```

O arquivo APK é gerado em `build/apk`. Para distribuir uma compilação própria, utilize sua própria chave de assinatura. A chave privada da versão oficial não integra este repositório. Uma compilação assinada com outro certificado não atualiza diretamente a versão oficial instalada.

## Privacidade

- Funcionamento sem internet, sem cadastro e sem autenticação.
- Armazenamento local dos registros em SQLite.
- Ausência de permissões de rede no APK homologado.
- Ausência de publicidade e serviços de análise de comportamento implementados pelo aplicativo.
- Cópias automáticas desativadas no manifesto Android, observadas as limitações do sistema e dos fabricantes.

Não há recurso de exportação ou recuperação de registros. A desinstalação ou a limpeza dos dados do aplicativo pode resultar na perda permanente das informações.

O Facilita Treino é uma ferramenta de organização e registro. Não prescreve exercícios, cargas ou rotinas de treinamento.

## Licença

Este projeto está licenciado sob a licença MIT. Consulte o arquivo [LICENSE](LICENSE) para mais informações. As dependências de terceiros permanecem sujeitas às suas respectivas licenças.
