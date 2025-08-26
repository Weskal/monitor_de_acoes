# 📈 Monitor de Ações  

![Python](https://img.shields.io/badge/Python-3.9+-blue?logo=python)  
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-red?logo=streamlit)  
![License](https://img.shields.io/badge/License-MIT-green)  

Um projeto em **Python** que simula uma carteira de ações com atualização em tempo real.  
A ideia é evitar a necessidade de abrir a corretora todos os dias: basta ligar o computador e ter seu **monitor de ações** pronto em segundos.  

---

## Tecnologias Utilizadas
- [yfinance](https://pypi.org/project/yfinance/) – API do Yahoo Finance para cotações  
- [pandas](https://pandas.pydata.org/) – manipulação de dados  
- [streamlit](https://streamlit.io/) – dashboard interativo  
- logging, os  

---

## Fluxo de Funcionamento  

```mermaid
flowchart TD
    A[launcher.py] --> B{Primeira execução do dia?}
    B -- Não --> C[Executa com --force]
    B -- Sim --> D[Executa normalmente]
    D & C --> E[main.py coleta e calcula dados]
    E --> F[Atualiza portfolio.xlsx]
    F --> G[Dashboard em Streamlit na porta 8301]
    E --> H[Backup em /backup e logs em /logs]
```

---

## Métricas Calculadas  
- **Ticker** (ex: BBAS3)  
- **Nome da empresa**  
- **Quantidade atual (qtd_atual)**  
- **Cotação atual**  
- **Preço médio de compra**  
- **Tendência 7D** ↗️/↘️  
- **Cotações médias 3M / 6M / 12M**  
- **Máx./Mín. 12M**  
- **Dividend Yield (DY)**  
- **Timestamp de execução**  
- **Último dia válido da bolsa**  

---

## 🖥️ Como Usar  

### 1. Clone o repositório
```bash
git clone https://github.com/seu-usuario/monitor-acoes.git
cd monitor-acoes
```

### 2. Configure sua carteira  
Edite o arquivo `data/portfolio.xlsx` inserindo:  
- Tickers  
- Quantidades  
- Preço de compra (preço pago pela ação de forma unitária no momento da compra)

⚠️ Por enquanto apenas ações inteiras são suportadas (ações fracionárias com final `F` precisam ser revisadas).  

### 3. Executando o programa  

- **Execução automática ao iniciar o Windows**  
  - Pressione `Win + R`, digite `shell:startup`  
  - Coloque o arquivo `iniciar_sistem_acoes.bat` nessa pasta  
  - Edite a linha `cd /d "caminho_para_sua_pasta_com_o_projeto"` com o caminho correto  

- **Execução manual**  
  - Basta rodar o `iniciar_sistem_acoes.bat` quando quiser  

### 4. Atualização em tempo real  
No dashboard, clique em **Forçar atualização**  

### 5. Encerrando  
Feche o terminal ou clique em **Encerrar Dashboard**  

---

##  Features  
✔️ Total investido  
✔️ Valor atual da carteira  
✔️ Ganho/Perda acumulado  
✔️ Total de ativos  
✔️ Filtro por tendência (alta/baixa)  
✔️ Ranking Melhor x Pior ação  
✔️ Filtros por preço máximo/mínimo  
✔️ Timestamp da última atualização  
✔️ Último dia útil da bolsa  

---

## 📌 Próximos Passos
- Suporte a ações fracionárias (`F`)  
- Notificações automáticas de variação via bot (telegram ou whatsapp para variações abruptas)
- Aba para análise de dividendos
- Aba para análise completa de cada Empresa cotada  

---

## 📷 Screenshot  
![Monitor de Ações](imagem.jpg) 

---

## 📄 Licença  
Distribuído sob licença MIT. Veja [LICENSE](LICENSE) para mais detalhes.  
