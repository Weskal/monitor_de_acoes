import os
import sys
import subprocess
import pandas as pd
from datetime import datetime, date
import logging

# Configurar logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Mover a criação de estrutura de pastas para main.py
def criar_estrutura_pastas():
    
    """Cria a estrutura de pastas necessária"""
    pastas = ['data']
    for pasta in pastas:
        if not os.path.exists(pasta):
            os.makedirs(pasta)
            logger.info(f"Pasta '{pasta}' criada")

def verificar_execucao_hoje():
    
    """Verifica se o sistema já foi executado hoje"""
    arquivo_excel = 'data/portfolio.xlsx'
    
    if not os.path.exists(arquivo_excel):
        logger.info("Arquivo portfolio.xlsx não encontrado. Primeira execução.")
        return False
    
    try:
        # Lê a aba relatório
        df = pd.read_excel(arquivo_excel, sheet_name='relatorio')
        
        if df.empty:
            logger.info("Relatório vazio. Executando atualização.")
            return False
        
        # Pega o último timestamp
        ultimo_timestamp = df['Timestamp'].iloc[-1]
        
        if pd.isna(ultimo_timestamp):
            logger.info("Timestamp inválido. Executando atualização.")
            return False
        
        # Converte para datetime se for string
        if isinstance(ultimo_timestamp, str):
            ultimo_timestamp = datetime.strptime(ultimo_timestamp, '%d-%m-%Y %H:%M:%S')
        
        # Compara apenas a data (não a hora)
        data_ultima_exec = ultimo_timestamp.date()
        data_hoje = date.today()
        
        if data_ultima_exec == data_hoje:
            logger.info(f"Sistema já executado hoje ({data_hoje}). Pulando execução automática.")
            return True
        else:
            logger.info(f"Última execução: {data_ultima_exec}. Executando atualização.")
            return False
            
    except Exception as e:
        logger.error(f"Erro ao verificar execução: {e}")
        return False

def executar_sistema():
    
    """Executa o sistema completo"""
    try:
        # Executa o processamento dos dados
        logger.info("Iniciando processamento dos dados...")
        resultado = subprocess.run([sys.executable, 'main.py'], 
                                 capture_output=True, text=True, timeout=300)
        
        if resultado.returncode != 0:
            logger.error(f"Erro no processamento: {resultado.stderr}")
            return False
        
        logger.info("Processamento concluído. Abrindo dashboard...")
        
        # Abre o dashboard Streamlit
        subprocess.Popen([sys.executable, '-m', 'streamlit', 'run', 'dashboard.py', 
                 '--server.port=8501'])

        # Aguarda alguns segundos para o Streamlit iniciar
        import time
        time.sleep(1.5)

        # Força abertura do navegador
        import webbrowser
        try:
            webbrowser.open('http://localhost:8501')
            logger.info("Navegador aberto em http://localhost:8501")
        except Exception as e:
            logger.warning(f"Não foi possível abrir o navegador: {e}")
            logger.info("Acesse manualmente: http://localhost:8501")
        
        return True
        
    except Exception as e:
        logger.error(f"Erro na execução: {e}")
        return False

if __name__ == "__main__":
    print("=== SISTEMA DE MONITORAMENTO DE AÇÕES ===")
    
    # Criar estrutura de pastas
    criar_estrutura_pastas()
    
    # Verificar se deve executar
    if "--force" in sys.argv:
        logger.info("Execução forçada pelo usuário")
        executar_sistema()
    elif verificar_execucao_hoje():
        print("Sistema já executado hoje. Use --force para executar manualmente.")
    else:
        print("Executando sistema...")
        if executar_sistema():
            print("Sistema executado com sucesso! Dashboard aberto em http://localhost:8501")
        else:
            print("Erro na execução. Verifique os logs.")