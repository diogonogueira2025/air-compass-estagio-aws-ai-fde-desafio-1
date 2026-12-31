# Desafio 1: do dado ao assistente na nuvem

## Decisões

- **Tabelas montadas por script local (Parte 2):** é mais simples do que criar outra Lambda, com outro papel e a biblioteca de Parquet. Em troca, a montagem não é automática: depois de mudar um arquivo em `raw/`, é preciso rodar o script de novo.
- **Catálogo por SQL, sem crawler (Parte 2):** evita o custo por execução do crawler, e as colunas e os tipos ficam definidos no código. Em troca, uma mudança nas colunas exige alterar o SQL.
- **Modelo Amazon Nova Lite (Parte 4):** já estava liberado na conta, roda em `us-east-2` e tem custo baixo. Em troca, é um modelo pequeno, que pode não bastar para perguntas mais complexas ou que dependam de vários documentos.
- **Resposta gerada no lugar da extrativa (Parte 4):** a resposta fica mais curta e direta. Em troca, omite detalhes do documento, tem custo por pergunta e leva cerca de 567 ms, contra 2 ms da extrativa.
- **Logs guardados por 14 dias (Parte 5):** evita acumular armazenamento sem necessidade. Em troca, não dá para investigar uma execução mais antiga que isso.

## Custo estimado

Cerca de US$ 0,17 por mês, para 3.000 perguntas, 200 consultas no Athena e 1.000 arquivos recebidos. As premissas e o cálculo estão na Parte 5 do `saidas.md`.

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

### Parte 2

- **O que pedi:** os arquivos e comandos prontos para montar, catalogar e consultar as tabelas.
- **O que veio da IA:** os scripts em Python, as consultas SQL, os comandos e a redação das evidências e das decisões.
- **O que eu fiz:** preparei o ambiente Python, executei a gravação das tabelas, criei o banco no Glue, registrei as tabelas e rodei as consultas.
- **Como validei:** conferi se as tabelas tinham 12 documentos e 46 seções, os números informados no enunciado.
- **Sugestão que aceitei:** registrar as tabelas por SQL, em vez de usar o crawler, que é cobrado a cada execução.

### Parte 3

- **O que pedi:** um script pronto para verificar a qualidade das tabelas e comparar `raw` com `trusted`.
- **O que veio da IA:** o script, a simulação de falha e a redação das evidências.
- **O que eu fiz:** executei a verificação dos dados reais e a simulação de falha.
- **Como validei:** comparei os totais com os números do enunciado (12 documentos e 46 seções) e conferi se a simulação reprovava os dados ruins.
- **Sugestão que aceitei:** simular a falha em uma cópia em memória, para não colocar dados errados na zona `trusted`.

### Parte 4

- **O que pedi:** a adaptação do meu assistente do Bootcamp para ler do bucket e gerar respostas com o Bedrock.
- **O que veio da IA:** as mudanças no código, as instruções do modelo, o script de comparação, a análise de fidelidade e a redação das evidências.
- **O que eu fiz:** forneci o assistente do Bootcamp, com a função `buscar()`, e rodei as 10 perguntas nas duas versões.
- **Como validei:** usei a versão extrativa e o gabarito como referência. O script também verifica se a resposta gerada traz algum número que não está no trecho.
- **Sugestão que aceitei:** usar o Nova Lite, que já estava liberado na conta e tem custo baixo.

### Parte 5

- **O que pedi:** ajuda para montar a estimativa de custo, localizar os logs e escolher o que remover.
- **O que veio da IA:** as premissas de uso, o levantamento dos recursos e dos logs, o cálculo do S3 e do Bedrock e a redação das evidências.
- **O que eu fiz:** montei a estimativa no AWS Pricing Calculator, removi os resultados temporários do Athena e defini a retenção dos logs.
- **Como validei:** a estimativa da calculadora foi comparada com um cálculo feito a partir dos preços oficiais da AWS.
- **Sugestão que aceitei:** manter o bucket, a Lambda e as tabelas até a correção, porque quase não têm custo parados.

### Reflexão

- **O que veio da IA:** a primeira versão do texto de `reflexao.md`, escrita a partir dos fatos e resultados do projeto.
