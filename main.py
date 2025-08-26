import pandas as pd
import yfinance as yf
import os
import shutil
from datetime import datetime, timedelta
import warnings
import logging
import glob

warnings.filterwarnings('ignore')

def configurar_logger():
    """Configura logger com arquivo específico para cada execução"""
    # Criar pasta logs se não existir
    if not os.path.exists('logs'):
        os.makedirs('logs')
    
    # Nome do arquivo de log com timestamp
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    log_file = f'logs/portfolio_{timestamp}.log'
    
    # Configurar logger
    logger = logging.getLogger('portfolio_logger')
    logger.setLevel(logging.INFO)
    
    # Remover handlers existentes para evitar duplicação
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
    
    # Handler para arquivo
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.INFO)
    
    # Handler para console
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    
    # Formato das mensagens
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger

def limpar_logs_antigos():
    """Mantém apenas o log mais recente apagando os demais"""
    try:
        # Buscar todos os arquivos de log
        log_files = glob.glob('logs/portfolio_*.log')
        
        if len(log_files) <= 1:
            return  # Não há logs para limpar
        
        log_files.sort(key=os.path.getmtime, reverse=True)
        
        logs_removidos = 0
        for log_file in log_files[1:]:  # Pular o primeiro (mais recente)
            try:
                os.remove(log_file)
                logs_removidos += 1
            except Exception as e:
                print(f"Erro ao remover log {log_file}: {e}")
        
        if logs_removidos > 0:
            print(f"🗑️ {logs_removidos} arquivo(s) de log antigo(s) removido(s)")
            
    except Exception as e:
        print(f"Erro ao limpar logs: {e}")

def finalizar_logger(logger):
    """Finaliza logger e limpa recursos"""
    try:
        for handler in logger.handlers[:]:
            handler.close()
            logger.removeHandler(handler)
        
        # Limpar referência
        del logger
        
    except Exception as e:
        print(f"Erro ao finalizar logger: {e}")

def criar_backup(logger):
    """Cria backup do arquivo portfolio.xlsx"""
    arquivo_original = 'data/portfolio.xlsx'
    
    if not os.path.exists(arquivo_original):
        logger.info("Arquivo original não existe. Criando arquivo modelo...")
        criar_arquivo_modelo(logger)
        return
    
    # Criar pasta backup se não existir
    if not os.path.exists('backup'):
        os.makedirs('backup')
        logger.info("Pasta 'backup' criada")
    
    # Nome do backup com data
    data_hoje = datetime.now().strftime('%d%m%Y_%H%M%S')
    arquivo_backup = f'backup/portfolio_backup_{data_hoje}.xlsx'
    
    try:
        shutil.copy2(arquivo_original, arquivo_backup)
        logger.info(f"Backup criado: {arquivo_backup}")
    except Exception as e:
        logger.error(f"Erro ao criar backup: {e}")

def criar_arquivo_modelo(logger):
    """Cria arquivo modelo caso não exista"""
    # Dados de exemplo
    dados_qtd = {
        'codigo': ['PETR4', 'VALE3', 'USIM5'],
        'qtd_atual': [100, 50, 200],
        'qtd_anterior': [80, 50, 150],
        'preco_medio': [25.50, 45.80, 8.30]
    }
    
    df_qtd = pd.DataFrame(dados_qtd)
    
    # Cria relatório vazio
    colunas_relatorio = [
        'Ticker', 'Nome', 'Cot_Atual', 'Tend_7D', 'Cot_3M', 
        'Cot_6M', 'Cot_12M', 'Max_12M', 'Min_12M', 'DY_12M', 
        'Timestamp', 'Ult_Dia_Valido'
    ]
    df_relatorio = pd.DataFrame(columns=colunas_relatorio)
    
    with pd.ExcelWriter('data/portfolio.xlsx', engine='openpyxl') as writer:
        df_qtd.to_excel(writer, sheet_name='qtd', index=False)
        df_relatorio.to_excel(writer, sheet_name='relatorio', index=False)
    
    logger.info("Arquivo modelo criado em data/portfolio.xlsx")

def obter_dados_ticker(ticker, logger):
    """Obtém todos os dados necessários para um ticker"""
    try:
        # Adiciona .SA para ações brasileiras
        
        ticker_yf = ticker + '.SA' if not ticker.endswith('.SA') else ticker
        
        stock = yf.Ticker(ticker_yf)
        
        # Histórico de 1 ano = 1y
        hist = stock.history(period="1y")
        
        if hist.empty:
            logger.warning(f"Nenhum dado histórico encontrado para {ticker}")
            return None
        
        # Dados atuais
        info = stock.info
        
        # Cotação atual
        cot_atual = hist['Close'].iloc[-1]
        
        # Tendência 7 dias
        if len(hist) >= 7:
            cot_7d_atras = hist['Close'].iloc[-7]
            tend_7d = "↗️" if cot_atual > cot_7d_atras else "↘️"
        else:
            tend_7d = "➡️"
        
        # Médias
        cot_3m = hist['Close'].tail(90).mean() if len(hist) >= 90 else hist['Close'].mean()
        cot_6m = hist['Close'].tail(180).mean() if len(hist) >= 180 else hist['Close'].mean()
        cot_12m = hist['Close'].mean()
        
        # Max e Min 12m
        max_12m = hist['Close'].max()
        min_12m = hist['Close'].min()
        
        # DY (Dividend Yield) - cálculo real dos últimos 12 meses
        try:
            dividendos = stock.dividends
            if not dividendos.empty:
                dividendos.index = pd.to_datetime(dividendos.index).tz_localize(None)
                data_corte = pd.Timestamp.today().tz_localize(None) - pd.DateOffset(years=1)
                dividendos_12m = dividendos[dividendos.index > data_corte].sum()
                dy_12m = (dividendos_12m / cot_atual) * 100 if cot_atual != 0 else 0.0
            else:
                dy_12m = 0.0
        except Exception:
            dy_12m = 0.0
        
        # Nome da empresa
        nome = info.get('longName', ticker)
        
        # Último dia válido (último dia com dados)
        ult_dia_valido = hist.index[-1].strftime('%d-%m-%Y')
        
        # Timestamp atual
        timestamp = datetime.now().strftime('%d-%m-%Y %H:%M:%S')
        
        dados = {
            'Ticker': ticker,
            'Nome': nome,
            'Cot_Atual': round(cot_atual, 2),
            'Tend_7D': tend_7d,
            'Cot_3M': round(cot_3m, 2),
            'Cot_6M': round(cot_6m, 2),
            'Cot_12M': round(cot_12m, 2),
            'Max_12M': round(max_12m, 2),
            'Min_12M': round(min_12m, 2),
            'DY_12M': round(dy_12m, 2),
            'Timestamp': timestamp,
            'Ult_Dia_Valido': ult_dia_valido
        }
        
        logger.debug(f"Dados extraídos para {ticker}: Cotação={cot_atual}, Tendência={tend_7d}")
        return dados
        
    except Exception as e:
        logger.error(f"Erro ao obter dados para {ticker}: {e}")
        return None

def dados_zerados(ticker):
    """Retorna dados zerados para ticker com erro"""
    timestamp = datetime.now().strftime('%d-%m-%Y %H:%M:%S')
    return {
        'Ticker': ticker,
        'Nome': f'ERRO - {ticker}',
        'Cot_Atual': 0,
        'Tend_7D': '❌',
        'Cot_3M': 0,
        'Cot_6M': 0,
        'Cot_12M': 0,
        'Max_12M': 0,
        'Min_12M': 0,
        'DY_12M': 0,
        'Timestamp': timestamp,
        'Ult_Dia_Valido': 'N/A'
    }

def processar_portfolio():
    """Função principal que processa todo o portfolio"""
    
    logger = configurar_logger()
    logger.info("=== INICIANDO PROCESSAMENTO DO PORTFOLIO ===")
    
    logger.info("Criando backup do arquivo...")
    criar_backup(logger)
    
    try:
        df_qtd = pd.read_excel('data/portfolio.xlsx', sheet_name='qtd')
        logger.info(f"Arquivo portfolio.xlsx carregado com sucesso. {len(df_qtd)} tickers encontrados.")
    except Exception as e:
        logger.error(f"Erro ao ler arquivo portfolio.xlsx: {e}")
        logger.info("Criando arquivo modelo...")
        criar_arquivo_modelo(logger)
        df_qtd = pd.read_excel('data/portfolio.xlsx', sheet_name='qtd')
    
    resultados = []
    
    logger.info("Iniciando processamento dos tickers...")
    for contador, (idx, row) in enumerate(df_qtd.iterrows(), 1):
        ticker = row['codigo']
        logger.info(f"Processando ticker {contador}/{len(df_qtd)}: {ticker}")
        
        dados = obter_dados_ticker(ticker, logger)
        
        if dados is None:
            logger.warning(f"ERRO: Ticker {ticker} não encontrado ou sem dados válidos - usando dados zerados")
            dados = dados_zerados(ticker)
        else:
            logger.info(f"OK {ticker} processado com sucesso - Cotação: R$ {dados['Cot_Atual']}")
        
        resultados.append(dados)
    
    # Criar DataFrame com resultados
    df_relatorio = pd.DataFrame(resultados)

    # Fazer merge com dados de quantidade e preço médio
    df_relatorio_completo = df_relatorio.merge(
        df_qtd[['codigo', 'qtd_atual', 'preco_medio']], 
        left_on='Ticker', 
        right_on='codigo', 
        how='left'
    )

    # Remover coluna duplicada 
    df_relatorio_completo = df_relatorio_completo.drop('codigo', axis=1)
    df_relatorio_completo['qtd_atual'] = df_relatorio_completo['qtd_atual'].fillna(0)
    df_relatorio_completo['preco_medio'] = df_relatorio_completo['preco_medio'].fillna(0)

    # Reorganizar colunas - colocar preco_medio ao lado de Cot_Atual
    colunas_ordenadas = [
        'Ticker', 'Nome',  'qtd_atual', 'Cot_Atual', 'preco_medio',
        'Tend_7D', 'Cot_3M', 'Cot_6M', 'Cot_12M', 
        'Max_12M', 'Min_12M', 'DY_12M', 'Timestamp', 'Ult_Dia_Valido'
    ]

    # Filtrar apenas colunas que existem
    colunas_existentes = [col for col in colunas_ordenadas if col in df_relatorio_completo.columns]

    # Reordenar DataFrame
    df_relatorio_completo = df_relatorio_completo[colunas_existentes]

    # Salvar no Excel
    try:
        with pd.ExcelWriter('data/portfolio.xlsx', engine='openpyxl', mode='a', if_sheet_exists='replace') as writer:
            df_relatorio_completo.to_excel(writer, sheet_name='relatorio', index=False)
        
        # Estatísticas finais
        tickers_sucesso = len([r for r in resultados if not r['Nome'].startswith('ERRO')])
        tickers_erro = len(resultados) - tickers_sucesso
        
        logger.info("=== PROCESSAMENTO CONCLUIDO ===")
        logger.info(f"Total de tickers: {len(resultados)}")
        logger.info(f"Processados com sucesso: {tickers_sucesso}")
        logger.info(f"Com erro: {tickers_erro}")
        logger.info(f"Finalizado em: {datetime.now().strftime('%d-%m-%Y %H:%M:%S')}")
        logger.info("Relatório salvo em data/portfolio.xlsx")
        
    except Exception as e:
        logger.error(f"Erro crítico ao salvar relatório: {e}")
        raise
    
    finally:
        # Finalizar logger e limpar logs antigos
        finalizar_logger(logger)
        limpar_logs_antigos()

if __name__ == "__main__":
    processar_portfolio()