# Desafio 1: do dado ao assistente na nuvem

## Como usei IA

### Parte 0

Ferramenta: Claude Code.

- **O que pedi:** orientação passo a passo para refazer o setup em uma conta nova da AWS.
- **O que veio da IA:** os comandos da AWS CLI, o modelo da política IAM com lacunas, a política de confiança, o código do teste de acesso negado e a redação da explicação do teste e desta seção.
- **O que eu fiz:** executei os comandos na minha conta, preenchi as lacunas da política e a corrigi depois da revisão da IA.
- **Como validei:** com o validador de políticas da AWS (IAM Access Analyzer), que terminou sem apontamentos, e com o teste de acesso negado, que deu o resultado esperado.
- **Sugestão que aceitei:** liberar a gravação só em `trusted/ingestao/*`, e não em toda a zona `trusted`. Assim a Lambda não consegue alterar as tabelas que vão ficar nessa zona.
- **Sugestão que rejeitei:** recuperar os arquivos da minha primeira versão da Parte 0. Preferi refazer do zero, porque a conta da AWS mudou.
