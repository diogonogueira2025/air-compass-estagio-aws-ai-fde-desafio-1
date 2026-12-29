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

### Parte 1

- **O que pedi:** orientação para acionar a Lambda por evento do S3.
- **O que veio da IA:** o código da Lambda e a configuração do evento, com lacunas, os comandos da AWS CLI e o modelo do texto de evidências.
- **O que eu fiz:** preenchi as lacunas, publiquei a Lambda, configurei o evento, enviei os arquivos e fiz o teste de reenvio.
- **Como validei:** comparei a quantidade de arquivos enviados e de registros (13 e 13) e conferi o log do reenvio.
- **Sugestão que aceitei:** usar o `etag` no nome do registro, para que o reenvio não duplique.
