import streamlit as st
import numpy as np
import pandas as pd
from plotly import express as px

# ======================================================
# ================= Configuração geral =================
# ======================================================

st.set_page_config(
    page_title="Dashboard Teste Estático",
    layout="wide"
)

# ======================================================
# ================= Funções auxiliares =================
# ======================================================

def normalizar(y_raw: np.ndarray) -> np.ndarray:
    """Normaliza o sinal de empuxo."""
    return -4.51e-3 * y_raw + 37900


def carregar_dados(file) -> tuple[np.ndarray, np.ndarray]:
    """Carrega e valida o arquivo de dados."""
    try:
        data = np.loadtxt(file, delimiter=" ")
        if data.ndim != 2 or data.shape[1] < 2:
            raise ValueError
    except Exception:
        st.error("Arquivo inválido. Utilize um CSV com duas colunas numéricas.")
        st.stop()

    tempo_ms = data[:, 0]
    sinal_bruto = data[:, 1]

    return tempo_ms, sinal_bruto


def obter_estatisticas(tempo_rel_s: np.ndarray, empuxo_n: np.ndarray) -> dict:
    """Calcula estatísticas do ensaio."""

    tempo_queima_ms = (tempo_rel_s[-1] - tempo_rel_s[0]) * 1e3
    tempo_pico_ms = tempo_rel_s[np.argmax(empuxo_n)] * 1e3

    return {
        "Tempo de queima [ms]": tempo_queima_ms,
        "Empuxo médio [N]": np.mean(empuxo_n),
        "Empuxo máximo [N]": np.max(empuxo_n),
        "Tempo de pico [ms]": tempo_pico_ms,
        "Impulso total [N·s]": np.trapezoid(empuxo_n, tempo_rel_s)
    }


def formatar_resultados(resultados: dict) -> pd.DataFrame:
    """Formata estatísticas para exibição."""
    
    df = pd.DataFrame(
        resultados.values(),
        index=resultados.keys(),
        columns=["Valor"]
    )
    
    # Converte para string formatada com 2 casas
    df["Valor"] = df["Valor"].map(lambda x: f"{x:.2f}")
    
    return df

# ======================================================
# ======================= Header =======================
# ======================================================

st.html(
    """
    <div style="text-align: center; font-size: x-large">
        <h1>PRD - Análise de Dados</h1>
        <h3><i>Dashboard para Teste Estático</i></h3>
    </div>
    """
)

st.divider()

st.html(
    """
    <div style="text-align: justify; text-justify: inter-word">
        <h2 style="font-size: 25px">Introdução</h2>
        <p style="font-size: large">
        Esse Dashboard tem como objetivo receber um arquivo <b>CSV</b> contendo valores de tempo e empuxo obtidos em um teste estático e gerar um gráfico para análise utilizando <i>numpy, streamlit e plotly</i>.
        </p>
        <p style="font-size: large">
        Para gerar o gráfico inicial, utilize o botão abaixo para enviar o arquivo de dados do teste estático.
        </p>
        
        <h2 style="font-size: 25px">Fluxo de análise</h2>
        <ul>
            <li>Faça upload do arquivo CSV.</li>
            <li>Visualize o sinal completo.</li>
            <li>Selecione o intervalo da queima no gráfico.</li>
            <li>Analise os resultados estatísticos.</li>
            <li>Exporte os dados selecionados.</li>
        </ul>
    </div>
    """
)

st.divider()

# ======================================================
# ===================== Sidebar  =======================
# ======================================================

with st.sidebar:
    st.image("logo.png")
    
    st.html(
        """
        <p style="text-align: center; color: lightgray; font-size: 13px">Potiguar Rocket Design</p>
        <hr style="color: gray">
        """
    )
    
    st.html(
        """
        <p style="text-align: center"> Upload do arquivo CSV </p>
        """
    )
    
    file = st.file_uploader(
        label="Upload do arquivo CSV",
        accept_multiple_files=False,
        type=["csv", "txt"],
        label_visibility="collapsed",
    )

# ======================================================
# ================= Upload de dados ====================
# ======================================================

if file is None:
    st.info("Faça o upload de um arquivo na sidebar para iniciar a análise.")
    st.stop()

tempo_ms, sinal_raw = carregar_dados(file)

tempo_s = tempo_ms * 1e-3
empuxo = normalizar(sinal_raw)

# ======================================================
# ================= Gráfico original ===================
# ======================================================

st.subheader("Sinal completo")

fig_original = px.line(
    x=tempo_s,
    y=empuxo,
    labels={
        "x": "Tempo [s]",
        "y": "Empuxo [N]"
    },
    markers=True
)

fig_original.update_layout(
    title="Tempo × Empuxo (Sinal Completo)",
    hovermode="x unified"
)

selection = st.plotly_chart(fig_original, on_select="rerun")

# ======================================================
# ================= Seleção da queima ==================
# ======================================================

indices = selection.get("selection", {}).get("point_indices", [])

if len(indices) < 2:
    st.info("Selecione um intervalo da queima utilizando o Box Select no gráfico.")
    st.stop()

i_min, i_max = indices[0], indices[-1]

tempo_sel_s = tempo_s[i_min:i_max + 1]
empuxo_sel = empuxo[i_min:i_max + 1]

tempo_rel_s = tempo_sel_s - tempo_sel_s[0]
tempo_rel_ms = tempo_rel_s * 1e3

# ======================================================
# ================= Gráfico selecionado ================
# ======================================================

st.divider()

st.subheader("Intervalo selecionado (Queima)")

fig_sel = px.line(
    x=tempo_rel_ms,
    y=empuxo_sel,
    labels={
        "x": "Tempo relativo [ms]",
        "y": "Empuxo [N]"
    },
    markers=True
)

fig_sel.update_layout(
    title="Tempo × Empuxo (Intervalo Selecionado)"
)

st.plotly_chart(fig_sel, width='stretch')

# ======================================================
# ================= Estatísticas =======================
# ======================================================

st.divider()

df_sel = pd.DataFrame({
    "Tempo relativo [ms]": tempo_rel_ms,
    "Empuxo [N]": empuxo_sel
})

resultados = obter_estatisticas(tempo_rel_s, empuxo_sel)
df_resultados = formatar_resultados(resultados)

st.subheader("Resultados do ensaio")

col1, col2 = st.columns([2, 1])

with col1:
    st.dataframe(
        df_sel.style.format("{:.2f}"),
        width='stretch'
    )

with col2:
    st.table(df_resultados)

# ======================================================
# ================= Exportação =========================
# ======================================================

with st.sidebar:
    st.html(
        """
        <hr style="color: gray">
        """
    )
    
    st.download_button(
        label="Baixar dados do intervalo selecionado",
        data=df_sel.to_csv(index=False),
        file_name="dados_queima.csv",
        mime="text/csv"
    )
