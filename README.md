# Meridian · Market Intelligence AI

![Banner](docs/portfolio-banner.svg)

**Plataforma local de comparação de preços com ETL, rastreabilidade e análises explicáveis.** Projeto independente de portfólio desenvolvido com assistência de IA. Não representa produto oficial de instituição alguma; não contém dados internos, privados ou de clientes.

[English](README.en.md) · [Arquitetura e decisões](docs/architecture.md) · [Evidências](docs/validation.md)

![Visualização offline de dados reais obtidos da API — não representa backend hospedado](docs/site/demo.gif)

O GIF é uma visualização offline de respostas registradas da API local, não uma gravação do navegador nem um serviço hospedado. [Rastro reproduzido](docs/demo-trace.json).

## O que funciona

- Importação CSV transacional com validação de campos, valores finitos, datas ISO e tamanho; nenhuma importação parcial em caso de erro.
- 192 observações sintéticas reproduzíveis (seed 42), quatro produtos, quatro fornecedores e 12 dias. Carga idempotente.
- Normalização de acentos/caixa, busca lexical por trigramas e dicionário explícito de sinônimos; **não são embeddings neurais**.
- Comparação por produto e unidade, mediana histórica, desvio percentual e robust z-score baseado em MAD; indicador descritivo, não prova de sobrepreço.
- Filtros, gráfico interativo por hover, histórico, fontes, exportação CSV com proteção contra fórmulas e assistente determinístico com fontes.
- Interface React/TypeScript responsiva, temas claro/escuro, feedback de erros e estados vazios. API FastAPI com OpenAPI, SQLite persistente, logs JSON e chave de API opcional.

## Executar

Python 3.12 e Node 22.12+ (ou Node 24/26). No PowerShell, substitua `python` por `py -3.12` ao criar o ambiente e use `.venv\Scripts\python.exe` depois.

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.lock.txt
cd frontend
npm ci
npm run build
cd ..
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8105
```

Abra http://127.0.0.1:8105 e clique **Carregar demonstração**. OpenAPI: http://127.0.0.1:8105/docs. Para hot reload, execute `npm run dev` em `frontend` (porta 5105, proxy para 8105).

```bash
docker compose up --build
```

Docker inclui frontend e backend e publica somente loopback; banco em volume dedicado. A receita foi entregue, mas Docker não estava instalado no ambiente de validação.

## Importar seus dados autorizados

```csv
product,supplier,price,unit,date,source,currency
Monitor 27 IPS,Fornecedor exemplo,1499.90,unidade,2026-01-12,synthetic://example/CC0,BRL
```

Somente **BRL**: a coluna currency é opcional e assume BRL; qualquer outra moeda é rejeitada. Não converte moedas ou unidades. Mantenha especificações, unidade e granularidade equivalentes. `source` deve registrar origem e licença; o importador não verifica a titularidade. Limite: 10.000 linhas / 2 milhões de caracteres. Não use dados confidenciais. As fontes sintéticas originais são dedicadas a CC0; o código usa MIT.

## Segurança e configuração

Copie `.env.example` como referência; as variáveis devem ser exportadas no shell ou fornecidas pelo Compose. O servidor não carrega `.env` automaticamente. `API_KEY` habilita `X-API-Key` para endpoints de dados; informe a mesma chave na interface (mantida apenas em memória). Sem chave, o modo local é aberto. `DATABASE_PATH` define banco isolado. `ALLOWED_HOSTS` aceita hosts explícitos separados por vírgula para proxy; não exponha o modo aberto à Internet.

Consultas parametrizadas, limite ASGI de corpo, validação de Host, cabeçalhos de segurança e exportação com neutralização de fórmulas. Nenhum segredo é incluído. Não há multiusuário, papéis ou isolamento multi-tenant neste projeto.

## Verificação

```bash
python -m pytest -q
python benchmark.py
cd frontend && npm ci && npm run build
```

Resultados medidos, escopo e limitações estão em [docs/validation.md](docs/validation.md). CI repete testes e build; não implica implantação pública de backend.

## Limitações e evolução

SQLite local foi escolhido para reprodução sem serviços pagos. As consultas carregam a base em memória; não é arquitetura para milhões de registros. Não há Pandas, PostgreSQL, embeddings neurais ou LLM nesta versão: não são necessários para demonstrar o pipeline determinístico entregue. Próximos passos: paginação SQL, identidade corporativa, embedding multilíngue avaliado com corpus rotulado, agendamento de conectores públicos com licença verificada. O assistente responde comparações de produtos conhecidos, não raciocínio geral.

Preço médio diário agrega o mix de produtos e não é índice de inflação. Outliers não consideram impostos, frete, qualidade ou condições comerciais. Não são recomendações financeiras ou de compra. Hospedagem pública de backend não configurada; execução completa é local.

Licença MIT. Sem custo de serviço contratado.
