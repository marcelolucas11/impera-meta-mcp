# Impera Meta MCP: contexto completo do projeto

Documento de passagem para continuar o projeto em qualquer conversa ou projeto do Claude. Estado em 19/10/2026, versão **5.0.2**.

- **Repositório:** https://github.com/marcelolucas11/impera-meta-mcp (público)
- **Dono:** Marcelo (Impera Services). O sócio também usa, no MacBook dele, com os clientes dele.
- **Regra de trabalho:** toda mudança é feita no repositório primeiro, testada e publicada como versão nova; o app de cada um se atualiza pelo botão "Buscar atualização".
- **Instruções para o Claude** que mexer no código: `CLAUDE.md`, na raiz do repositório.

## 1. O que é

Um app para Mac com duas partes:

| Parte | Arquivo | Função |
|---|---|---|
| Servidor MCP `meta-ads` | `server.py` | O Claude Desktop sobe este servidor sozinho. Ele dá ao Claude acesso à Marketing API da Meta de cada cliente, cada um com o próprio token. |
| App Impera Meta MCP | `painel.py` + `painel.html` + `recursos/app.applescript` | Janela no Dock para cadastrar clientes e tokens, escolher conta padrão e permissões, exportar relatórios, ver o histórico de alterações, ligar o segundo plano e atualizar. |

A ponte do Claude com a Meta é o servidor, não o app: funciona com o app aberto ou fechado.

## 2. Por que foi construído assim (decisões)

| Decisão | Motivo |
|---|---|
| MCP próprio com token de usuário do sistema da BM, em vez do conector do Meta Ads | O Marcelo quer usar tokens das BMs dos clientes (cada cliente cria um app/usuário do sistema e gera o token). O conector nativo só enxerga contas compartilhadas com o perfil logado. |
| Servidor roda no Mac, não na nuvem | O ambiente de nuvem do Claude não alcança `graph.facebook.com` (bloqueado pela rede). Uma skill sozinha também não resolveria pelo mesmo motivo. |
| Token nunca no chat | Token colado em conversa fica no histórico. O token é digitado só no app (ou no Terminal) e fica em arquivo local com permissão 600. |
| Um arquivo por cliente (`clientes/<id>.env`) | Vários clientes, vários tokens; isolamento por chamada: uma chamada usa só o token do cliente pedido. Com mais de um cliente, `cliente` é obrigatório. |
| Projeto do Claude por cliente | Cada projeto recebe uma instrução fixa ("o cliente do Impera Meta MCP é X"), copiada da ficha do cliente no app. |
| Repositório público | Com repositório privado, o app precisaria de token do GitHub em cada Mac para buscar atualização. Nenhum token ou dado de cliente vai para o GitHub. |
| Publicação pelo GitHub Actions | O proxy da sessão do Claude não deixa criar repositório nem enviar tags. O workflow cria a tag e a release sozinho quando a `VERSAO` da `main` ainda não tem release. |
| App nativo via `osacompile` | Não dá para compilar app de Mac fora do Mac. O instalador monta o app no próprio Mac com o `osacompile` (AppleScriptObjC + janela WebKit). Sem `osacompile`, cai num lançador que abre o navegador. |
| Escrita com permissão por cliente | O Marcelo quer usar o app como ponte também para criar e modificar campanhas, escolhendo o que liberar por cliente. |

## 3. Versões

| Versão | O que mudou |
|---|---|
| v1 | Servidor MCP somente leitura, um token, instalador pelo Terminal. Exporta o `.xlsx` com as Tabelas A, B e C do prompt de análise v4. |
| v1 (correção) | Mac sem Python 3.10+: o instalador passa a baixar um Python próprio com o `uv`. |
| v2 | Vários clientes, um token cada, cadastro pelo `configurar.py`. |
| v3 | App visual: painel local em 127.0.0.1 com janela do Chrome, cadastro de cliente, teste de token, conta padrão, últimos 7 dias, exportação. |
| 4.0.0 | Nome Impera Meta MCP e ícone com a logo da Impera. |
| 4.1.0 | Botão Buscar atualização (preserva clientes e tokens), botão Baixar para Mac no GitHub, instalador de duplo clique, instalação por uma linha, publicação automática. |
| 4.1.1 | Atualização mantém os instaladores executáveis. |
| 4.1.2 | Corrige "Rota desconhecida": instalar por cima com o app aberto deixava o painel antigo rodando. |
| 5.0.0 | Permissões de alteração por cliente e 7 ferramentas de escrita; app nativo no Dock (ponto de aberto, uma janela só, fechar = sair); Manter em segundo plano (LaunchAgent). |
| 5.0.1 | Ícone: o `osacompile` usava o ícone padrão do `Assets.car` (`CFBundleIconName`); agora é a logo. |
| 5.0.2 | Em Itens de Início de Sessão o segundo plano aparece como Impera Meta MCP (antes "python"): o serviço roda de dentro do `.app`. |
| 6.9.0 | Manter em segundo plano também no Windows (chave Run do usuário, `--iniciar-com-windows`), aviso de versão nova por notificação do Windows; dois painéis nunca dividem a mesma porta, e o que sobrar de uma corrida se encerra. |
| 5.0.3 | Métricas de vídeo em `consultar_insights` (`com_video`) e tipo do criativo em `estrutura_conta`. |
| 5.0.4 | Tipo do ID (campanha/conjunto/anúncio) descoberto sem depender do `metadata` da Meta, que vinha vazio ou com nomes antigos e travava `duplicar` e `alterar_orcamento`. |
| 5.0.5 | Chave por cliente "Exigir período" (`EXIGIR_PERIODO=1`); `estrutura_conta` com `desde`/`ate` lista só o que veiculou no período (ativo ou pausado, com `gasto_periodo`); `duplicar` com `orcamento_diario` da cópia (teto conferido contra o valor novo) e teto aplicado aos conjuntos de campanha sem orçamento de campanha. |
| 6.2.0 | `criar_conversao_personalizada`; leituras de catálogo (`listar_catalogos`, `listar_conjuntos_produtos`, `listar_produtos`, `diagnosticar_catalogo`) e `listar_testes_ab`. Impulsionar post = `criar_anuncio` com `post_instagram_id`. Faltam: criar teste A/B, criar catálogo/feed, anúncio dinâmico. Nomes de campos de ad_studies e diagnostics do catálogo não conferidos na Meta real. |
| 6.7.1 | Fila de escrita compartilhada entre processos (`.ritmo.json`, flock); bloqueios no app (`limites` no estado do painel); `_aviso_conta` (conta inativa / limite de gastos) em `alterar_status ativar` e `resumo_carteira`; teste de UI sem corrida. Degraus de espera por uso (70/80/90%) ainda são estimativas: calibrar com cabeçalhos reais. |
| 6.7.0 | Proteção (`protecao.py`): sem retry em limite de uso, leitura dos cabeçalhos de uso, disjuntor por conta/token persistido em `.limites.json`, ritmo de escrita, `status_limites`; guardas e relatório assíncrono em consultas; conferência pós-escrita (pausa o que nasceu ativo, esclarece falha ambígua lendo a conta); `consultar_cobranca`, `agendar_aumento_orcamento`/`listar_aumentos_orcamento`, `compartilhar_publico`/`listar_compartilhamento_publico`, `resumo_carteira`, `ver_criativo`, `criar_anuncios_video_em_lote`, `editar_utm`; `cofre.py` (Chaveiro, opcional, manual no Terminal); gitleaks no Actions (`.gitleaks.toml`). Só testado em Meta simulada. Não conferidos na Meta real: cabeçalhos de uso, `budget_schedules` (unidade de ABSOLUTE e MULTIPLIER), `/adaccounts` do público, `business_invoices`, leitura do Chaveiro no Mac, e se o gitleaks aceita o histórico sem falso positivo. |
| 6.5.0 | `criar_teste_ab`; catálogo (`criar_catalogo`, `criar_feed_produtos`, `criar_regra_feed`, `criar_conjunto_produtos`, `criar_produtos`, `atualizar_produtos`); `criar_criativo_avancado` (PAC/MMU/catálogo/Advantage+); `criar_pixel`; comentários (`listar_comentarios`, `moderar_comentario`, `responder_comentario`); BM (`listar_usuarios_bm`, `listar_ativos_bm`, `dar_acesso_ativo` com permissão nova `bm`, só tarefas limitadas); `benchmark_interno`. Fora por não existir na API pública: regras de eventos do pixel (Events Setup) e benchmarks de setor. Fora por segurança: remover acessos, controle total, apagar. Não conferidos na Meta real: payloads de PAC/MMU/Advantage+, ad_studies, feed/regras de feed, items_batch, assigned_users. |
| 6.4.0 | Leads (`listar_formularios`, `baixar_leads`, `criar_formulario_leads`, token de página obtido em tempo de execução e nunca exposto), regras automáticas (`listar_regras`, `criar_regra_automatica`: só avisar/pausar, nasce desligada) e `enviar_eventos_conversao` (API de Conversões com hash local). Faltam: criar teste A/B, escrita de catálogo, PAC/Advantage+, CRUD de eventos do pixel, comentários, BM. Nomes de métricas de regra e campos do formulário não conferidos na Meta real. |
| 6.3.0 | Várias contas por cliente: `CONTAS_LIBERADAS` no `clientes/<id>.env` (marcadas na ficha, em Conexão), parâmetro `conta` (ID numérico) nas ferramentas de criação e apoio, itens existentes aceitos se forem de conta liberada, histórico anota a conta. Só testado contra Meta simulada. |
| 6.1.0 | Nove leituras: `diagnosticar_entrega`, `log_atividades`, `comparar_periodos`, `previa_anuncio`, `listar_criativos`, `listar_instagram`, `biblioteca_anuncios`, `diagnosticar_pixel`, `listar_conversoes_personalizadas`. Faltam: A/B, impulsionar post, criar conversão personalizada, catálogos. |
| 6.0.0 | Auditoria contra o MCP nativo: campanha/conjunto completos (categorias especiais, orçamento total, públicos, interesses, posicionamentos, destinos WhatsApp/formulário), públicos de site/engajamento/semelhante, criativos (carrossel, post, Instagram), `enviar_video`, `atualizar_conjunto/campanha`, `buscar_interesses`, `estimar_publico`. Só testado em API simulada. Faltam (6.1.0): diagnóstico de entrega, prévias, biblioteca de anúncios, pixel/conversões, A/B, catálogos. |
| 5.1.0 | `criar_publico_lista` (CSV com hash SHA-256 do Mac vira público personalizado, em lotes de 10.000, com valor opcional e simulação) e `listar_publicos`. |

## 4. Ferramentas que o Claude tem

Leitura (sempre):

| Ferramenta | O que faz |
|---|---|
| `listar_clientes` | Clientes, conta padrão, permissões, teto, pasta de relatórios. Nunca mostra token. |
| `verificar_conexao` | Testa o token de um cliente ou de todos. |
| `listar_contas` | Contas que o token enxerga. |
| `estrutura_conta` | Campanhas/conjuntos/anúncios com orçamento, estratégia, limite de CPA, ROAS mínimo, público. Com `desde`/`ate`, só o que veiculou no período (ativo ou pausado), com `gasto_periodo`; sem período, pelo status de agora. |
| `consultar_insights` | Métricas por nível, por dia ou período, com quebras (idade/gênero, plataforma, posicionamento, dispositivo, região, hora). |
| `exportar_relatorio` | `.xlsx` com Tabela A (dia x anúncio x idade x gênero), B (dia x anúncio x plataforma), C (sem dia: alcance real do período), conta por dia, estrutura e aba Info com conferência de somas. |
| `listar_pixels`, `listar_paginas`, `listar_midias`, `buscar_localizacao` | Apoio para montar campanhas. |
| `listar_publicos` | Públicos personalizados da conta (tamanho e status). |

Alteração (só com a permissão ligada para o cliente):

| Ferramenta | Permissão (`PERMISSOES`) |
|---|---|
| `alterar_status` | `status` |
| `alterar_orcamento` (orçamento, limite de CPA, ROAS mínimo) | `orcamento` |
| `renomear` | `editar` |
| `duplicar`, `criar_campanha`, `criar_conjunto`, `criar_anuncio`, `criar_publico_lista`, `criar_publico_site`, `criar_publico_engajamento`, `criar_publico_semelhante`, `criar_criativo`, `enviar_video`, `criar_conversao_personalizada`, `criar_formulario_leads`, `criar_regra_automatica` (pausar/ligar: também `status`), `enviar_eventos_conversao`, `criar_teste_ab`, `criar_catalogo`, `criar_feed_produtos`, `criar_regra_feed`, `criar_conjunto_produtos`, `criar_produtos`, `criar_criativo_avancado`, `criar_pixel`, `responder_comentario` | `criar` |
| `atualizar_produtos`, `moderar_comentario` | `editar` |
| `dar_acesso_ativo` | `bm` (permissão nova, desligada por padrão) |
| `alterar_publico`, `atualizar_publico_lista`, `atualizar_conjunto`, `atualizar_campanha` | `editar` (limite de gasto: `orcamento`) |

Análises: com `EXIGIR_PERIODO=1` no cliente, `consultar_insights` e `exportar_relatorio` recusam chamada sem `desde` e `ate`, e a mensagem manda o Claude perguntar o período (ou usar o que o usuário já disse). `estrutura_conta` sem período continua liberada, porque serve para achar IDs antes de alterar.

Garantias da escrita: só na conta padrão do cliente e nas contas liberadas por ele no app (`CONTAS_LIBERADAS`); tudo criado ou duplicado nasce PAUSADO; teto de orçamento diário (`ORCAMENTO_MAX_DIA`) recusado antes de chegar à Meta; registro em `historico/<cliente>.jsonl` (o app mostra); POST nunca repetido às cegas (só quando a Meta recusou antes de processar); nada é apagado. O token precisa de `ads_management` para alterar.

## 5. Onde ficam as coisas no Mac

Tudo em `~/meta-ads-mcp`:

| Caminho | Conteúdo | Vai para o GitHub? |
|---|---|---|
| `clientes/<id>.env` | Token, conta padrão, contas liberadas, evento de compra, permissões, teto, exigir período (permissão 600) | Nunca |
| `historico/<id>.jsonl` | Alterações feitas pelo Claude | Nunca |
| `relatorios/<id>/` | `.xlsx` exportados | Nunca |
| `.env` | Ajustes gerais (versão da API, pasta de saída, `SEGUNDO_PLANO`) | Nunca |
| `.venv/` | Python do app | Nunca |
| `.versoes-anteriores/` | Cópia da versão anterior a cada atualização | Nunca |
| Programa (`server.py`, `painel.py`, etc.) | Código | Sim |

Fora da pasta: o app em `/Applications/Impera Meta MCP.app` (ou `~/Applications`), o registro do servidor em `~/Library/Application Support/Claude/claude_desktop_config.json` (nome `meta-ads`) e, com segundo plano ligado, `~/Library/LaunchAgents/local.impera.meta-mcp.plist`. No Windows, o segundo plano é o valor `Impera Meta MCP` em `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`.

Atualização e reinstalação nunca escrevem nos itens marcados "Nunca".

## 6. Estado atual

- **Mac do Marcelo:** MacBook Air Apple Silicon. Clientes reais cadastrados (nomes e contas ficam fora do repositório público, no projeto privado do Claude). O token do primeiro cliente tem `ads_read`, `ads_management` e `business_management`. Segundo plano ligado.
- **Mac do sócio:** app instalado, com os clientes dele.
- **Marketing API:** v26.0.
- **Testes:** centenas de verificações, todas contra uma API da Meta simulada (`bash testes/rodar.sh`), rodando também no GitHub Actions a cada envio.

## 7. O que ainda não foi verificado

- **Alterações contra a Meta de verdade:** `alterar_status` e `alterar_orcamento` já rodaram num cliente real (20/10/2026, depois da 5.0.4). `duplicar` com `orcamento_diario`, o filtro por veiculação (`filtering` por `id IN` nos edges campaigns/adsets/ads, com plano B de filtrar localmente) e as ferramentas de criação ainda só rodaram contra a simulação.
- **Partes que só existem no Mac:** janela nativa, ícone no Dock, segundo plano com nome e logo em Itens de Início de Sessão. O Marcelo confirmou o app rodando e pediu o ícone (5.0.1) e o nome no segundo plano (5.0.2); falta confirmar o resultado da 5.0.2.
- **"Item de desenvolvedor não identificado":** só some com o app assinado e notarizado com Apple Developer ID (conta paga). Hoje o app é assinado localmente (ad-hoc).

## 8. Ideias e pedidos em aberto

- Skill que exporta o relatório, roda o prompt de análise v4 e publica o painel do cliente.
- Painel (dash) semanal de um cliente atualizado toda segunda às 00:01 com a semana anterior, como tarefa agendada, no molde de um painel que já existe para outro cliente.
- Preferência do Marcelo: instalar apps novos no SSD externo (`/Volumes/SSD-MARCELO/Aplicativos`). O Impera Meta MCP hoje vai para a pasta Aplicativos do Mac; mudar isso exige cuidado porque o servidor do Claude e o segundo plano precisam do disco montado.

## 9. Como continuar numa conversa nova

1. Anexar o repositório `marcelolucas11/impera-meta-mcp` à conversa (o Claude lê o `CLAUDE.md` com o fluxo e as regras).
2. Pedir a mudança. O Claude aplica, roda `bash testes/rodar.sh`, sobe `VERSAO` e `NOVIDADES.md`, e envia para a `main`.
3. O GitHub Actions testa e publica a release.
4. No Mac: Buscar atualização, Atualizar agora; depois fechar o Claude (Cmd+Q) e abrir de novo.

Para instalar do zero num Mac: botão "Baixar para Mac" no README do repositório, ou:

```bash
curl -fsSL https://raw.githubusercontent.com/marcelolucas11/impera-meta-mcp/main/instalar-mac.sh | bash
```
