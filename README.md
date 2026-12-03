# Que artigo do CDC ajuda a responder a esta pergunta?

Dada uma situação de consumo escrita em português, queremos devolver uma lista ordenada de artigos do Código de Defesa do Consumidor (CDC). A pergunta científica é **como a origem da consulta e a voz de quem a formula influenciam a comparação entre métodos de recuperação**. Uma pergunta que um autor escreve depois de ler um artigo pode conter pistas diferentes das que um consumidor oferece ao narrar o mesmo problema.

O experimento completo tem **uma fonte e uma voz**. São 102 perguntas de triagem escritas por Diego Novaes Batista para o chatbot *MeusDireitosConsumidor*, da UFBA. Em 98, a planilha permite identificar o artigo de origem. Todos os oito sistemas foram avaliados nessas mesmas 98 perguntas, contra 131 artigos da edição da Câmara coletada em 2 de dezembro de 2026. O resultado mede a recuperação do artigo que motivou a pergunta. A comparação entre fontes e vozes continua aberta. [TCC de Batista, seção 4.6.2](https://repositorio.ufba.br/handle/ri/27036) · [Planilha do autor](https://docs.google.com/spreadsheets/d/1-9T2tPv2RNw8g1AFuM-W0rrRyBMHw0snL80ajb6uttY/edit) · [Edição do corpus](dados/fonte.json)

## Reproduzir o ranking em um clone limpo

A partir da raiz, com Python 3.12 ou posterior, execute os comandos abaixo. A avaliação lê apenas os arquivos do Git e usa a biblioteca padrão. Funciona offline, em CPU, inclusive antes de adquirir a planilha.

```sh
python3 avaliar.py --dir saida
python3 -m sistemas.reconstruir qwen
```

O primeiro comando recalcula 15 médias por método, verifica as 120 contra a referência oficial e grava `saida/leaderboard.json` e `saida/por-pergunta.jsonl`. Confere os hashes dos rankings, dos julgamentos e da lei, a cobertura, a profundidade e a validade dos IDs. O segundo reconstrói os dois rankings do reranker a partir dos candidatos e das 13.362 probabilidades arquivadas e confere seus hashes. [Avaliador](avaliar.py) · [Referência congelada](resultados/referencia.json) · [Auditoria por pergunta, com top 10 e escores](resultados/por-pergunta.jsonl)

## Oito métodos no teste UFBA

Ordenação por nDCG@10 antes do arredondamento. Hit@1 conta perguntas com pelo menos um artigo indicado no primeiro lugar. Recall@10 é a fração dos artigos indicados encontrada até a décima posição, calculada por pergunta e depois promediada.

| Posição | Método | nDCG@10 | Hit@1 | Recall@10 |
|---:|---|---:|---:|---:|
| 1 | Qwen3-Reranker-4B, 100 candidatos do RRF | 0,8857 | 78/98 | 97,45% |
| 2 | Qwen3-Reranker-4B, 131 candidatos | 0,8814 | 78/98 | 96,43% |
| 3 | SubQ Savant 1.4, lei inteira no contexto | 0,8716 | 74/98 | 97,96% |
| 4 | BM25 + Gemma, min-max | 0,6316 | 42/98 | 84,69% |
| 5 | BM25 + Gemma, RRF | 0,6245 | 44/98 | 83,67% |
| 6 | Elasticsearch UFBA por artigo | 0,5901 | 38/98 | 81,12% |
| 7 | BM25 | 0,5773 | 38/98 | 81,12% |
| 8 | EmbeddingGemma 2 | 0,5195 | 36/98 | 71,94% |

As duas profundidades do Qwen acertaram o mesmo número de primeiras posições. O Savant alcançou o maior recall no corte 10. A liderança observada em nDCG descreve esta coleção. A rodada parcial com DeepSeek ficou fora do ranking. A revisão bibliográfica também discute um estudo anterior com modelos densos e fusões do STIL, com tabela própria. [Resultados completos @1, @5 e @10](resultados/leaderboard.json) · [Estudo anterior](bibliografia/estudo-anterior/leaderboard.csv)

## Como surgem as consultas e os rótulos

A unidade documental é o artigo inteiro da Lei nº 8.078/1990, incluindo caput e subdivisões, identificadores com sufixo e dispositivos vetados. A unidade da consulta é uma linha com interrogação em `Artigos!M11:M27`. O extrator guarda célula, conteúdo e seção. O construtor remove o marcador inicial de lista ou inciso e mantém juntas as interrogações de uma mesma linha. Dentro de cada célula, o último cabeçalho de artigo vale até o próximo. A contagem das linhas começa em 1. O sistema de recuperação recebe só a pergunta e o corpus. [Extrator](ingest.py) · [Construtor](build.py) · [Texto legal indexado](dados/artigos.jsonl)

Cada instância tem ID estável, fonte e URL, célula e linha, tipo de texto, direção de construção, voz, texto, artigos indicados na fonte, artigos atuais, método, evidência e histórico de revisão. O ID incorpora fonte e um hash da referência e do texto, além da voz quando difere da padrão. Há 94 perguntas com um artigo e quatro com dois, totalizando 102 pares com 42 artigos distintos. Outras quatro, em M11 e M12, têm somente indicação de seção e ficam fora das médias. O arquivo de revisões está vazio nesta edição. Os julgamentos representam as indicações do autor da triagem e aguardam validação jurídica independente. [Julgamentos e localização das 102 perguntas](dados/julgamentos.jsonl) · [Histórico de revisão](revisoes.jsonl)

| Local e ID | O que se pode conferir |
|---|---|
| Artigos!M15, linha 3 · `ufba-faaa40f41dfbd0df` | A pergunta sobre reparação por dano de produto herda os arts. 12 e 13. Gemma coloca o 12 em primeiro e o 13 em terceiro. Seu recall passa de ½ no primeiro lugar para 1 no terceiro. |
| Artigos!M15, linha 8 · `ufba-a918736836807d92` | Na pergunta sobre dano de serviço, o cabeçalho indica o art. 14. Qwen top 100 o põe em primeiro, BM25 em terceiro. |
| Artigos!M11, linha 1 · `ufba-a027891712a56aee` | A linha abre uma pergunta sem cabeçalho individual. O arquivo de julgamentos conserva a lista vazia. |

Para rastrear o primeiro exemplo nos resultados, execute `grep -F ufba-faaa40f41dfbd0df resultados/por-pergunta.jsonl`. A auditoria conserva os IDs dos artigos e os escores dos oito métodos. A referência de célula permite conferir a redação diretamente na planilha.

## Reconstruir o dataset textual

A licença da planilha para redistribuir as perguntas não foi identificada. Adquira o XLSX na fonte e mantenha a cópia local. O download é a única etapa que usa rede neste bloco. Quem já dispõe da planilha pode colocá-la em `privado/ufba.xlsx` e começar pela ingestão.

```sh
mkdir -p privado
curl -fL 'https://docs.google.com/spreadsheets/d/1-9T2tPv2RNw8g1AFuM-W0rrRyBMHw0snL80ajb6uttY/export?format=xlsx' -o privado/ufba.xlsx
python3 ingest.py ufba privado/ufba.xlsx
python3 build.py
python3 conferir_dataset.py
```

Com o recorte em `snapshots/ufba.jsonl`, o build pode ser repetido offline. A conferência exige que o arquivo integral reconstruído tenha SHA-256 `125176a0e1253531cb9eeaa27f8735d29e3e0ef023d75d322a8681cdcdf6cf54` e que os campos públicos coincidam com os julgamentos versionados. Se a planilha mudar, use uma cópia da edição compatível ou trate a nova versão como outra coleção. [Aquisição, autoria e condições por fonte](FONTES.md)

## Como cada sistema produz uma lista

| Família | Entrada, ordenação e reprodução |
|---|---|
| Lexical | BM25 Lucene usa k1=1,5 e b=0,75. A tokenização preserva números e expressões com hífen, ponto ou barra. Os 131 candidatos incluem artigos com escore zero no fim, em ordem legal. O Elasticsearch 5.0.0 aplica o pré-processamento e os 12 grupos de sinônimos do chatbot de Batista, busca até dez hits no índice por artigo e filtra por palavra-chave. Uma das 98 listas saiu vazia e conta como zero. [BM25](sistemas/lexical.py) · [Adaptador UFBA](sistemas/ufba/busca.py) |
| Semântico | EmbeddingGemma 2 codifica consultas e artigos com prompts próprios, vetores normalizados de dimensão 768 e janelas de até 8.192 tokens com sobreposição de 256. O escore de um artigo é o maior cosseno entre janelas. Empates seguem a ordem legal. [Revisão, prompts e manifesto](protocolos/gemma.json) |
| Híbrido | Min-max normaliza cada lista dentro da consulta e tira a média dos dois escores. RRF soma 0,5/(60 + posição) de cada lista. Ambos combinam BM25 com Gemma sobre todos os 131 artigos. [Protocolo de fusão](protocolos/fusao.json) |
| Reranker | Uma fusão RRF de BM25 com **Qwen3-Embedding-4B** fornece a ordem inicial. O Qwen3-Reranker-4B pontua cada par pergunta–artigo por P(yes) entre os logits de “yes” e “no”. As duas variantes usam a mesma matriz. Ordenam os primeiros 100 ou todos os 131 pelo escore integral, com desempate pela posição inicial. [Candidatos e modelo denso](protocolos/candidatos-qwen.json) · [Prompt e parâmetros do reranker](protocolos/qwen.json) |
| LLM de contexto integral | SubQ Savant 1.4 recebe os 131 artigos e uma pergunta com ID opaco, sem cabeçalho, rótulo ou lista pré-selecionada. Devolve dez IDs distintos em ordem. Os valores de 10 a 1 na auditoria codificam a posição. Os hashes permitem conferir localmente o conteúdo das 102 requisições. [Protocolo](protocolos/savant.json) · [Previsões congeladas](rankings/previsoes.json) |

nDCG dá mais peso a relevantes nas primeiras posições. MRR usa a posição do primeiro relevante e MAP divide a soma das precisões nas posições relevantes pelo número total de positivos da pergunta. Hit mede a presença de algum positivo e recall mede a cobertura de todos. Cada consulta julgada tem o mesmo peso. Para calcular essas métricas binárias, os artigos ausentes dos rótulos recebem ganho zero. Um artigo adicional pode ser juridicamente defensável mesmo quando o avaliador lhe atribui zero. [Implementação das métricas](ir/metrics.py)

### O que pode ser gerado novamente

Após o build textual, estes comandos recompõem as entradas do Savant e o BM25 com as duas fusões. O segundo comando usa as versões da execução lexical. O exemplo usa `uv` e exige que o Python e os pacotes estejam disponíveis localmente. Retire `--offline` na instalação inicial para obtê-los.

```sh
python3 -m sistemas.savant
uv run --offline --no-project --isolated --python 3.12.13 --with-requirements requisitos-lexical.txt python -m sistemas.reconstruir lexical
```

A regeneração do Elasticsearch exige Node.js (execução original v24.19.0), Docker em execução e a imagem Linux amd64 fixada no script. Execute `sh sistemas/ufba/executar.sh` após o build. O script cria um nó descartável, executa as 98 buscas e confere o ranking por hash. O primeiro uso da imagem requer aquisição. [Imagem e comando](sistemas/ufba/executar.sh)

A geração de **novos vetores Gemma ou escores Qwen** exige adquirir os pesos nas revisões dos manifestos, atender às condições dos modelos e disponibilizar os pacotes de inferência e hardware compatível. A execução neural de referência usou GPU H100 para Gemma e para o reranker. O ranking denso que alimentou os candidatos Qwen foi produzido em MPS. O repositório fornece os protocolos e resultados dessas inferências. As rotinas locais reavaliam os rankings, refazem as fusões a partir do Gemma congelado e reordenam os candidatos a partir dos escores Qwen congelados. Para obter **novas respostas Savant**, é necessário acesso credenciado à API do provedor, sujeito à disponibilidade do modelo e à cobrança. A reconstrução de requisições é inteiramente local. [EmbeddingGemma](https://huggingface.co/google/embeddinggemma-2) · [Qwen3-Reranker](https://huggingface.co/Qwen/Qwen3-Reranker-4B)

## Fontes candidatas e desenho do próximo teste

| Fonte | Voz e direção | Evidência disponível |
|---|---|---|
| UFBA, ativa | Autor do chatbot · artigo → pergunta de triagem | Artigos identificados no cabeçalho da planilha. Única fonte do ranking. |
| ConsumerBR | Consumidor · relato → artigo | Piloto de 50 reclamações distintas. Os registros trazem o relato e podem incluir resposta e avaliação do atendimento. Faltam julgamentos de artigos. |
| Legal BR SFT | Usuário sintético · artigo → pergunta | Piloto de 50 mensagens distintas sobre o CDC, sem citação explícita de artigo e com artigo de origem nos metadados. O rótulo documenta a geração sintética. |
| Procon-MG | Autoridade, com resumo redigido pela pesquisa · caso → artigo | Piloto de quatro condutas. A decisão identifica dispositivo, página ou fundamento. A consulta é um resumo da conduta e precisa ser conferida contra a decisão. |

Para acrescentar uma fonte, registre URL, unidade, voz, direção, tipo e estado em `fontes.json`. Adicione um extrator em `ingest.EXTRACTORS` ou faça a curadoria do snapshot. Em `build.ADAPTERS`, use `instance` com referência rastreável, texto, artigos, método e evidência. Uma fonte pode registrar mais de uma voz. Revisões por ID preservam o rótulo de origem e exigem responsável e justificativa. Para testar outro método, produza uma lista ordenada por ID de consulta em formato TREC e use `avaliar.measure(run, qrels)` para uma avaliação separada. O painel congelado tem população, métodos e hashes fixos. [Catálogo](fontes.json) · [Exemplos de adaptadores](build.py)

**Validação jurídica proposta.** Sortear casos por fonte e tipo de problema. Dois especialistas em direito do consumidor leem independentemente os fatos e a edição aplicável da lei, sem conhecer a previsão nem o artigo de origem. Cada um registra artigos, dispositivo, justificativa e se há fatos insuficientes ou dependência de outra norma. Medir concordância por artigo e por conjunto, preservar os dois pareceres e adjudicar divergências. Confrontar os julgamentos com os rótulos de origem e examinar artigos alternativos recuperados. Registrar a edição e separar casos pendentes. Algumas perguntas de triagem dependem de turnos anteriores e a edição de 2026 pode divergir do texto que o autor leu em 2018.

**Comparação proposta.** Congelar métodos e corpus antes de avaliar outras fontes. Reservar ocorrências inteiras para o teste, mantendo juntos turnos, paráfrases e duplicatas. Reportar cobertura de julgamentos, desempenho e diferenças pareadas com intervalos de confiança por fonte e voz. Controlar tema, artigo, tamanho da consulta e menções explícitas à lei. Para distinguir efeito da voz de diferenças de seleção entre fontes, criar formulações pareadas do mesmo caso, preservar seu vínculo e avaliar cada versão separadamente. As 98 perguntas atuais medem recuperação documental. Investigar utilidade ao consumidor e correção de eventual resposta redigida exige outro julgamento.

A revisão narrativa e a matriz com 13 trabalhos explicam como outras coleções definem consulta, documento e relevância. Batista fornece a origem da triagem, ConsumerBR documenta os relatos espontâneos, BSARD e STARD estudam perguntas de leigos, e JUÁ e o estudo do STIL fornecem protocolos de recuperação jurídica em português. [Revisão e referências primárias](bibliografia/revisao.md) · [Matriz de estudos](bibliografia/matriz.md)
