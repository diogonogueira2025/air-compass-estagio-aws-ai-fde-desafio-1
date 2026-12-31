# Reflexão

## 1. Qual decisão técnica você mudaria se fizesse o desafio de novo? Por quê?

Eu mudaria a forma de montar as tabelas `documentos` e `chunks`. Hoje elas são criadas por um script que roda no meu computador. A ingestão da Parte 1 é automática, mas essa etapa não é: se um documento novo chegar em `raw/`, ele é registrado pela Lambda, mas só aparece nas consultas depois que eu rodar o script de novo. Se eu fizesse o desafio outra vez, colocaria essa montagem em uma segunda Lambda, com um papel próprio, que só pudesse ler `raw/` e gravar nas pastas das tabelas. Escolhi o script porque era mais simples e atendia ao que foi pedido, mas em uma empresa a tabela ficaria desatualizada sem ninguém perceber.

## 2. Em qual pergunta a resposta gerada foi pior que a extrativa? O que explica a diferença?

Foi na `P04`, sobre o prazo para enviar uma nota fiscal de reembolso. A resposta gerada está correta, porque informa os 15 dias corridos após a despesa. Mas ela não diz que notas enviadas fora do prazo não são reembolsadas, e a versão extrativa diz. Para quem vai pedir o reembolso, esse aviso é importante. A explicação mais provável está nas instruções dadas ao modelo: ele deve responder em uma ou duas frases, e respondeu só ao que foi perguntado. A versão extrativa não escolhe o que mostrar, ela devolve a seção inteira. Isso me mostrou que uma resposta pode ser fiel ao documento e, mesmo assim, ser incompleta.

## 3. Qual permissão você removeu ou reduziu durante o desafio? O que mudou?

Removi duas permissões do papel da Lambda em relação à minha primeira versão da política. A primeira foi `s3:GetObject` em `trusted/ingestao/*`, que serviria para verificar se um arquivo já tinha sido registrado. Ela deixou de ser necessária porque a gravação passou a usar `IfNoneMatch`: o próprio S3 recusa um registro que já existe. A segunda foi `logs:CreateLogGroup`, porque o grupo de logs passou a ser criado antes, por mim. Com isso, a Lambda só consegue ler `raw/`, gravar em `trusted/ingestao/` e escrever no próprio log. A ingestão continuou funcionando, e o reenvio do mesmo arquivo não duplicou o registro.
