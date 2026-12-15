# Paridade com a API JavaScript do Autark — atualização de dezembro de 2026

## 1. Resumo para revisão

Os **39 exemplos da Gallery** têm implementações executáveis no benchmark local,
inclusive os dez classificados como bloqueados no relatório original. A comparação
mais forte é a dos dados. Em 25 exemplos os resultados conferem com JavaScript
nos critérios medidos. A equivalência visual foi medida em apenas três.

A referência original era Autark 5.0.0, autk-grammar 5.7.0 e pyautark 0.2.0.
Esta revisão considera [autk-grammar #53](https://github.com/urban-toolkit/autk-grammar/pull/53)
(`9487da9`), [pyautark #11](https://github.com/urban-toolkit/pyautark/pull/11)
(incluindo as alterações posteriores a `4459b4c`) e os ajustes no widget, nos notebooks e na documentação.
Os resultados descrevem esse conjunto. Instalar o pacote 0.2.0 pelo PyPI não reproduz a prévia.

| Dimensão da Gallery | Aprovada | Parcial | Sem medição |
| --- | ---: | ---: | ---: |
| Cobertura da API | 22 | 17 | 0 |
| Execução | 39 | 0 | 0 |
| Dados | 25 | 7 | 7 |
| Interação | 4 | 18 | 17 |
| Imagem | 3 | 0 | 36 |

O [inventário](../../parity.csv) reúne 194 referências individuais. Os critérios de
aprovação variam por dimensão. A execução verifica se o exemplo roda. Os demais
critérios verificam separadamente os dados, os gestos e as imagens. A ausência de
uma aba Python no site, por si só, não demonstra falta de suporte na API.

## 2. Matriz técnica

### 2.1. Lacunas originalmente comuns à gramática e ao Python

“Coberto” indica que a operação descrita tem implementação para o caso auditado.
“Parcial” indica que há uma solução com restrições ou uma operação mais específica.

| Nº | Situação | Resultado e limite |
| ---: | --- | --- |
| 1 | Coberto | `tag_sets` em PBF local e Overpass. D06 compara três consultas em Mônaco. |
| 2 | Coberto | `smoothing_sigma` e normalização por banda. A04 confere as duas resoluções célula por célula. |
| 3 | Parcial | Regiões, fluxos e filtros de viagens. A consulta SQL do tutorial usa um polígono fixo. Falta compilar uma seleção arbitrária e devolver as linhas diretamente ao Python. |
| 4 | Coberto | B03 usa três bandas RGB e classes CORINE com paleta. |
| 5 | Parcial | SQL, atualização e remoção declarativas. Falta uma sessão persistente para inspecionar e alterar tabelas, camadas e rasters em memória. |
| 6 | Coberto | Terreno Terrarium por tiles. T01–T03 usam tiles locais controlados no benchmark. |
| 7 | Parcial | Hover vinculado entre vistas e tooltips no widget. Callbacks arbitrários de tooltip continuam em JavaScript. |
| 8 | Parcial | Menu, legenda e editor configuráveis. Falta paridade geral com alterações de UI em tempo de execução. |
| 9 | Parcial | Zoom web, centro, enquadramento, movimento, percurso e repetição. Falta controle arbitrário de câmera por vetores. |
| 10 | Aberto | Carregamento de malhas e buffers personalizados. |
| 11 | Parcial | Cores por categoria e escalas configuráveis. Permanecem pendentes a paleta contínua arbitrária e a atribuição clicável. |
| 12 | Parcial | Controles de estilo, opacidade e borda. Os seletores de rotas são específicos dos exemplos de táxi. |
| 13 | Aberto | Uma camada selecionável por mapa. A seleção geral por campos ainda não está disponível. |
| 14 | Parcial | Análises de edifícios disparadas pela seleção. Falta uma API geral para encadear ações e computação sob demanda. |
| 15 | Aberto | Múltiplas etapas de GPU intercaladas com operações de dados. |
| 16 | Coberto | A07 calcula janelas do edifício selecionado. |
| 17 | Parcial | Seis dos 18 tipos ausentes foram incorporados. Restam área, calendário, chord, ECDF, Pareto, radar, Sankey, barras empilhadas, sunburst, treemap, violino e waffle. |
| 18 | Parcial | Bins hexagonais, estatística de caixas e densidade cobertos pelos gráficos correspondentes. Faltam transforms gerais de acumulado, fluxos, hierarquia e fold. |
| 19 | Parcial | Séries agrupadas e proporções em exemplos específicos. Falta verificar a semântica geral de `shares` nos eventos. |
| 20 | Coberto | Domínios explícitos, filtros e Top-K. |
| 21 | Coberto | Anotações fixas e estatísticas, incluindo centroide e ajuste linear. |
| 22 | Coberto | Hover, vínculos diretos entre gráficos e ação de filtro. Cada direção requer um vínculo. |
| 23 | Aberto | Registro de gráficos e transforms e relatórios de validação de extensões. |

### 2.2. Lacunas específicas de pyautark

| Nº | Entrega |
| ---: | --- |
| 1 | `Workspace` expõe CRS e grade de precisão. |
| 2 | `Sql`, `Update`, `Drop`, `write_back` e `after="compute"`. |
| 3 | `Terrain` aceita raster local e banda de elevação. |
| 4 | `Camera` aceita centro e movimento. A mudança de zoom exige rever os valores de cenas antigas. |
| 5 | Estilo, UI, seleção inicial, ocultação, opções de camada e escalas. Ver a [lista de argumentos](../../CHANGELOG.md). |
| 6 | Pendente. Opacidade por campo, canais de tamanho e altura e `strokeWidth` ainda emitem avisos e são omitidos. |
| 7 | Rótulos, formatos de eixos, cores, domínios e seleção inicial nos gráficos. |
| 8 | Passes de janelas e agrupamentos e especificações sem vistas. |
| 9 | Correção proposta no Guia para `max_pixels`, `point`, `interval` e `multi`. A publicação está pendente. |

## 3. Guia

A revisão [0f3465d5 do site](https://github.com/urban-toolkit/autarkjs.org/tree/0f3465d541808cec301d5efc341c31a0ddeebde4/guide)
contém 98 playgrounds e sete blocos de abas, contra 73 e cinco no levantamento anterior.
Dos 98, 67 oferecem gramática e 56 oferecem Python. Os 56 exemplos Python geraram
especificações válidas. O teste omite a chamada final ao widget. A execução no navegador
e a fidelidade desses exemplos continuam sem medição.

A atualização proposta de 17 páginas separa os exemplos da prévia daqueles que rodam no
ambiente atual do site. Inclui exemplos de consulta em workspace e filtro direto entre
gráficos. O exemplo interativo de CRS ainda usa a projeção padrão do pyautark 0.2.0.
A documentação explica como reproduzir a configuração geográfica na prévia.

## 4. Tutorial

Os [seis notebooks](https://github.com/ctsilva/pyautark-tutorial/tree/preview/grammar-parity) da prévia
contêm 39 widgets. Das 50 atividades do site, **25 têm exercício correspondente executado,
17 têm equivalente parcial e oito continuam sem verificação**. A comparação original de
22 abas Python e cerca de 11 reproduções fiéis usava outro critério.

Os oito casos restantes são a inicialização e cinco leituras do banco em uso,
a verificação explícita de WebGPU e a inspeção das camadas carregadas.
A [evidência por capítulo](phase11.md) identifica as diferenças de dados e estado.
Na nova consulta de Lower Manhattan, o resultado foi `[1, 2]`. O editor da aula seguinte
permite alterar a região, mas as alterações não voltam à consulta SQL da aula anterior.

## 5. Gallery

O benchmark anterior executou 53 casos, contando variantes. A revisão posterior concentrou
a comparação visual em P02 e P08. A [metodologia](README.md) registra os limites de cada teste.

| Bloqueio original | Evidência atual |
| --- | --- |
| T01–T03 | Cobertura do terreno, imagens e enquadramento com tiles de teste. Serviços externos e controles interativos não foram comparados. |
| P08 | Estatísticas distritais, hover, clique e comparação de imagens. Falta o gesto inverso. |
| P10 | Taxas horárias, composição dos grupos, anotações e seleções vinculadas. |
| P11–P12 | Medianas, proporções, amostras, seleção e uma mudança de rota por exemplo. |
| A07–A08 | Pontuações por janela e visibilidade após selecionar dois edifícios. O benchmark dispara eventos de mapa. |
| A09 | Comparação com SQL sobre 15 mil viagens, edição de regiões, filtros e agregações. |

Entre os casos antes parciais, D06 cobre as três consultas, B03 cobre os rasters,
I03 reproduz a trajetória da câmera e A04 reproduz a suavização. T04 confere 999.249
elevações. Em P02 e P08 os recortes dos mapas coincidiram pixel a pixel após a interação.
O erro médio absoluto por canal dos gráficos ficou abaixo de 0,011 na escala de 0 a 255.
Os controles e o restante da página da Gallery não entram nessa comparação.

## 6. Recomendações do relatório original

- **Gramática 1–4.** Implementadas as operações prioritárias de dados, terreno, hover,
  filtros, séries, anotações e os cinco gráficos solicitados. O sexto gráfico novo é pie.
- **Gramática 5.** Controles básicos disponíveis. Resta generalizar parâmetros reativos.
- **Python 1–3.** Implementadas as opções prioritárias de workspace, mapas, SQL, computação,
  gráficos e heatmaps.
- **Python 4.** Correções preparadas no site. Falta publicar a documentação.

O próximo passo de distribuição depende da publicação da gramática por Fabio.
Depois disso, atualizar a dependência e o lockfile de pyautark, gerar o widget e o schema
juntos e verificar a instalação limpa. Os notebooks e o Guia usam uma revisão
da prévia que inclui as correções de layout. A decisão sobre uma API persistente
de inspeção pode seguir separadamente.
