import streamlit as st
import pandas as pd
# import plotly.express as px
# import plotly.graph_objects as go
from datetime import datetime
import os
import time

# Configuração da página
st.set_page_config(
    page_title="Monitor de Ações",
    page_icon="📈",
    layout="wide"
)

def carregar_dados():
    """Carrega dados do Excel"""
    try:
        if not os.path.exists('data/portfolio.xlsx'):
            return None, None
        
        df_qtd = pd.read_excel('data/portfolio.xlsx', sheet_name='qtd')
        df_relatorio = pd.read_excel('data/portfolio.xlsx', sheet_name='relatorio')
        
        return df_qtd, df_relatorio
    except Exception as e:
        st.error(f"Erro ao carregar dados: {e}")
        return None, None

def calcular_metricas_portfolio(df_merged):
    """Calcula métricas do portfólio"""
    try:
        # Filtrar apenas tickers válidos (sem erro)
        df_valido = df_merged[~df_merged['Nome'].str.contains('ERRO', na=False)]
        
        total_investido = (df_valido['Qtd_Atual'] * df_valido['Preco_Medio']).sum()
        valor_atual = (df_valido['Qtd_Atual'] * df_valido['Cot_Atual']).sum()
        ganho_perda_total = valor_atual - total_investido
        percentual_total = (ganho_perda_total / total_investido * 100) if total_investido > 0 else 0
        
        # Melhor e pior performance de ações
        if len(df_valido) > 0:
            melhor_acao = df_valido.loc[df_valido['Ganho_Perda_%'].idxmax()]
            pior_acao = df_valido.loc[df_valido['Ganho_Perda_%'].idxmin()]
        else:
            melhor_acao = pior_acao = None
        
        return {
            'total_investido': total_investido,
            'valor_atual': valor_atual,
            'ganho_perda_total': ganho_perda_total,
            'percentual_total': percentual_total,
            'melhor_acao': melhor_acao,
            'pior_acao': pior_acao
        }
    except Exception as e:
        st.error(f"Erro ao calcular métricas: {e}")
        return {
            'total_investido': 0,
            'valor_atual': 0,
            'ganho_perda_total': 0,
            'percentual_total': 0,
            'melhor_acao': None,
            'pior_acao': None
        }

def main():
    # Verificar se deve encerrar
    if os.path.exists('.stop_server'):
        os.remove('.stop_server')
        st.stop()
    
    st.title("📈 Monitor de Ações - Dashboard")
    
    # Carregar dados
    df_qtd, df_relatorio = carregar_dados()
    
    if df_qtd is None or df_relatorio is None:
        st.error("❌ Não foi possível carregar os dados. Execute o sistema primeiro.")
        st.info("Execute 'python launcher.py --force' para atualizar os dados.")
        return
    
    if df_relatorio.empty:
        st.warning("⚠️ Relatório vazio. Execute a atualização dos dados.")
        return
    
    # Verificar se o relatório já tem as colunas de quantidade e preço
    if 'qtd_atual' in df_relatorio.columns and 'preco_medio' in df_relatorio.columns:
        # Relatório já tem as colunas
        df_merged = df_relatorio.copy()
        # Preencher valores ausentes
        df_merged['qtd_atual'] = df_merged['qtd_atual'].fillna(0)
        df_merged['preco_medio'] = df_merged['preco_medio'].fillna(0)
    else:
        # Fazer merge com dados de quantidade
        df_merged = df_relatorio.merge(
            df_qtd[['codigo', 'qtd_atual', 'preco_medio']], 
            left_on='Ticker', 
            right_on='codigo', 
            how='left'
        )
        
        # Preencher valores ausentes APENAS se as colunas existirem
        if 'qtd_atual' in df_merged.columns:
            df_merged['qtd_atual'] = df_merged['qtd_atual'].fillna(0)
        else:
            df_merged['qtd_atual'] = 0
            
        if 'preco_medio' in df_merged.columns:
            df_merged['preco_medio'] = df_merged['preco_medio'].fillna(0)
        else:
            df_merged['preco_medio'] = 0
        
        # Remover coluna duplicada se existir
        if 'codigo' in df_merged.columns:
            df_merged = df_merged.drop('codigo', axis=1)
    
    # Renomear colunas para padrão
    df_merged = df_merged.rename(columns={
        'qtd_atual': 'Qtd_Atual',
        'preco_medio': 'Preco_Medio'
    })
    
    # Garantir que as colunas existem
    if 'Qtd_Atual' not in df_merged.columns:
        df_merged['Qtd_Atual'] = 0
    if 'Preco_Medio' not in df_merged.columns:
        df_merged['Preco_Medio'] = 0
    
    # Calcular métricas financeiras
    df_merged['Valor_Investido'] = df_merged['Qtd_Atual'] * df_merged['Preco_Medio']
    df_merged['Valor_Atual'] = df_merged['Qtd_Atual'] * df_merged['Cot_Atual']
    df_merged['Ganho_Perda_R$'] = df_merged['Valor_Atual'] - df_merged['Valor_Investido']
    df_merged['Ganho_Perda_%'] = (
        (df_merged['Ganho_Perda_R$'] / df_merged['Valor_Investido'] * 100)
        .fillna(0)
        .replace([float('inf'), float('-inf')], 0)
    )
    
    # Calcular métricas do portfólio
    metricas = calcular_metricas_portfolio(df_merged)
    
    # === RESUMO DO PORTFÓLIO ===
    st.subheader("💼 Resumo do Portfólio")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "💰 Total Investido", 
            f"R$ {metricas['total_investido']:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
        )
    
    with col2:
        st.metric(
            "📈 Valor Atual", 
            f"R$ {metricas['valor_atual']:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
        )
    
    with col3:
        delta_color = "normal" if metricas['ganho_perda_total'] >= 0 else "inverse"
        st.metric(
            "💵 Ganho/Perda Total",
            f"R$ {metricas['ganho_perda_total']:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.'),
            delta=f"{metricas['percentual_total']:+.2f}%".replace('.', ',')
        )
    
    with col4:
        st.metric("📊 Total de Ativos", len(df_relatorio))
    
    # Performance das melhores/piores
    if metricas['melhor_acao'] is not None and metricas['pior_acao'] is not None:
        col1, col2 = st.columns(2)
        
        with col1:
            st.success(f"🏆 Melhor: **{metricas['melhor_acao']['Ticker']}** (+{metricas['melhor_acao']['Ganho_Perda_%']:.2f}%)".replace('.', ','))
        
        with col2:
            st.error(f"📉 Pior: **{metricas['pior_acao']['Ticker']}** ({metricas['pior_acao']['Ganho_Perda_%']:.2f}%)".replace('.', ','))
    
    # Informações do último update
    ultimo_update = df_relatorio['Timestamp'].iloc[-1]
    ultimo_dia_valido = df_relatorio['Ult_Dia_Valido'].iloc[-1]
    
    st.info(f"📅 Última atualização: {ultimo_update} | 📈 Último dia útil da bolsa: {ultimo_dia_valido}")
    
    # === FILTROS ===
    st.sidebar.header("🔍 Filtros")
    
    # Filtro por tendência
    tendencias = ['Todos'] + df_merged['Tend_7D'].unique().tolist()
    filtro_tend = st.sidebar.selectbox("Filtrar por Tendência 7D", tendencias)
    
    # Filtro por faixa de preço
    if df_merged['Cot_Atual'].max() > 0:
        min_preco = st.sidebar.slider("Preço Mínimo", 0.0, float(df_merged['Cot_Atual'].max()), 0.0)
        max_preco = st.sidebar.slider("Preço Máximo", 0.0, float(df_merged['Cot_Atual'].max()), float(df_merged['Cot_Atual'].max()))
    else:
        min_preco, max_preco = 0, 100
    
    # Aplicar filtros
    df_filtrado = df_merged.copy()
    
    if filtro_tend != 'Todos':
        df_filtrado = df_filtrado[df_filtrado['Tend_7D'] == filtro_tend]
    
    df_filtrado = df_filtrado[
        (df_filtrado['Cot_Atual'] >= min_preco) & 
        (df_filtrado['Cot_Atual'] <= max_preco)
    ]
    
    # Tabela principal 
    st.subheader("📋 Dados Detalhados")
    
    # Cópia para exibição mantendo valores numéricos
    df_display = df_filtrado.copy()
    
    # Garantir que DY_12M seja numérico
    if 'DY_12M' in df_display.columns:
        # Se DY_12M for string com %, converter para float
        if df_display['DY_12M'].dtype == 'object':
            df_display['DY_12M'] = df_display['DY_12M'].str.replace('%', '').str.replace(',', '.').astype(float)
    
    # Destacrar ganhos/perdas
    def highlight_performance(row):
        cores = [''] * len(row)
        try:
            if 'ERRO' in str(row['Nome']):
                return ['background-color: #ffebee'] * len(row)
            
            # Destacar ganho/perda nas colunas financeiras
            if 'Ganho_Perda_%' in row.index:
                ganho_perda_perc_col = list(row.index).index('Ganho_Perda_%')
                ganho_perda_rs_col = list(row.index).index('Ganho_Perda_R$') if 'Ganho_Perda_R$' in row.index else -1
                
                valor = row['Ganho_Perda_%']
                if valor > 0:
                    cores[ganho_perda_perc_col] = 'background-color: #e8f5e8; color: #2e7d2e; font-weight: bold'
                    if ganho_perda_rs_col >= 0:
                        cores[ganho_perda_rs_col] = 'background-color: #e8f5e8; color: #2e7d2e; font-weight: bold'
                elif valor < 0:
                    cores[ganho_perda_perc_col] = 'background-color: #ffebee; color: #d32f2f; font-weight: bold'
                    if ganho_perda_rs_col >= 0:
                        cores[ganho_perda_rs_col] = 'background-color: #ffebee; color: #d32f2f; font-weight: bold'
            return cores
        except:
            return [''] * len(row)
    
    # Selecionar colunas para exibição
    colunas_exibir = [
        'Ticker', 'Nome', 'Qtd_Atual', 'Preco_Medio', 'Cot_Atual', 'Tend_7D',
        'Valor_Investido', 'Valor_Atual', 'Ganho_Perda_R$', 'Ganho_Perda_%',
        'DY_12M', 'Max_12M', 'Min_12M'
    ]
    
    colunas_existentes = [col for col in colunas_exibir if col in df_display.columns]
    
    column_config = {
        'Ticker': st.column_config.TextColumn('Ticker'),
        'Nome': st.column_config.TextColumn('Nome'),
        'Qtd_Atual': st.column_config.NumberColumn(
            'Qtd Atual',
            format='%d'
        ),
        'Preco_Medio': st.column_config.NumberColumn(
            'Preço Médio',
            format='R$ %.2f'
        ),
        'Cot_Atual': st.column_config.NumberColumn(
            'Cotação Atual',
            format='R$ %.2f'
        ),
        'Tend_7D': st.column_config.TextColumn('Tendência 7D'),
        'Valor_Investido': st.column_config.NumberColumn(
            'Valor Investido',
            format='R$ %.2f'
        ),
        'Valor_Atual': st.column_config.NumberColumn(
            'Valor Atual',
            format='R$ %.2f'
        ),
        'Ganho_Perda_R$': st.column_config.NumberColumn(
            'Ganho/Perda R$',
            format='R$ %.2f'
        ),
        'Ganho_Perda_%': st.column_config.NumberColumn(
            'Ganho/Perda %',
            format='%.2f%%'
        ),
        'DY_12M': st.column_config.NumberColumn(
            'DY 12M',
            format='%.2f%%'
        ),
        'Max_12M': st.column_config.NumberColumn(
            'Máx 12M',
            format='R$ %.2f'
        ),
        'Min_12M': st.column_config.NumberColumn(
            'Mín 12M',
            format='R$ %.2f'
        ),
        'Cot_3M': st.column_config.NumberColumn(
            'Cotação 3M',
            format='R$ %.2f'
        ),
        'Cot_6M': st.column_config.NumberColumn(
            'Cotação 6M',
            format='R$ %.2f'
        ),
        'Cot_12M': st.column_config.NumberColumn(
            'Cotação 12M',
            format='R$ %.2f'
        )
    }
    
    # Exibir dataframe com configuração de colunas
    st.dataframe(
        df_display[colunas_existentes].style.apply(highlight_performance, axis=1),
        column_config=column_config,
        use_container_width=True,
        height=400
    )
    
    # Criar gráficos depois
    
    # CONTROLES DO SISTEMA 
    st.sidebar.markdown("---")
    st.sidebar.subheader("🔧 Controles do Sistema")
    
    # Botão de atualização
    if st.sidebar.button("🔄 Forçar Atualização"):
        with st.spinner("Atualizando dados..."):
            import subprocess
            import sys
            try:
                result = subprocess.run([sys.executable, 'main.py'], 
                                      capture_output=True, text=True, timeout=300)
                if result.returncode == 0:
                    st.success("✅ Dados atualizados com sucesso!")
                    st.rerun()
                else:
                    st.error(f"❌ Erro na atualização: {result.stderr}")
            except Exception as e:
                st.error(f"❌ Erro na atualização: {e}")
    
    # Botão de encerramento
    if st.sidebar.button("🔴 Encerrar Dashboard", type="primary"):
        st.warning("⚠️ Encerrando servidor Streamlit...")
        st.balloons()
        
        # Criar arquivo de sinal
        try:
            with open('.stop_server', 'w') as f:
                f.write('stop')
        except Exception as e:
            st.error(f"Erro ao criar arquivo de controle: {e}")
        
        st.success("✅ Servidor será encerrado em 2 segundos...")
        time.sleep(2)
        
        try:
            # Tentar encerrar o processo de forma mais suave
            sys.exit(0)
        except SystemExit:
            # Se não funcionar, força com os._exit
            os._exit(0)

if __name__ == "__main__":
    main()